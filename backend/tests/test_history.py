import uuid

from fastapi.testclient import TestClient
import pytest

from app.database import SessionLocal
from app.main import app
from app.models import Document, Verification
from app.services.hashing import compute_hash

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
    title: str,
) -> dict:
    resp = client.post(
        "/api/documents/register",
        files={"file": ("doc.pdf", pdf_bytes, "application/pdf")},
        data={
            "title": title,
            "owner_name": "Alice",
            "document_type": "Certificate",
        },
    )
    assert resp.status_code == 201
    body = resp.json()
    doc_ids.append(uuid.UUID(body["document_id"]))
    return body


def _assert_no_secret_keys_or_values(obj):
    if isinstance(obj, dict):
        for k, v in obj.items():
            assert k != "signature"
            assert "private" not in str(k).lower()
            _assert_no_secret_keys_or_values(v)
    elif isinstance(obj, list):
        for item in obj:
            _assert_no_secret_keys_or_values(item)
    elif isinstance(obj, str):
        assert "BEGIN" not in obj
        assert "private" not in obj.lower()


def test_list_documents_newest_first_order(cleanup_db):
    doc_ids, _ = cleanup_db
    tag = uuid.uuid4().hex[:8]
    d1 = _register_pdf(b"%PDF-1.4\n1\n%%EOF\n", doc_ids, f"hist-{tag}-1")
    d2 = _register_pdf(b"%PDF-1.4\n2\n%%EOF\n", doc_ids, f"hist-{tag}-2")
    d3 = _register_pdf(b"%PDF-1.4\n3\n%%EOF\n", doc_ids, f"hist-{tag}-3")

    resp = client.get("/api/documents?limit=100&offset=0")
    assert resp.status_code == 200
    body = resp.json()
    assert body["total"] >= 3

    returned_ids = [item["document_id"] for item in body["items"]]
    pos3 = returned_ids.index(d3["document_id"])
    pos2 = returned_ids.index(d2["document_id"])
    pos1 = returned_ids.index(d1["document_id"])
    assert pos3 < pos2 < pos1


def test_list_documents_pagination(cleanup_db):
    doc_ids, _ = cleanup_db
    tag = uuid.uuid4().hex[:8]
    _register_pdf(b"%PDF-1.4\na\n%%EOF\n", doc_ids, f"page-{tag}-1")
    _register_pdf(b"%PDF-1.4\nb\n%%EOF\n", doc_ids, f"page-{tag}-2")
    _register_pdf(b"%PDF-1.4\nc\n%%EOF\n", doc_ids, f"page-{tag}-3")

    r_lim = client.get("/api/documents?limit=2&offset=0")
    assert r_lim.status_code == 200
    assert len(r_lim.json()["items"]) <= 2
    total = r_lim.json()["total"]

    r_beyond = client.get(f"/api/documents?limit=20&offset={total + 100}")
    assert r_beyond.status_code == 200
    assert r_beyond.json()["items"] == []
    assert r_beyond.json()["total"] == total


@pytest.mark.parametrize(
    "query",
    ["limit=0", "limit=101", "offset=-1", "limit=abc"],
)
def test_list_documents_invalid_pagination_returns_422(query):
    resp = client.get(f"/api/documents?{query}")
    assert resp.status_code == 422


def test_get_single_document_matches_fields(cleanup_db):
    doc_ids, _ = cleanup_db
    pdf_bytes = b"%PDF-1.4\nsingle\n%%EOF\n"
    created = _register_pdf(pdf_bytes, doc_ids, f"single-{uuid.uuid4().hex[:8]}")

    resp = client.get(f"/api/documents/{created['document_id']}")
    assert resp.status_code == 200
    body = resp.json()
    assert body["document_id"] == created["document_id"]
    assert body["title"] == created["title"]
    assert body["file_hash"] == compute_hash(pdf_bytes, "sha256")


