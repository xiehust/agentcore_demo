import json
import time
import urllib.parse

import pytest

import web
from conftest import load
from vault import ACTIVE

api = load("lambdas/credential_api/handler.py", "credential_api_handler")
oauth = load("lambdas/feishu_oauth/handler.py", "feishu_oauth_handler")


def request(routes, route, sub="alice", body=None, provider=None, token_use="access"):
    event = {"routeKey": route, "pathParameters": {"provider": provider}, "body": json.dumps(body) if body is not None else None,
             "requestContext": {"authorizer": {"jwt": {"claims": {"sub": sub, "token_use": token_use}}}}}
    r = web.serve(event, routes)
    return r["statusCode"], json.loads(r["body"]), r["body"]


@pytest.fixture
def creds(vault):
    return api.make_routes(vault)


@pytest.fixture
def auth(vault, ddb):
    return oauth.make_routes(vault, oauth.States(ddb, "states"))


APP = {"app_id": "cli_a1b2c3d4e5f6", "app_secret": "SecretSecretSecretSecret1234"}
SAVE, LIST, DEL = "PUT /credentials/{provider}", "GET /credentials", "DELETE /credentials/{provider}"
START, DONE = "POST /oauth/feishu/start", "POST /oauth/feishu/complete"


def test_write_only(creds, vault):
    key = "acme-key-0123456789abcdef"
    for method, provider, body in ((SAVE, "acme", {"api_key": key}), (SAVE, "feishu", APP)):
        status, _, raw = request(creds, method, body=body, provider=provider)
        assert status == 200 and key not in raw and APP["app_secret"] not in raw
    status, data, raw = request(creds, LIST)
    assert data["credentials"]["acme"]["mask"] == "••••cdef" and data["credentials"]["feishu"]["status"] == "app_saved"
    for hidden in (key, APP["app_secret"], APP["app_id"], "blob", "bind_id", "alice"):
        assert hidden not in raw
    assert request(creds, LIST, sub="bob")[1]["credentials"] == {}
    stored = json.dumps([vault.get("alice", p) for p in ("acme", "feishu")])
    assert key not in stored and APP["app_secret"] not in stored


def test_unbind_only_affects_self(creds, vault):
    for sub in ("alice", "bob"):
        request(creds, SAVE, sub=sub, body={"api_key": "k" * 20}, provider="acme")
    assert request(creds, DEL, provider="acme")[0] == 200
    assert vault.get("alice", "acme") is None and vault.get("bob", "acme")


@pytest.mark.parametrize("provider,body", [
    ("acme", {"api_key": "short"}), ("acme", {"api_key": "has space in the key"}), ("acme", {"api_key": "x" * 20 + "\r\nX: 1"}), ("acme", {"api_key": "密" * 20}),
    ("acme", {"api_key": "k" * 20, "sub": "bob"}), ("acme", {"api_key": 5}), ("acme", None), ("acme", ["x"]),
    ("feishu", {**APP, "app_id": "https://evil.example"}), ("feishu", {**APP, "token_url": "https://evil.example"}), ("feishu", {**APP, "app_secret": "x"})])
def test_bad_input_rejected(creds, vault, provider, body):
    assert request(creds, SAVE, body=body, provider=provider)[0] == 400
    assert vault.list("alice") == [] and vault.list("bob") == []


def test_unknown_provider_and_id_token(creds):
    assert request(creds, SAVE, body={"api_key": "k" * 20}, provider="other")[0] == 404
    assert request(creds, LIST, token_use="id")[0] == 401


def begin(creds, auth, fake, sub="alice"):
    assert request(creds, SAVE, sub=sub, body=APP, provider="feishu")[0] == 200
    url = request(auth, START, sub=sub)[1]["authorize_url"]
    q = dict(urllib.parse.parse_qsl(urllib.parse.urlsplit(url).query))
    fake.codes["code-" + sub] = q["code_challenge"]
    return url, q


def test_authorize_url(creds, auth, fake):
    url, q = begin(creds, auth, fake)
    assert url.startswith("https://accounts.feishu.cn/open-apis/authen/v1/authorize?")
    assert q["code_challenge_method"] == "S256" and "offline_access" in q["scope"].split() and q["redirect_uri"] == "http://localhost:8765/callback"
    assert APP["app_secret"] not in url


def test_full_authorization_then_replay_rejected(creds, auth, vault, fake, ddb):
    _, q = begin(creds, auth, fake)
    raw_states = json.dumps(ddb.scan(TableName="states")["Items"])
    assert q["state"] not in raw_states                       # 库里只有哈希，verifier 是密文
    body = {"code": "code-alice", "state": q["state"]}
    assert request(auth, DONE, body=body)[:2] == (200, {"status": "active"})
    item = vault.get("alice", "feishu")
    assert item["status"] == ACTIVE and vault.open("alice", "feishu", item["token_blob"])["access_token"] == "access-1"
    fake.codes["code-alice"] = q["code_challenge"]
    assert request(auth, DONE, body=body)[1]["error"] == "invalid_state" and len(fake.calls) == 1


def test_state_of_another_user_rejected_and_not_burned(creds, auth, vault, fake):
    _, q = begin(creds, auth, fake)
    begin(creds, auth, fake, "bob")
    body = {"code": "code-bob", "state": q["state"]}
    assert request(auth, DONE, sub="bob", body=body)[1]["error"] == "invalid_state" and not fake.calls
    assert vault.get("bob", "feishu")["status"] == "app_saved"
    assert request(auth, DONE, body={"code": "code-alice", "state": q["state"]})[0] == 200


def test_expired_forged_or_superseded_state_rejected(creds, auth, vault, fake, monkeypatch):
    _, q = begin(creds, auth, fake)
    assert request(auth, DONE, body={"code": "c", "state": "forged"})[1]["error"] == "invalid_state"
    assert request(auth, DONE, body={"code": "c", "state": ""})[1]["error"] == "invalid_state"
    real = time.time
    monkeypatch.setattr(oauth.time, "time", lambda: real() + oauth.STATE_TTL + 1)
    assert request(auth, DONE, body={"code": "code-alice", "state": q["state"]})[1]["error"] == "invalid_state"
    monkeypatch.setattr(oauth.time, "time", real)
    _, q = begin(creds, auth, fake)
    request(creds, SAVE, body=APP, provider="feishu")          # 授权途中又换了应用
    assert request(auth, DONE, body={"code": "code-alice", "state": q["state"]})[1]["error"] == "invalid_state"
    assert not fake.calls


def test_pkce_mismatch_and_feishu_rejection(creds, auth, vault, fake):
    _, q = begin(creds, auth, fake)
    fake.codes["code-alice"] = "someone-elses-challenge"
    assert request(auth, DONE, body={"code": "code-alice", "state": q["state"]})[1]["error"] == "feishu_20049"
    assert vault.get("alice", "feishu")["status"] == "app_saved"


def test_start_without_app(auth):
    assert request(auth, START)[0] == 409


def test_logs_have_no_input(creds, auth, fake, capsys):
    _, q = begin(creds, auth, fake)
    request(auth, DONE, body={"code": "code-alice", "state": q["state"]})
    log = capsys.readouterr().out
    for s in (APP["app_secret"], APP["app_id"], q["state"], "code-alice", "access-1", "refresh-1", '"alice"'):
        assert s not in log
