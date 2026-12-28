import json
import time

import httpx
import pytest
from botocore.exceptions import ClientError, EndpointConnectionError
from starlette.testclient import TestClient

from conftest import load

server = load("web/server.py", "web_server")
OUT = {"chat_client_id": "c", "api_client_id": "a", "api_url": "https://api.test", "runtime_arn": "arn:aws:bedrock-agentcore:us-west-2:1:runtime/x", "port": 8765}
GOOD = {"X-Requested-With": "mcp-cred", "Origin": "http://localhost:8765"}


class Backend:
    def __init__(self):
        self.auth, self.calls, self.api_status, self.api_body = [], [], 200, {}

    def initiate(self, purpose, flow, **params):
        self.auth.append((purpose, flow))
        if params.get("PASSWORD") == "bad":
            raise server.LoginRequired
        n = len(self.auth)
        return {"access": f"jwt-{purpose}-{n}", "expires": time.time() + 900, **({"refresh": "refresh-secret"} if flow == "USER_PASSWORD_AUTH" else {})}

    def handle(self, request):
        self.calls.append(request)
        if request.url.path.endswith("/invocations"):
            return httpx.Response(200, text='data: {"type":"text","text":"hi"}\n\nnoise\n')
        return httpx.Response(self.api_status, json=self.api_body)


@pytest.fixture
def ctx(aws):
    app = server.make_app(OUT, "us-west-2")
    web, back = app.app.state.web, Backend()
    web._auth, web.http = back.initiate, httpx.AsyncClient(transport=httpx.MockTransport(back.handle))
    client = TestClient(app, base_url="http://localhost:8765", follow_redirects=False)
    return client, web, back


@pytest.fixture
def logged_in(ctx):
    client, _, _ = ctx
    r = client.post("/api/login", json={"username": "alice", "password": "ok"}, headers=GOOD)
    assert r.status_code == 200
    return ctx


def test_login_cookie_and_no_token_exposed(ctx):
    client, _, _ = ctx
    assert client.post("/api/login", json={"username": "alice", "password": "bad"}, headers=GOOD).status_code == 401
    r = client.post("/api/login", json={"username": "alice", "password": "ok"}, headers=GOOD)
    cookie = r.headers["set-cookie"].lower()
    assert "httponly" in cookie and "samesite=lax" in cookie
    assert "jwt" not in r.text + cookie and "refresh-secret" not in r.text + cookie


def test_host_origin_and_header_checks(logged_in):
    client, _, back = logged_in
    before = len(back.calls)
    assert client.get("/api/credentials", headers={"Host": "evil.example:8765", "X-Requested-With": "mcp-cred"}).status_code == 421
    assert client.get("/api/credentials").status_code == 403
    for headers in ({"X-Requested-With": "mcp-cred"}, {**GOOD, "Origin": "http://evil.example"}, {"Origin": GOOD["Origin"]}):
        assert client.request("DELETE", "/api/credentials/acme", headers=headers).status_code == 403
    assert len(back.calls) == before
    r = client.get("/", headers={"Host": "127.0.0.1:8765"})
    assert r.status_code == 307 and r.headers["location"] == "http://localhost:8765/"


def test_security_headers(ctx):
    r = ctx[0].get("/")
    assert "default-src 'none'" in r.headers["content-security-policy"] and "unsafe-inline" not in r.headers["content-security-policy"]
    assert r.headers["referrer-policy"] == "no-referrer" and r.headers["cache-control"] == "no-store"


def test_token_is_renewed_before_expiry(logged_in):
    client, web, back = logged_in
    client.get("/api/credentials", headers=GOOD)
    assert back.auth == [("chat", "USER_PASSWORD_AUTH"), ("api", "USER_PASSWORD_AUTH")] and back.calls[-1].headers["authorization"] == "Bearer jwt-api-2"
    next(iter(web.sessions.values()))["api"]["expires"] = time.time() + 60
    client.get("/api/credentials", headers=GOOD)
    assert back.auth[-1] == ("api", "REFRESH_TOKEN_AUTH") and back.calls[-1].headers["authorization"] == "Bearer jwt-api-3"


def test_everything_needs_login(ctx):
    client, _, back = ctx
    for method, path in (("GET", "/api/session"), ("GET", "/api/credentials"), ("PUT", "/api/credentials/acme"), ("POST", "/api/oauth/feishu/start"), ("POST", "/api/chat"), ("POST", "/api/chat/reset")):
        assert client.request(method, path, json={}, headers=GOOD).status_code == 401
    assert client.get("/callback?code=c&state=s").headers["location"] == "/?feishu=login" and not back.calls


