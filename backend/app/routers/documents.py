from datetime import datetime, timezone
from functools import lru_cache
from pathlib import Path
import uuid

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, UploadFile, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.config import settings
from app.database import get_db
from app.models import Document, Verification
from app.schemas import (
    DocumentList,
    DocumentOut,
    RegisterResponse,
    VerificationList,
    VerificationOut,
)
from app.services.file_validation import validate_pdf_upload
from app.services.hashing import compute_hash
from app.services.signing import build_canonical_record, load_private_key, sign_record

router = APIRouter(prefix="/api/documents", tags=["documents"])


@lru_cache(maxsize=1)
def _get_private_key():
    """Load and cache the RSA private key once per process."""
    try:
        return load_private_key(settings.private_key_path)
    except FileNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Signing key is unavailable.",
        ) from exc


def _clean_text_field(value: str, field_name: str, max_length: int) -> str:
    cleaned = value.strip()
    if not cleaned:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=f"{field_name} must not be empty.",
        )
    if len(cleaned) > max_length:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=f"{field_name} must be at most {max_length} characters.",
        )
    return cleaned


@router.post("/register", response_model=RegisterResponse, status_code=status.HTTP_201_CREATED)
async def register_document(
    file: UploadFile = File(...),
    title: str = Form(...),
    owner_name: str = Form(...),
    document_type: str = Form(...),
    db: Session = Depends(get_db),
) -> RegisterResponse:
    """Register a PDF document, hash it, sign its canonical record, and store metadata."""
    cleaned_title = _clean_text_field(title, "title", 200)
    cleaned_owner = _clean_text_field(owner_name, "owner_name", 200)
    cleaned_type = _clean_text_field(document_type, "document_type", 100)

    max_bytes = settings.max_file_size_mb * 1024 * 1024
    file_bytes = await validate_pdf_upload(file, max_bytes)

    doc_id = uuid.uuid4()
    registered_at = datetime.now(timezone.utc)
    file_hash = compute_hash(file_bytes, "sha256")
    record = build_canonical_record(
        file_hash=file_hash,
        hash_algorithm="sha256",
        owner_name=cleaned_owner,
        title=cleaned_title,
        document_type=cleaned_type,
        doc_id=str(doc_id),
        registered_at=registered_at,
    )
    signature = sign_record(record, _get_private_key())

    original_filename = Path(file.filename or "").name[:255]
    document = Document(
        id=doc_id,
        title=cleaned_title,
        owner_name=cleaned_owner,
        document_type=cleaned_type,
        original_filename=original_filename,
        file_size=len(file_bytes),
        hash_algorithm="sha256",
        file_hash=file_hash,
        signature=signature,
        registered_at=registered_at,
    )
    db.add(document)
    db.commit()

    return RegisterResponse(
        document_id=doc_id,
        title=cleaned_title,
        owner_name=cleaned_owner,
        document_type=cleaned_type,
        original_filename=original_filename,
        file_size=len(file_bytes),
        hash_algorithm="sha256",
        file_hash=file_hash,
        registered_at=registered_at,
    )


def _parse_uuid_or_404(document_id: str) -> uuid.UUID:
    try:
        return uuid.UUID(document_id)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Document ID not found.",
        ) from exc


@router.get("", response_model=DocumentList)
def list_documents(
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
) -> DocumentList:
    """List registered documents newest-first without loading signatures."""
    total = db.execute(select(func.count()).select_from(Document)).scalar_one()
    rows = db.execute(
        select(
            Document.id,
            Document.title,
            Document.owner_name,
            Document.document_type,
            Document.original_filename,
            Document.file_size,
            Document.hash_algorithm,
            Document.file_hash,
            Document.registered_at,
        )
        .order_by(Document.registered_at.desc(), Document.id.desc())
        .limit(limit)
        .offset(offset)
    ).all()

    items = [
        DocumentOut(
            document_id=row.id,
            title=row.title,
            owner_name=row.owner_name,
            document_type=row.document_type,
            original_filename=row.original_filename,
            file_size=row.file_size,
            hash_algorithm=row.hash_algorithm,
            file_hash=row.file_hash,
            registered_at=row.registered_at,
        )
        for row in rows
    ]
    return DocumentList(items=items, total=total, limit=limit, offset=offset)


@router.get("/{document_id}", response_model=DocumentOut)
def get_document(
    document_id: str,
    db: Session = Depends(get_db),
) -> DocumentOut:
    """Fetch a single registered document's metadata without its signature."""
    parsed_id = _parse_uuid_or_404(document_id)
    row = db.execute(
        select(
            Document.id,
            Document.title,
            Document.owner_name,
            Document.document_type,
            Document.original_filename,
            Document.file_size,
            Document.hash_algorithm,
            Document.file_hash,
            Document.registered_at,
        ).where(Document.id == parsed_id)
    ).one_or_none()

    if row is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Document ID not found.",
        )

    return DocumentOut(
        document_id=row.id,
        title=row.title,
        owner_name=row.owner_name,
        document_type=row.document_type,
        original_filename=row.original_filename,
        file_size=row.file_size,
        hash_algorithm=row.hash_algorithm,
        file_hash=row.file_hash,
        registered_at=row.registered_at,
    )


@router.get("/{document_id}/verifications", response_model=VerificationList)
def list_document_verifications(
    document_id: str,
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
) -> VerificationList:
    """List verification attempts for a specific document, newest first."""
    parsed_id = _parse_uuid_or_404(document_id)
    doc_title = db.execute(
        select(Document.title).where(Document.id == parsed_id)
    ).scalar_one_or_none()

    if doc_title is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Document ID not found.",
        )

    total = db.execute(
        select(func.count())
        .select_from(Verification)
        .where(Verification.document_id == parsed_id)
    ).scalar_one()

    rows = db.execute(
        select(
            Verification.id,
            Verification.document_id,
            Verification.submitted_document_id,
            Verification.submitted_filename,
            Verification.computed_hash,
            Verification.hash_match,
            Verification.signature_valid,
            Verification.final_result,
            Verification.verified_at,
        )
        .where(Verification.document_id == parsed_id)
        .order_by(Verification.verified_at.desc(), Verification.id.desc())
        .limit(limit)
        .offset(offset)
    ).all()

    items = [
        VerificationOut(
            id=row.id,
            document_id=row.document_id,
            document_title=doc_title,
            submitted_document_id=row.submitted_document_id,
            submitted_filename=row.submitted_filename,
            computed_hash=row.computed_hash,
            hash_match=row.hash_match,
            signature_valid=row.signature_valid,
            final_result=row.final_result,
            verified_at=row.verified_at,
        )
        for row in rows
    ]
    return VerificationList(items=items, total=total, limit=limit, offset=offset)
