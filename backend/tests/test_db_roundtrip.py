import uuid
from datetime import datetime, timezone

from app.config import settings
from app.database import SessionLocal
from app.models import Document
from app.services.hashing import compute_hash
from app.services.signing import (
    build_canonical_record, load_private_key, load_public_key,
    sign_record, verify_signature,
)


def record_from_row(doc: Document) -> bytes:
    return build_canonical_record(
        doc_id=str(doc.id),
        hash_algorithm=doc.hash_algorithm,
        file_hash=doc.file_hash,
        owner_name=doc.owner_name,
        title=doc.title,
        document_type=doc.document_type,
        registered_at=doc.registered_at,
    )


def test_signature_survives_database_roundtrip():
    priv = load_private_key(settings.private_key_path)
    pub = load_public_key(settings.public_key_path)

    doc_id = uuid.uuid4()
    ts = datetime.now(timezone.utc)
    file_hash = compute_hash(b"roundtrip test file")
    record = build_canonical_record(
        str(doc_id), "sha256", file_hash, "علی خان", "Test Doc", "Marksheet", ts
    )

    db = SessionLocal()
    try:
        db.add(Document(
            id=doc_id, title="Test Doc", owner_name="علی خان", document_type="Marksheet",
            original_filename="t.pdf", file_size=19, hash_algorithm="sha256",
            file_hash=file_hash, signature=sign_record(record, priv), registered_at=ts,
        ))
        db.flush()
        db.expire_all()                       # force a real re-read from PostgreSQL
        row = db.get(Document, doc_id)

        assert verify_signature(record_from_row(row), bytes(row.signature), pub)

        row.title = "Forged Title"            # simulate someone editing the database
        assert not verify_signature(record_from_row(row), bytes(row.signature), pub)
    finally:
        db.rollback()                         # leave no test data behind
        db.close()