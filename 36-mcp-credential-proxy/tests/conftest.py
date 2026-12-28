import base64
import http.client
import importlib.util
import json
import os
import pathlib
import sys
import threading
import time
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import boto3
import pytest
from moto import mock_aws

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "lambdas" / "shared"))
os.environ.update(AWS_DEFAULT_REGION="us-west-2", AWS_ACCESS_KEY_ID="test", AWS_SECRET_ACCESS_KEY="test", AWS_SESSION_TOKEN="test",
                  REDIRECT_URI="http://localhost:8765/callback")
os.environ.pop("AWS_PROFILE", None)

import feishu  # noqa: E402
from vault import ACTIVE, Vault  # noqa: E402


def load(path, name):
    spec = importlib.util.spec_from_file_location(name, ROOT / path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture
def aws():
    with mock_aws():
        yield


class AtomicDynamo:
    """DynamoDB 保证单条条件写入是原子的，但 moto 在多线程下不保证，这里用锁补上。"""

    def __init__(self, client):
        self._client, self._lock, self.fail_updates = client, threading.Lock(), 0
        self.exceptions = client.exceptions

    def __getattr__(self, name):
        fn = getattr(self._client, name)

        def call(**kw):
            with self._lock:
                if name == "update_item" and self.fail_updates and ":set_token_blob" in kw["ExpressionAttributeValues"]:
                    self.fail_updates -= 1
                    raise RuntimeError("dynamodb unavailable")
                return fn(**kw)
        return call


@pytest.fixture
def ddb(aws):
    c = boto3.client("dynamodb")
    for name, keys in {"creds": ["sub", "provider"], "states": ["state_hash"]}.items():
        c.create_table(TableName=name, BillingMode="PAY_PER_REQUEST",
                       AttributeDefinitions=[{"AttributeName": k, "AttributeType": "S"} for k in keys],
                       KeySchema=[{"AttributeName": k, "KeyType": t} for k, t in zip(keys, ("HASH", "RANGE"))])
    return AtomicDynamo(c)


@pytest.fixture
def vault(ddb):
    kms = boto3.client("kms")
    return Vault(kms, ddb, kms.create_key()["KeyMetadata"]["Arn"], "creds")


class FakeFeishu:
    """本地模拟的 v3 token 端点：refresh token 和授权码都只能用一次。"""

    def __init__(self):
        self.valid_refresh, self.codes, self.calls, self.mode, self.delay, self.n = set(), {}, [], "ok", 0, 0
        fake = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *_):
                pass

            def do_POST(self):
                form = dict(urllib.parse.parse_qsl(self.rfile.read(int(self.headers["Content-Length"])).decode()))
                fake.calls.append(form)
                time.sleep(fake.delay)
                if fake.mode == "drop":
                    return self.connection.close()
                status, body = fake.answer(form)
                raw = body if isinstance(body, bytes) else json.dumps(body).encode()
                self.send_response(status)
                self.send_header("Content-Length", str(len(raw)))
                self.end_headers()
                self.wfile.write(raw)

        self.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.port = self.server.server_address[1]
        threading.Thread(target=self.server.serve_forever, args=(0.02,), daemon=True).start()

    def answer(self, form):
        if self.mode == "html":
            return 502, b"<html>bad gateway</html>"
        if self.mode == "throttle":
            return 429, b"slow down"
        if isinstance(self.mode, int):
            return 400, {"code": self.mode, "error": "x"}
        if form["grant_type"] == "refresh_token":
            if form["refresh_token"] not in self.valid_refresh:
                return 400, {"code": 20073, "error": "invalid_grant"}
            self.valid_refresh.discard(form["refresh_token"])
        else:
            import hashlib
            challenge = self.codes.pop(form["code"], None)
            if challenge is None:
                return 400, {"code": 20003, "error": "invalid_grant"}
            if base64.urlsafe_b64encode(hashlib.sha256(form["code_verifier"].encode()).digest()).rstrip(b"=").decode() != challenge:
                return 400, {"code": 20049, "error": "invalid_grant"}
        self.n += 1
        self.valid_refresh.add(f"refresh-{self.n}")
        return 200, {"code": 0, "access_token": f"access-{self.n}", "expires_in": 7200, "refresh_token": f"refresh-{self.n}", "refresh_token_expires_in": 604800}


@pytest.fixture
def fake(monkeypatch):
    f = FakeFeishu()

    def connect(host, timeout, context):
        assert host == "accounts.feishu.cn"      # 端点写死
        return http.client.HTTPConnection("127.0.0.1", f.port if f.mode != "refused" else 1, timeout=timeout)
    monkeypatch.setattr(feishu.http.client, "HTTPSConnection", connect)
    yield f
    f.server.shutdown()


@pytest.fixture
def bound(vault, fake):
    """返回一个函数：给 sub 造一条已授权的飞书凭证，access token 还剩 left 秒。"""
    def make(sub="alice", left=100, refresh_left=600000):
        now = int(time.time())
        fake.valid_refresh.add("refresh-0")
        vault.put(sub, "feishu", status=ACTIVE, app_id="cli_test12345678", mask="••••", secret_blob=vault.seal(sub, "feishu", {"app_secret": "app-secret"}),
                  token_blob=vault.seal(sub, "feishu", {"access_token": "access-0", "refresh_token": "refresh-0"}),
                  access_expires_at=now + left, refresh_expires_at=now + refresh_left, token_version=1)
        return vault.get(sub, "feishu")
    return make


def jwt(sub, **claims):
    enc = lambda d: base64.urlsafe_b64encode(json.dumps(d).encode()).rstrip(b"=").decode()
    return f"{enc({'alg': 'RS256'})}.{enc({'sub': sub, 'token_use': 'access', **claims})}.sig"
