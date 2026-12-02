from datetime import datetime
from uuid import UUID

from pydantic import BaseModel


class RegisterResponse(BaseModel):
    document_id: UUID
    title: str
    owner_name: str
    document_type: str
    original_filename: str
    file_size: int
    hash_algorithm: str
    file_hash: str
    registered_at: datetime


class VerifyResponse(BaseModel):
    document_id: UUID
    title: str
    owner_name: str
    document_type: str
    hash_algorithm: str
    registered_hash: str
    submitted_hash: str
    hash_match: bool
    signature_valid: bool
    final_result: str
    registered_at: datetime
    verified_at: datetime


class DocumentOut(BaseModel):
    document_id: UUID
    title: str
    owner_name: str
    document_type: str
    original_filename: str
    file_size: int
    hash_algorithm: str
    file_hash: str
    registered_at: datetime


class DocumentList(BaseModel):
    items: list[DocumentOut]
    total: int
    limit: int
    offset: int


class VerificationOut(BaseModel):
    id: int
    document_id: UUID | None
    document_title: str | None
    submitted_document_id: str
    submitted_filename: str
    computed_hash: str | None
    hash_match: bool | None
    signature_valid: bool | None
    final_result: str
    verified_at: datetime


class VerificationList(BaseModel):
    items: list[VerificationOut]
    total: int
    limit: int
    offset: int

