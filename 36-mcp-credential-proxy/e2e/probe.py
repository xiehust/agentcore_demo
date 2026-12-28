"""测试用 Lambda，借用 feishu-oauth 的角色运行，测完即删。

seed：写入一条“已授权”的假飞书凭证（只有这个角色能按正确的加密上下文加密）。
race：在真实 DynamoDB + KMS 上让多个线程同时刷新，统计实际刷新次数。
"""
import threading
import time
from concurrent.futures import ThreadPoolExecutor

import boto3

import feishu
from vault import ACTIVE, Vault


def seed(vault, e):
    now = int(time.time())
    if not vault.update(e["sub"], "feishu", condition="attribute_exists( #bind_id )", values={}, set_={
            "status": ACTIVE, "token_version": 1, "access_expires_at": now + e["left"], "refresh_expires_at": now + 600000,
            "token_blob": vault.seal(e["sub"], "feishu", {"access_token": e["access"], "refresh_token": e["refresh"]})}):
        raise RuntimeError("先通过 API 保存应用")
    return "seeded"


def race(vault, e):
    calls, lock, n = [], threading.Lock(), e["threads"]
    item, barrier = vault.get(e["sub"], "feishu"), threading.Barrier(n)

    def fake_token_request(params):
        with lock:
            calls.append(params["refresh_token"] == e["refresh"])
        time.sleep(1)
        return {"code": 0, "access_token": "race-new", "expires_in": 7200, "refresh_token": "race-next", "refresh_token_expires_in": 604800}

    def one(_):
        barrier.wait()
        return feishu.access_token(vault, e["sub"], item)
    original, feishu.token_request = feishu.token_request, fake_token_request
    try:
        with ThreadPoolExecutor(n) as ex:
            got = list(ex.map(one, range(n)))
    finally:
        feishu.token_request = original
    return {"refreshes": len(calls), "used_right_token": all(calls), "results": {v: got.count(v) for v in set(got)},
            "token_version": vault.get(e["sub"], "feishu")["token_version"]}


def handler(e, _):
    vault = Vault(boto3.client("kms"), boto3.client("dynamodb", config=boto3.session.Config(max_pool_connections=50)))
    return {"seed": seed, "race": race}[e["action"]](vault, e)
