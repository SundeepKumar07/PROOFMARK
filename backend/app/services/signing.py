import json
import os
from datetime import datetime, timezone
from pathlib import Path

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import padding, rsa

RECORD_VERSION = 1


def _pss() -> padding.PSS:
    return padding.PSS(
        mgf=padding.MGF1(hashes.SHA256()),
        salt_length=padding.PSS.DIGEST_LENGTH,
    )


def generate_key_pair(private_path: Path, public_path: Path, key_size: int = 3072) -> None:
    """Create an RSA key pair. Refuses to overwrite existing keys."""
    private_path, public_path = Path(private_path), Path(public_path)
    if private_path.exists() or public_path.exists():
        raise FileExistsError("Key files already exist; refusing to overwrite.")

    private_key = rsa.generate_private_key(public_exponent=65537, key_size=key_size)

    private_bytes = private_key.private_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PrivateFormat.PKCS8,
        encryption_algorithm=serialization.NoEncryption(),
    )
    public_bytes = private_key.public_key().public_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PublicFormat.SubjectPublicKeyInfo,
    )

    # Private key readable/writable by owner only (chmod 600)
    fd = os.open(private_path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(fd, "wb") as f:
        f.write(private_bytes)
    public_path.write_bytes(public_bytes)


def load_private_key(path: Path) -> rsa.RSAPrivateKey:
    return serialization.load_pem_private_key(Path(path).read_bytes(), password=None)


def load_public_key(path: Path) -> rsa.RSAPublicKey:
    return serialization.load_pem_public_key(Path(path).read_bytes())


def format_timestamp(ts: datetime) -> str:
    """One fixed UTC format, so signing and verifying produce identical text."""
    if ts.tzinfo is None:
        raise ValueError("Timestamp must be timezone-aware.")
    return ts.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%fZ")


def build_canonical_record(
    doc_id: str,
    hash_algorithm: str,
    file_hash: str,
    owner_name: str,
    title: str,
    document_type: str,
    registered_at: datetime,
) -> bytes:
    """Deterministic byte representation of a registration record."""
    record = {
        "v": RECORD_VERSION,
        "doc_id": doc_id,
        "hash_algorithm": hash_algorithm,
        "file_hash": file_hash.lower(),
        "owner_name": owner_name,
        "title": title,
        "document_type": document_type,
        "registered_at": format_timestamp(registered_at),
    }
    return json.dumps(
        record, sort_keys=True, separators=(",", ":"), ensure_ascii=True
    ).encode("ascii")


def sign_record(record: bytes, private_key: rsa.RSAPrivateKey) -> bytes:
    return private_key.sign(record, _pss(), hashes.SHA256())


def verify_signature(record: bytes, signature: bytes, public_key: rsa.RSAPublicKey) -> bool:
    try:
        public_key.verify(signature, record, _pss(), hashes.SHA256())
        return True
    except InvalidSignature:
        return False


if __name__ == "__main__":
    # One-time key generation:  python -m app.services.signing
    generate_key_pair(Path("keys/private.pem"), Path("keys/public.pem"))
    print("Keys written to keys/private.pem and keys/public.pem")