@pytest.mark.parametrize("query,status,body,result", [
    ("code=c&state=s", 200, {}, "ok"), ("code=c&state=s", 400, {"error": "invalid_state"}, "state"),
    ("code=c&state=s", 400, {"error": "feishu_20002"}, "failed"), ("error=access_denied&state=s", 200, {}, "denied")])
def test_callback(logged_in, query, status, body, result):
    client, _, back = logged_in
    back.api_status, back.api_body = status, body
    r = client.get("/callback?" + query)
    assert r.status_code == 303 and r.headers["location"] == f"/?feishu={result}"      # code 和 state 不留在地址栏
    if result == "denied":
        assert not back.calls
    else:
        assert json.loads(back.calls[-1].content) == {"code": "c", "state": "s"} and back.calls[-1].headers["authorization"] == "Bearer jwt-api-2"


def test_chat_uses_own_session_and_filters_lines(logged_in):
    client, web, back = logged_in
    r = client.post("/api/chat", json={"prompt": "hi"}, headers=GOOD)
    assert r.text == 'data: {"type":"text","text":"hi"}\n\n'
    assert back.calls[-1].headers["authorization"] == "Bearer jwt-chat-1"      # 交给 Agent 的不是能改凭证的那个 token
    first = back.calls[-1].headers["x-amzn-bedrock-agentcore-runtime-session-id"]
    assert len(first) >= 33
    client.post("/api/chat/reset", json={}, headers=GOOD)
    client.post("/api/chat", json={"prompt": "hi"}, headers=GOOD)
    assert back.calls[-1].headers["x-amzn-bedrock-agentcore-runtime-session-id"] != first
    assert client.post("/api/chat", json={"prompt": "x" * 4001}, headers=GOOD).status_code == 400


def test_provider_path_cannot_escape(logged_in):
    client, _, back = logged_in
    client.request("DELETE", "/api/credentials/..%2foauth", headers=GOOD)
    assert not back.calls or back.calls[-1].url.raw_path.startswith(b"/credentials/")


def failing(error):
    def auth(*_args, **_kw):
        raise error
    return auth


THROTTLED = ClientError({"Error": {"Code": "TooManyRequestsException", "Message": ""}}, "InitiateAuth")
OFFLINE = EndpointConnectionError(endpoint_url="https://cognito")


@pytest.mark.parametrize("error", [THROTTLED, OFFLINE])
def test_temporary_cognito_failure_does_not_log_out(logged_in, error):
    client, web, back = logged_in
    session = next(iter(web.sessions.values()))
    web._auth = failing(error)
    session["api"]["expires"] = time.time() + 60
    assert client.get("/api/session", headers=GOOD).status_code == 200          # 旧 token 还能用
    session["api"]["expires"] = 0
    assert client.get("/api/session", headers=GOOD).status_code == 503 and web.sessions
    web._auth = back.initiate
    assert client.get("/api/session", headers=GOOD).status_code == 200


def test_revoked_session_logs_out(logged_in):
    client, web, _ = logged_in
    next(iter(web.sessions.values()))["api"]["expires"] = 0
    web._auth = failing(ClientError({"Error": {"Code": "NotAuthorizedException", "Message": ""}}, "InitiateAuth"))
    assert client.get("/api/session", headers=GOOD).status_code == 401 and not web.sessions


@pytest.mark.parametrize("error,status", [(THROTTLED, 429), (OFFLINE, 503)])
def test_login_failures_are_explained(ctx, error, status):
    client, web, _ = ctx
    web._auth = failing(error)
    r = client.post("/api/login", json={"username": "a", "password": "b"}, headers=GOOD)
    assert r.status_code == status and r.json()["message"]


def test_listens_on_loopback_only(monkeypatch):
    seen = {}
    monkeypatch.setattr("sys.argv", ["server.py"])
    monkeypatch.setattr(server, "require", lambda _args: type("D", (), {"out": OUT, "region": "us-west-2"}))
    monkeypatch.setattr(server, "make_app", lambda *_: None)
    monkeypatch.setattr(server.uvicorn, "run", lambda _app, **kw: seen.update(kw))
    server.main()
    assert seen["host"] == "127.0.0.1" and seen["access_log"] is False
