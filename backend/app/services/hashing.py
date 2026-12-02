import hashlib
import hmac

SUPPORTED_ALGORITHMS = ("sha256", "sha512")


def compute_hash(data: bytes, algorithm: str = "sha256") -> str:
    """Return the hex digest of `data` using the given algorithm."""
    if algorithm not in SUPPORTED_ALGORITHMS:
        raise ValueError(f"Unsupported algorithm: {algorithm}")
    return hashlib.new(algorithm, data).hexdigest()


def hashes_match(hash_a: str, hash_b: str) -> bool:
    """Compare two hex digests in constant time."""
    return hmac.compare_digest(hash_a.lower().encode(), hash_b.lower().encode())
