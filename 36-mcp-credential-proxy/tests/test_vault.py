import pytest
from botocore.exceptions import ClientError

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


def test_mask():
    assert mask("abcdefghijkl") == "••••ijkl"
    assert mask("short") == "••••"
