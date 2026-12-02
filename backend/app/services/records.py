from app.models import Document
from app.services.signing import build_canonical_record


def record_from_document(doc: Document) -> bytes:
    """Rebuild the canonical record bytes from a stored Document row."""
    return build_canonical_record(
        file_hash=doc.file_hash,
        hash_algorithm=doc.hash_algorithm,
        owner_name=doc.owner_name,
        title=doc.title,
        document_type=doc.document_type,
        doc_id=str(doc.id),
        registered_at=doc.registered_at,
    )

