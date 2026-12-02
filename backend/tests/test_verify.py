from datetime import datetime, timezone
import uuid

from cryptography.hazmat.primitives.asymmetric import rsa
from fastapi.testclient import TestClient
import pytest

from app.config import settings
from app.database import SessionLocal
from app.main import app
from app.models import Document, Verification
from app.routers import verify as verify_router
from app.services.hashing import compute_hash
from app.services.records import record_from_document
from app.services.signing import load_private_key, sign_record

client = TestClient(app)


@pytest.fixture
def cleanup_db():
    doc_ids: list[uuid.UUID] = []
    submitted_ids: list[str] = []
    yield doc_ids, submitted_ids
    db = SessionLocal()
    try:
        if doc_ids:
            db.query(Verification).filter(
                Verification.document_id.in_(doc_ids)
            ).delete(synchronize_session=False)
            db.query(Document).filter(Document.id.in_(doc_ids)).delete(
                synchronize_session=False
            )
        if submitted_ids:
            db.query(Verification).filter(
                Verification.submitted_document_id.in_(submitted_ids)
            ).delete(synchronize_session=False)
        db.commit()
    finally:
        db.close()


def _register_pdf(
    pdf_bytes: bytes,
    doc_ids: list[uuid.UUID],
    title: str = "Test Doc",
    owner_name: str = "Alice",
    document_type: str = "Certificate",
) -> str:
    resp = client.post(
        "/api/documents/register",
        files={"file": ("doc.pdf", pdf_bytes, "application/pdf")},
        data={
            "title": title,
            "owner_name": owner_name,
            "document_type": document_type,
        },
    )
    assert resp.status_code == 201
    doc_id_str = resp.json()["document_id"]
    doc_ids.append(uuid.UUID(doc_id_str))
    return doc_id_str


