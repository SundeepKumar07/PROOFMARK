from datetime import datetime, timezone
from functools import lru_cache
from pathlib import Path
import uuid

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from sqlalchemy.orm import Session

from app.config import settings
from app.database import get_db
from app.models import Document, Verification
from app.schemas import VerifyResponse
from app.services.file_validation import validate_pdf_upload
from app.services.hashing import compute_hash, hashes_match
from app.services.records import record_from_document
from app.services.signing import load_public_key, verify_signature

router = APIRouter(prefix="/api/documents", tags=["documents"])


@lru_cache(maxsize=1)
def _get_public_key():
    """Load and cache the RSA public key once per process."""
    try:
        return load_public_key(settings.public_key_path)
    except FileNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Verification key is unavailable.",
        ) from exc


@router.post("/verify", response_model=VerifyResponse, status_code=status.HTTP_200_OK)
async def verify_document(
    file: UploadFile = File(...),
    document_id: str = Form(...),
    db: Session = Depends(get_db),
) -> VerifyResponse:
    """Verify a submitted PDF against a registered document record and log the attempt."""
    cleaned_id = document_id.strip()
    max_bytes = settings.max_file_size_mb * 1024 * 1024
    file_bytes = await validate_pdf_upload(file, max_bytes)

    verified_at = datetime.now(timezone.utc)
    submitted_filename = Path(file.filename or "").name[:255]

    doc: Document | None = None
    try:
        parsed_id = uuid.UUID(cleaned_id)
        doc = db.get(Document, parsed_id)
    except ValueError:
        doc = None

    if doc is None:
        verification = Verification(
            document_id=None,
            submitted_document_id=cleaned_id[:64],
            submitted_filename=submitted_filename,
            computed_hash=None,
            hash_match=None,
            signature_valid=None,
            final_result="Document ID Not Found",
            verified_at=verified_at,
        )
        db.add(verification)
        db.commit()
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Document ID not found.",
        )

    computed_hash = compute_hash(file_bytes, doc.hash_algorithm)
    hash_match = hashes_match(computed_hash, doc.file_hash)
    signature_valid = verify_signature(
        record_from_document(doc),
        bytes(doc.signature),
        _get_public_key(),
    )

    if not signature_valid:
        final_result = "Record Integrity Failure"
    elif hash_match:
        final_result = "Matches Registered Record"
    else:
        final_result = "Does Not Match"

    verification = Verification(
        document_id=doc.id,
        submitted_document_id=cleaned_id[:64],
        submitted_filename=submitted_filename,
        computed_hash=computed_hash,
        hash_match=hash_match,
        signature_valid=signature_valid,
        final_result=final_result,
        verified_at=verified_at,
    )
    db.add(verification)
    db.commit()

    return VerifyResponse(
        document_id=doc.id,
        title=doc.title,
        owner_name=doc.owner_name,
        document_type=doc.document_type,
        hash_algorithm=doc.hash_algorithm,
        registered_hash=doc.file_hash,
        submitted_hash=computed_hash,
        hash_match=hash_match,
        signature_valid=signature_valid,
        final_result=final_result,
        registered_at=doc.registered_at,
        verified_at=verified_at,
    )

