import uuid

import pytest
from fastapi.testclient import TestClient

from app.config import settings
from app.database import SessionLocal
from app.main import app
from app.models import Document
from app.routers import documents as documents_router
from app.services.hashing import compute_hash
from app.services.signing import (
    build_canonical_record,
    load_public_key,
    verify_signature,
)

client = TestClient(app)


@pytest.fixture
def created_doc_ids():
    ids: list[uuid.UUID] = []
    yield ids
    if ids:
        db = SessionLocal()
        try:
            db.query(Document).filter(Document.id.in_(ids)).delete(
                synchronize_session=False
            )
            db.commit()
        finally:
            db.close()


def _verify_db_row_signature(doc_id: uuid.UUID) -> Document:
    db = SessionLocal()
    try:
        doc = db.get(Document, doc_id)
        assert doc is not None
        record = build_canonical_record(
            file_hash=doc.file_hash,
            hash_algorithm=doc.hash_algorithm,
            owner_name=doc.owner_name,
            title=doc.title,
            document_type=doc.document_type,
            doc_id=str(doc.id),
            registered_at=doc.registered_at,
        )
        public_key = load_public_key(settings.public_key_path)
        assert verify_signature(record, doc.signature, public_key) is True
        return doc
    finally:
        db.close()


def test_register_valid_pdf(created_doc_ids):
    pdf_bytes = b"%PDF-1.4\n1 0 obj\n<< /Type /Catalog >>\nendobj\n%%EOF\n"
    response = client.post(
        "/api/documents/register",
        files={"file": ("transcript.pdf", pdf_bytes, "application/pdf")},
        data={
            "title": "Official Transcript",
            "owner_name": "Alice Smith",
            "document_type": "Transcript",
        },
    )
    assert response.status_code == 201
    body = response.json()
    doc_id = uuid.UUID(body["document_id"])
    created_doc_ids.append(doc_id)

    assert body["file_hash"] == compute_hash(pdf_bytes, "sha256")
    assert body["hash_algorithm"] == "sha256"
    assert body["file_size"] == len(pdf_bytes)
    assert body["original_filename"] == "transcript.pdf"
    assert "signature" not in body

    _verify_db_row_signature(doc_id)


def test_register_rejects_txt_file():
    response = client.post(
        "/api/documents/register",
        files={"file": ("notes.txt", b"hello world", "text/plain")},
        data={
            "title": "Notes",
            "owner_name": "Alice",
            "document_type": "Other",
        },
    )
    assert response.status_code == 415


def test_register_rejects_pdf_extension_with_wrong_magic_bytes():
    response = client.post(
        "/api/documents/register",
        files={"file": ("fake.pdf", b"NOT_A_PDF_HEADER", "application/pdf")},
        data={
            "title": "Fake PDF",
            "owner_name": "Alice",
            "document_type": "Other",
        },
    )
    assert response.status_code == 415


def test_register_rejects_empty_file():
    response = client.post(
        "/api/documents/register",
        files={"file": ("empty.pdf", b"", "application/pdf")},
        data={
            "title": "Empty",
            "owner_name": "Alice",
            "document_type": "Other",
        },
    )
    assert response.status_code == 400


def test_register_rejects_file_over_limit(monkeypatch):
    monkeypatch.setattr(documents_router.settings, "max_file_size_mb", 1)
    oversized = b"%PDF-1.4\n" + b"a" * (1024 * 1024)
    response = client.post(
        "/api/documents/register",
        files={"file": ("big.pdf", oversized, "application/pdf")},
        data={
            "title": "Big PDF",
            "owner_name": "Alice",
            "document_type": "Other",
        },
    )
    assert response.status_code == 413


@pytest.mark.parametrize("missing_field", ["title", "owner_name", "document_type"])
def test_register_missing_required_form_fields(missing_field):
    data = {
        "title": "Degree",
        "owner_name": "Alice",
        "document_type": "Certificate",
    }
    del data[missing_field]
    response = client.post(
        "/api/documents/register",
        files={"file": ("doc.pdf", b"%PDF-1.4\n", "application/pdf")},
        data=data,
    )
    assert response.status_code == 422


def test_register_rejects_whitespace_only_title():
    response = client.post(
        "/api/documents/register",
        files={"file": ("doc.pdf", b"%PDF-1.4\n", "application/pdf")},
        data={
            "title": "   \t\n  ",
            "owner_name": "Alice",
            "document_type": "Certificate",
        },
    )
    assert response.status_code == 422


def test_register_same_file_twice_gives_different_ids(created_doc_ids):
    pdf_bytes = b"%PDF-1.4\n%%EOF\n"
    payload = {
        "title": "Same Doc",
        "owner_name": "Alice",
        "document_type": "Certificate",
    }
    r1 = client.post(
        "/api/documents/register",
        files={"file": ("same.pdf", pdf_bytes, "application/pdf")},
        data=payload,
    )
    r2 = client.post(
        "/api/documents/register",
        files={"file": ("same.pdf", pdf_bytes, "application/pdf")},
        data=payload,
    )
    assert r1.status_code == 201
    assert r2.status_code == 201
    id1 = uuid.UUID(r1.json()["document_id"])
    id2 = uuid.UUID(r2.json()["document_id"])
    created_doc_ids.extend([id1, id2])
    assert id1 != id2


def test_register_urdu_owner_name_verifies_from_db(created_doc_ids):
    pdf_bytes = b"%PDF-1.4\n%Urdu test\n%%EOF\n"
    urdu_owner = "سندیپ کمار"
    response = client.post(
        "/api/documents/register",
        files={"file": ("urdu.pdf", pdf_bytes, "application/pdf")},
        data={
            "title": "Urdu Certificate",
            "owner_name": urdu_owner,
            "document_type": "Certificate",
        },
    )
    assert response.status_code == 201
    doc_id = uuid.UUID(response.json()["document_id"])
    created_doc_ids.append(doc_id)

    doc = _verify_db_row_signature(doc_id)
    assert doc.owner_name == urdu_owner