def test_verify_identical_pdf_matches(cleanup_db):
    doc_ids, _ = cleanup_db
    pdf_bytes = b"%PDF-1.4\n1 0 obj\n<< /Type /Catalog >>\nendobj\n%%EOF\n"
    doc_id_str = _register_pdf(pdf_bytes, doc_ids)

    resp = client.post(
        "/api/documents/verify",
        files={"file": ("check.pdf", pdf_bytes, "application/pdf")},
        data={"document_id": doc_id_str},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["hash_match"] is True
    assert body["signature_valid"] is True
    assert body["final_result"] == "Matches Registered Record"


def test_verify_one_byte_changed_does_not_match(cleanup_db):
    doc_ids, _ = cleanup_db
    pdf_bytes = b"%PDF-1.4\n1 0 obj\n<< /Type /Catalog >>\nendobj\n%%EOF\n"
    doc_id_str = _register_pdf(pdf_bytes, doc_ids)

    modified = b"%PDF-1.4\n1 0 obj\n<< /Type /Cataloh >>\nendobj\n%%EOF\n"
    resp = client.post(
        "/api/documents/verify",
        files={"file": ("modified.pdf", modified, "application/pdf")},
        data={"document_id": doc_id_str},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["hash_match"] is False
    assert body["signature_valid"] is True
    assert body["final_result"] == "Does Not Match"


def test_verify_unknown_uuid_returns_404_and_logs(cleanup_db):
    _, submitted_ids = cleanup_db
    unknown_id = str(uuid.uuid4())
    submitted_ids.append(unknown_id)

    resp = client.post(
        "/api/documents/verify",
        files={"file": ("check.pdf", b"%PDF-1.4\n%%EOF\n", "application/pdf")},
        data={"document_id": unknown_id},
    )
    assert resp.status_code == 404
    assert resp.json() == {"detail": "Document ID not found."}

    db = SessionLocal()
    try:
        row = (
            db.query(Verification)
            .filter(Verification.submitted_document_id == unknown_id)
            .one_or_none()
        )
        assert row is not None
        assert row.document_id is None
        assert row.final_result == "Document ID Not Found"
    finally:
        db.close()


def test_verify_malformed_id_returns_identical_404(cleanup_db):
    _, submitted_ids = cleanup_db
    unknown_id = str(uuid.uuid4())
    malformed_id = f"not-a-uuid-{uuid.uuid4().hex[:8]}"
    submitted_ids.extend([unknown_id, malformed_id])

    r_unknown = client.post(
        "/api/documents/verify",
        files={"file": ("a.pdf", b"%PDF-1.4\n%%EOF\n", "application/pdf")},
        data={"document_id": unknown_id},
    )
    r_malformed = client.post(
        "/api/documents/verify",
        files={"file": ("a.pdf", b"%PDF-1.4\n%%EOF\n", "application/pdf")},
        data={"document_id": malformed_id},
    )
    assert r_unknown.status_code == 404
    assert r_malformed.status_code == 404
    assert r_malformed.json() == r_unknown.json()


def test_verify_missing_document_id_returns_422():
    resp = client.post(
        "/api/documents/verify",
        files={"file": ("a.pdf", b"%PDF-1.4\n%%EOF\n", "application/pdf")},
    )
    assert resp.status_code == 422


def test_verify_invalid_files_rejected_and_not_logged(monkeypatch):
    sentinel_id = f"sentinel-{uuid.uuid4().hex}"

    r_txt = client.post(
        "/api/documents/verify",
        files={"file": ("bad.txt", b"hello", "text/plain")},
        data={"document_id": sentinel_id},
    )
    assert r_txt.status_code == 415

    r_empty = client.post(
        "/api/documents/verify",
        files={"file": ("empty.pdf", b"", "application/pdf")},
        data={"document_id": sentinel_id},
    )
    assert r_empty.status_code == 400

    monkeypatch.setattr(verify_router.settings, "max_file_size_mb", 1)
    oversized = b"%PDF-1.4\n" + b"x" * (1024 * 1024)
    r_big = client.post(
        "/api/documents/verify",
        files={"file": ("big.pdf", oversized, "application/pdf")},
        data={"document_id": sentinel_id},
    )
    assert r_big.status_code == 413

    db = SessionLocal()
    try:
        count = (
            db.query(Verification)
            .filter(Verification.submitted_document_id == sentinel_id)
            .count()
        )
        assert count == 0
    finally:
        db.close()


def test_verify_db_tampering_forged_hash(cleanup_db):
    doc_ids, _ = cleanup_db
    file_a = b"%PDF-1.4\nFile A\n%%EOF\n"
    file_b = b"%PDF-1.4\nFile B\n%%EOF\n"
    doc_id_str = _register_pdf(file_a, doc_ids)
    doc_uuid = uuid.UUID(doc_id_str)

    db = SessionLocal()
    try:
        doc = db.get(Document, doc_uuid)
        assert doc is not None
        doc.file_hash = compute_hash(file_b, "sha256")
        db.commit()
    finally:
        db.close()

    resp = client.post(
        "/api/documents/verify",
        files={"file": ("b.pdf", file_b, "application/pdf")},
        data={"document_id": doc_id_str},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["hash_match"] is True
    assert body["signature_valid"] is False
    assert body["final_result"] == "Record Integrity Failure"


def test_verify_db_tampering_metadata(cleanup_db):
    doc_ids, _ = cleanup_db
    pdf_bytes = b"%PDF-1.4\nOriginal\n%%EOF\n"
    doc_id_str = _register_pdf(pdf_bytes, doc_ids, title="Original Title")
    doc_uuid = uuid.UUID(doc_id_str)

    db = SessionLocal()
    try:
        doc = db.get(Document, doc_uuid)
        assert doc is not None
        doc.title = "Tampered Title"
        db.commit()
    finally:
        db.close()

    resp = client.post(
        "/api/documents/verify",
        files={"file": ("orig.pdf", pdf_bytes, "application/pdf")},
        data={"document_id": doc_id_str},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["signature_valid"] is False
    assert body["final_result"] == "Record Integrity Failure"


def test_verify_corrupted_signature_in_db(cleanup_db):
    doc_ids, _ = cleanup_db
    pdf_bytes = b"%PDF-1.4\nSigTest\n%%EOF\n"
    doc_id_str = _register_pdf(pdf_bytes, doc_ids)
    doc_uuid = uuid.UUID(doc_id_str)

    db = SessionLocal()
    try:
        doc = db.get(Document, doc_uuid)
        assert doc is not None
        sig = bytearray(doc.signature)
        sig[0] ^= 0xFF
        doc.signature = bytes(sig)
        db.commit()
    finally:
        db.close()

    resp = client.post(
        "/api/documents/verify",
        files={"file": ("orig.pdf", pdf_bytes, "application/pdf")},
        data={"document_id": doc_id_str},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["signature_valid"] is False
    assert body["final_result"] == "Record Integrity Failure"


def test_verify_wrong_public_key_fails_signature(cleanup_db, monkeypatch):
    doc_ids, _ = cleanup_db
    pdf_bytes = b"%PDF-1.4\nWrongKey\n%%EOF\n"
    doc_id_str = _register_pdf(pdf_bytes, doc_ids)

    other_private = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    other_public = other_private.public_key()
    monkeypatch.setattr(verify_router, "_get_public_key", lambda: other_public)

    resp = client.post(
        "/api/documents/verify",
        files={"file": ("orig.pdf", pdf_bytes, "application/pdf")},
        data={"document_id": doc_id_str},
    )
    assert resp.status_code == 200
    assert resp.json()["signature_valid"] is False


def test_verify_uses_stored_sha512_algorithm(cleanup_db):
    doc_ids, _ = cleanup_db
    pdf_bytes = b"%PDF-1.4\nSHA512\n%%EOF\n"
    doc_uuid = uuid.uuid4()
    doc_ids.append(doc_uuid)
    registered_at = datetime.now(timezone.utc)
    file_hash = compute_hash(pdf_bytes, "sha512")

    doc = Document(
        id=doc_uuid,
        title="SHA512 Doc",
        owner_name="Alice",
        document_type="Certificate",
        original_filename="sha512.pdf",
        file_size=len(pdf_bytes),
        hash_algorithm="sha512",
        file_hash=file_hash,
        signature=b"",
        registered_at=registered_at,
    )
    private_key = load_private_key(settings.private_key_path)
    doc.signature = sign_record(record_from_document(doc), private_key)

    db = SessionLocal()
    try:
        db.add(doc)
        db.commit()
    finally:
        db.close()

    resp = client.post(
        "/api/documents/verify",
        files={"file": ("sha512.pdf", pdf_bytes, "application/pdf")},
        data={"document_id": str(doc_uuid)},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["hash_algorithm"] == "sha512"
    assert body["hash_match"] is True
    assert body["signature_valid"] is True
    assert body["final_result"] == "Matches Registered Record"


def test_verify_logs_row_matching_response_and_omits_signature(cleanup_db):
    doc_ids, _ = cleanup_db
    pdf_bytes = b"%PDF-1.4\nLogCheck\n%%EOF\n"
    doc_id_str = _register_pdf(pdf_bytes, doc_ids)
    doc_uuid = uuid.UUID(doc_id_str)

    resp = client.post(
        "/api/documents/verify",
        files={"file": ("log.pdf", pdf_bytes, "application/pdf")},
        data={"document_id": doc_id_str},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert "signature" not in body

    db = SessionLocal()
    try:
        row = (
            db.query(Verification)
            .filter(Verification.document_id == doc_uuid)
            .one_or_none()
        )
        assert row is not None
        assert str(row.document_id) == body["document_id"]
        assert row.hash_match == body["hash_match"]
        assert row.signature_valid == body["signature_valid"]
        assert row.final_result == body["final_result"]
        assert row.verified_at.isoformat() == datetime.fromisoformat(
            body["verified_at"]
        ).isoformat()
    finally:
        db.close()

