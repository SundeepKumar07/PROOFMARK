import uuid
from datetime import datetime

from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, LargeBinary, String
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class Document(Base):
    __tablename__ = "documents"

    # The Document ID. In Phase 5 we generate it in Python BEFORE signing,
    # because the ID is part of the signed record.
    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    title: Mapped[str] = mapped_column(String(200))
    owner_name: Mapped[str] = mapped_column(String(200))
    document_type: Mapped[str] = mapped_column(String(100))
    original_filename: Mapped[str] = mapped_column(String(255))
    file_size: Mapped[int] = mapped_column(Integer)
    hash_algorithm: Mapped[str] = mapped_column(String(10))
    file_hash: Mapped[str] = mapped_column(String(128))
    signature: Mapped[bytes] = mapped_column(LargeBinary)
    # No server_default on purpose: we set it in Python, sign it, store that exact value.
    registered_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))

    verifications: Mapped[list["Verification"]] = relationship(back_populates="document")


class Verification(Base):
    __tablename__ = "verifications"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    # Nullable: attempts with an unknown ID are still logged.
    document_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("documents.id", ondelete="SET NULL"), nullable=True
    )
    # Exactly what the user typed (truncated), useful for unknown-ID attempts.
    submitted_document_id: Mapped[str] = mapped_column(String(64))
    submitted_filename: Mapped[str] = mapped_column(String(255))
    computed_hash: Mapped[str | None] = mapped_column(String(128), nullable=True)
    hash_match: Mapped[bool | None] = mapped_column(Boolean, nullable=True)
    signature_valid: Mapped[bool | None] = mapped_column(Boolean, nullable=True)
    final_result: Mapped[str] = mapped_column(String(100))
    verified_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))

    document: Mapped["Document | None"] = relationship(back_populates="verifications")
