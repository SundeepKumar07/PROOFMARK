import os
import stat
from datetime import datetime, timezone

import pytest
from cryptography.hazmat.primitives.asymmetric import rsa

from app.services.signing import (
    build_canonical_record, generate_key_pair, load_private_key,
    load_public_key, sign_record, verify_signature,
)

TS = datetime(2026, 12, 2, 10, 30, 0, 123456, tzinfo=timezone.utc)


@pytest.fixture(scope="module")
def keys(tmp_path_factory):
    d = tmp_path_factory.mktemp("keys")
    generate_key_pair(d / "private.pem", d / "public.pem", key_size=2048)  # 2048 = faster tests
    return d, load_private_key(d / "private.pem"), load_public_key(d / "public.pem")


def make_record(**overrides):
    args = dict(
        doc_id="123e4567-e89b-12d3-a456-426614174000",
        hash_algorithm="sha256",
        file_hash="ab" * 32,
        owner_name="Ali Khan",
        title="BSCS Marksheet",
        document_type="Marksheet",
        registered_at=TS,
    )
    args.update(overrides)
    return build_canonical_record(**args)


def test_valid_signature_verifies(keys):
    _, priv, pub = keys
    record = make_record()
    assert verify_signature(record, sign_record(record, priv), pub)


def test_canonical_record_is_deterministic():
    assert make_record() == make_record()


@pytest.mark.parametrize("field,value", [
    ("file_hash", "cd" * 32),
    ("owner_name", "Someone Else"),
    ("title", "Forged Title"),
    ("document_type", "Degree"),
    ("doc_id", "00000000-0000-0000-0000-000000000000"),
    ("registered_at", datetime(2026, 12, 3, tzinfo=timezone.utc)),
])
def test_tampering_any_field_invalidates_signature(keys, field, value):
    _, priv, pub = keys
    signature = sign_record(make_record(), priv)
    assert not verify_signature(make_record(**{field: value}), signature, pub)


def test_corrupted_signature_is_invalid(keys):
    _, priv, pub = keys
    record = make_record()
    sig = bytearray(sign_record(record, priv))
    sig[0] ^= 0x01
    assert not verify_signature(record, bytes(sig), pub)


def test_wrong_key_is_invalid(keys):
    _, priv, _ = keys
    other_pub = rsa.generate_private_key(65537, 2048).public_key()
    record = make_record()
    assert not verify_signature(record, sign_record(record, priv), other_pub)


def test_pss_is_randomized_but_both_verify(keys):
    _, priv, pub = keys
    record = make_record()
    s1, s2 = sign_record(record, priv), sign_record(record, priv)
    assert s1 != s2
    assert verify_signature(record, s1, pub) and verify_signature(record, s2, pub)


def test_pipe_characters_cannot_cause_field_confusion():
    a = make_record(title="a|b", owner_name="c")
    b = make_record(title="a", owner_name="b|c")
    assert a != b


def test_timezone_equivalence():
    from datetime import timedelta
    pkt = timezone(timedelta(hours=5))
    assert make_record(registered_at=TS) == make_record(registered_at=TS.astimezone(pkt))


def test_naive_timestamp_rejected():
    with pytest.raises(ValueError):
        make_record(registered_at=datetime(2026, 12, 2, 10, 30))


def test_private_key_permissions_and_no_overwrite(keys):
    d, _, _ = keys
    mode = stat.S_IMODE(os.stat(d / "private.pem").st_mode)
    assert mode == 0o600
    with pytest.raises(FileExistsError):
        generate_key_pair(d / "private.pem", d / "public.pem")
