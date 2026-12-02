import pytest
from app.services.hashing import compute_hash, hashes_match

# Official SHA-256 test vectors
EMPTY_SHA256 = "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"
ABC_SHA256 = "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad"


def test_known_vectors():
    assert compute_hash(b"") == EMPTY_SHA256
    assert compute_hash(b"abc") == ABC_SHA256


def test_same_input_same_hash():
    assert compute_hash(b"marksheet") == compute_hash(b"marksheet")


def test_one_byte_change_changes_hash():
    original = compute_hash(b"Marks: 85")
    modified = compute_hash(b"Marks: 86")
    assert original != modified


def test_hash_lengths():
    assert len(compute_hash(b"x", "sha256")) == 64
    assert len(compute_hash(b"x", "sha512")) == 128


def test_unsupported_algorithm():
    with pytest.raises(ValueError):
        compute_hash(b"x", "md5")


def test_hashes_match():
    h = compute_hash(b"abc")
    assert hashes_match(h, h)
    assert hashes_match(h, h.upper())
    assert not hashes_match(h, compute_hash(b"abd"))
