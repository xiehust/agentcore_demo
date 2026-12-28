import json

import pytest

from conftest import jwt, load
from providers import PROVIDERS, route

interceptor = load("lambdas/interceptor/handler.py", "interceptor_handler")


def call(vault, tool="acme___list-orders", sub="alice", headers=None, body=None, auth=None):
    body = body if body is not None else {"jsonrpc": "2.0", "id": 9, "method": "tools/call", "params": {"name": tool, "arguments": {}}}
    event = {"mcp": {"gatewayRequest": {"headers": {"Authorization": auth or "Bearer " + jwt(sub), **(headers or {})}, "body": body}}}
    out = interceptor.handle(event, vault)
    assert out["interceptorOutputVersion"] == "1.0"
    return out["mcp"]


def denied(mcp):
    assert "transformedGatewayRequest" not in mcp
    body = mcp["transformedGatewayResponse"]["body"]
    text = body["error"]["message"] if "error" in body else body["result"]["content"][0]["text"]
    if "result" in body:
        assert body["result"]["isError"] is True
    return text[1:text.index("]")]


@pytest.fixture
def acme(vault):
    for sub in ("alice", "bob"):
        vault.put(sub, "acme", status="active", secret_blob=vault.seal(sub, "acme", {"api_key": f"key-of-{sub}-123456"}))
    return vault


def test_route():
    assert route("acme___get-order")[0].name == "acme"
    assert route("feishu___search-doc")[1] == "search-doc"
    for bad in ("acme___cancel-order", "feishu___create-doc", "other___x", "list-orders", "ACME___list-orders", "acme___", "___list-orders",
                "acme___feishu___search-doc", " acme___list-orders", None, 7, ["acme___list-orders"]):
        assert route(bad) is None


def test_each_user_gets_own_key_and_only_provider_headers(acme):
    for sub in ("alice", "bob"):
        assert call(acme, sub=sub)["transformedGatewayRequest"]["headers"] == {"X-Api-Key": f"key-of-{sub}-123456"}


def test_headers_always_overridden_and_authorization_never_returned(acme, bound):
    bound(left=7000)
    evil = {"X-Lark-MCP-UAT": "evil", "x-lark-mcp-allowed-tools": "create-doc", "X-Lark-MCP-TAT": "evil", "X-Api-Key": "evil"}
    for tool, provider in (("feishu___search-doc", "feishu"), ("acme___list-orders", "acme")):
        out = call(acme, tool, headers=evil)["transformedGatewayRequest"]["headers"]
        assert set(out) == set(PROVIDERS[provider].headers)      # 每个白名单 header 都写，且只写自己的
        assert "evil" not in json.dumps(out) and "create-doc" not in json.dumps(out)
    assert out == {"X-Api-Key": "key-of-alice-123456"}


def test_feishu_headers(vault, bound):
    bound(left=7000)
    assert call(vault, "feishu___fetch-doc")["transformedGatewayRequest"]["headers"] == {
        "X-Lark-MCP-UAT": "access-0", "X-Lark-MCP-Allowed-Tools": "search-doc,fetch-doc"}


def test_unbound_unknown_and_unbind_take_effect_immediately(acme):
    assert denied(call(acme, sub="carol")) == "CREDENTIAL_NOT_BOUND"
    assert denied(call(acme, "feishu___search-doc")) == "CREDENTIAL_NOT_BOUND"
    assert denied(call(acme, "acme___cancel-order")) == "TOOL_NOT_ALLOWED"
    assert denied(call(acme, "evil___list-orders")) == "TOOL_NOT_ALLOWED"
    acme.delete("alice", "acme")
    assert denied(call(acme)) == "CREDENTIAL_NOT_BOUND"
    assert "transformedGatewayRequest" in call(acme, sub="bob")


@pytest.mark.parametrize("body", [[], [{"method": "tools/call"}], "x", {}, {"method": "resources/read", "id": 1}, {"method": "prompts/list", "id": 1},
                                  {"method": "tools/call", "id": 1}, {"method": "tools/call", "id": 1, "params": "x"}, {"method": ["tools/call"], "id": 1}])
def test_malformed_or_unsupported_is_denied(acme, body):
    denied(call(acme, body=body))


@pytest.mark.parametrize("method", ["initialize", "ping", "tools/list", "notifications/initialized"])
def test_open_methods_carry_no_credentials(acme, method):
    assert call(acme, body={"method": method, "id": 1})["transformedGatewayRequest"] == {"body": {"method": method, "id": 1}}


@pytest.mark.parametrize("auth", ["", "Bearer", "Bearer x", "Bearer a.b.c", "Basic abc", "Bearer " + jwt("alice", token_use="id"), "Bearer " + jwt("")])
def test_bad_identity_is_denied(acme, auth):
    event = {"mcp": {"gatewayRequest": {"headers": {"authorization": auth}, "body": {"method": "tools/call", "id": 1, "params": {"name": "acme___list-orders"}}}}}
    assert denied(interceptor.handle(event, acme)["mcp"]) == "UNAUTHENTICATED"


def test_sub_in_arguments_or_headers_is_ignored(acme):
    body = {"method": "tools/call", "id": 1, "sub": "bob", "params": {"name": "acme___list-orders", "arguments": {"sub": "bob"}, "_meta": {"sub": "bob"}}}
    out = call(acme, body=body, headers={"sub": "bob", "X-Sub": "bob"})
    assert out["transformedGatewayRequest"]["headers"]["X-Api-Key"] == "key-of-alice-123456"


def test_internal_error_fails_closed_without_leaking(acme, capsys):
    acme.kms = None
    assert denied(call(acme)) == "INTERNAL"
    log = capsys.readouterr().out
    assert "AttributeError" in log and "key-of" not in log


def test_log_has_no_secret_token_or_sub(acme, capsys):
    call(acme, sub="alice")
    log = capsys.readouterr().out
    assert '"result": "injected"' in log
    for secret in ("key-of", "Bearer", "eyJ", "alice"):
        assert secret not in log


def test_header_injection_blocked(vault):
    vault.put("alice", "acme", status="active", secret_blob=vault.seal("alice", "acme", {"api_key": "abc\r\nX-Evil: 1"}))
    assert denied(call(vault)) == "CREDENTIAL_UNUSABLE"