def test_get_document_unknown_and_malformed_identical_404():
    r_unknown = client.get(f"/api/documents/{uuid.uuid4()}")
    r_malformed = client.get("/api/documents/not-a-uuid")
    assert r_unknown.status_code == 404
    assert r_malformed.status_code == 404
    assert r_unknown.json() == r_malformed.json()


def test_list_verifications_includes_valid_and_unknown_id(cleanup_db):
    doc_ids, submitted_ids = cleanup_db
    pdf_bytes = b"%PDF-1.4\nverif\n%%EOF\n"
    created = _register_pdf(pdf_bytes, doc_ids, f"verif-{uuid.uuid4().hex[:8]}")
    doc_id = created["document_id"]

    r_ok = client.post(
        "/api/documents/verify",
        files={"file": ("ok.pdf", pdf_bytes, "application/pdf")},
        data={"document_id": doc_id},
    )
    assert r_ok.status_code == 200

    unknown_id = str(uuid.uuid4())
    submitted_ids.append(unknown_id)
    r_unk = client.post(
        "/api/documents/verify",
        files={"file": ("unk.pdf", pdf_bytes, "application/pdf")},
        data={"document_id": unknown_id},
    )
    assert r_unk.status_code == 404

    resp = client.get("/api/verifications?limit=100&offset=0")
    assert resp.status_code == 200
    items = resp.json()["items"]

    ok_rows = [i for i in items if i["document_id"] == doc_id]
    unk_rows = [i for i in items if i["submitted_document_id"] == unknown_id]
    assert len(ok_rows) == 1
    assert ok_rows[0]["document_title"] == created["title"]

    assert len(unk_rows) == 1
    assert unk_rows[0]["document_id"] is None
    assert unk_rows[0]["document_title"] is None
    assert unk_rows[0]["hash_match"] is None
    assert unk_rows[0]["signature_valid"] is None


def test_list_document_verifications_scoped_to_document(cleanup_db):
    doc_ids, _ = cleanup_db
    pdf1 = b"%PDF-1.4\nd1\n%%EOF\n"
    pdf2 = b"%PDF-1.4\nd2\n%%EOF\n"
    d1 = _register_pdf(pdf1, doc_ids, f"scope1-{uuid.uuid4().hex[:8]}")
    d2 = _register_pdf(pdf2, doc_ids, f"scope2-{uuid.uuid4().hex[:8]}")

    client.post(
        "/api/documents/verify",
        files={"file": ("d1.pdf", pdf1, "application/pdf")},
        data={"document_id": d1["document_id"]},
    )
    client.post(
        "/api/documents/verify",
        files={"file": ("d2.pdf", pdf2, "application/pdf")},
        data={"document_id": d2["document_id"]},
    )

    resp = client.get(f"/api/documents/{d1['document_id']}/verifications")
    assert resp.status_code == 200
    items = resp.json()["items"]
    assert len(items) == 1
    assert items[0]["document_id"] == d1["document_id"]


def test_history_responses_never_leak_signature_or_key_material(cleanup_db):
    doc_ids, _ = cleanup_db
    pdf_bytes = b"%PDF-1.4\nsecretcheck\n%%EOF\n"
    created = _register_pdf(pdf_bytes, doc_ids, f"sec-{uuid.uuid4().hex[:8]}")
    doc_id = created["document_id"]
    client.post(
        "/api/documents/verify",
        files={"file": ("s.pdf", pdf_bytes, "application/pdf")},
        data={"document_id": doc_id},
    )

    for url in [
        "/api/documents",
        f"/api/documents/{doc_id}",
        f"/api/documents/{doc_id}/verifications",
        "/api/verifications",
    ]:
        resp = client.get(url)
        assert resp.status_code == 200
        _assert_no_secret_keys_or_values(resp.json())


def test_get_documents_register_not_200():
    resp = client.get("/api/documents/register")
    assert resp.status_code in (404, 405)

