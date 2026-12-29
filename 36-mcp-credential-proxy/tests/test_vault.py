import base64
import json

import pytest
from botocore.exceptions import ClientError
from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

from vault import mask


def test_roundtrip_and_no_plaintext(vault):
    blob = vault.seal("alice", "acme", {"api_key": "super-secret-value"})
    assert "super-secret" not in blob
    assert vault.open("alice", "acme", blob) == {"api_key": "super-secret-value"}
    assert vault.seal("alice", "acme", {"api_key": "super-secret-value"}) != blob


@pytest.mark.parametrize("sub,provider", [("bob", "acme"), ("alice", "feishu")])
def test_other_user_or_provider_cannot_decrypt(vault, sub, provider):
    """KMS 因加密上下文不同而拒绝，而不是靠应用代码比较。"""
    blob = vault.seal("alice", "acme", {"api_key": "x" * 20})
    with pytest.raises(ClientError) as e:
        vault.open(sub, provider, blob)
    assert e.value.response["Error"]["Code"] == "InvalidCiphertextException"


def test_moved_row_cannot_be_used(vault):
    vault.put("alice", "acme", status="active", secret_blob=vault.seal("alice", "acme", {"api_key": "x" * 20}))
    vault.put("bob", "acme", status="active", secret_blob=vault.get("alice", "acme")["secret_blob"])
    with pytest.raises(ClientError):
        vault.open("bob", "acme", vault.get("bob", "acme")["secret_blob"])


def test_context_is_also_bound_by_gcm(vault):
    """即使 KMS 那层放行，GCM 的 AAD 也要对得上。"""
    blob = json.loads(vault.seal("alice", "acme", {"api_key": "x" * 20}))
    raw = {k: base64.b64decode(blob[k]) for k in "knc"}
    key = vault.kms.decrypt(CiphertextBlob=raw["k"], EncryptionContext={"sub": "alice", "provider": "acme"})["Plaintext"]
    for aad in (None, b"", vault._aad({"sub": "bob", "provider": "acme"})):
        with pytest.raises(InvalidTag):
            AESGCM(key).decrypt(raw["n"], raw["c"], aad)


def test_mask():
    assert mask("abcdefghijkl") == "••••ijkl"
    assert mask("short") == "••••"
