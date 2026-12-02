from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Document, Verification
from app.schemas import VerificationList, VerificationOut

router = APIRouter(prefix="/api", tags=["verifications"])


@router.get("/verifications", response_model=VerificationList)
def list_verifications(
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
) -> VerificationList:
    """List all verification attempts newest-first, including unknown-ID attempts."""
    total = db.execute(select(func.count()).select_from(Verification)).scalar_one()

    rows = db.execute(
        select(
            Verification.id,
            Verification.document_id,
            Document.title.label("document_title"),
            Verification.submitted_document_id,
            Verification.submitted_filename,
            Verification.computed_hash,
            Verification.hash_match,
            Verification.signature_valid,
            Verification.final_result,
            Verification.verified_at,
        )
        .outerjoin(Document, Verification.document_id == Document.id)
        .order_by(Verification.verified_at.desc(), Verification.id.desc())
        .limit(limit)
        .offset(offset)
    ).all()

    items = [
        VerificationOut(
            id=row.id,
            document_id=row.document_id,
            document_title=row.document_title,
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

