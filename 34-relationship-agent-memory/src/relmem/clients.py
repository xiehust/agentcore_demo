"""Thin clients for every store the demo touches.

All of them authenticate with the caller's IAM role (SigV4); ElastiCache uses
an IAM auth token instead of a password. Clients are created lazily (not at
import time) so that credentials are resolved inside the running function.
"""

from __future__ import annotations

import json
import logging
import time
from datetime import datetime, timezone
from functools import lru_cache
from typing import Any

import boto3
from botocore.auth import SigV4QueryAuth
from botocore.awsrequest import AWSRequest
from botocore.config import Config

from . import config

log = logging.getLogger("relmem")
_cfg = Config(retries={"max_attempts": 6, "mode": "adaptive"}, read_timeout=120)


def now_iso() -> str:
    if config.NOW_OVERRIDE:
        return config.NOW_OVERRIDE
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


@lru_cache(maxsize=None)
def client(name: str):
    return boto3.client(name, region_name=config.REGION, config=_cfg)


# ------------------------------------------------------------------ Bedrock
def llm_tool(prompt: str, tool_name: str, schema: dict, *, system: str = "",
             model: str | None = None, max_tokens: int = 4096) -> dict:
    """Call Claude via Converse and force a single tool call; returns its input."""
    req: dict[str, Any] = {
        "modelId": model or config.LLM_MODEL,
        "messages": [{"role": "user", "content": [{"text": prompt}]}],
        "inferenceConfig": {"maxTokens": max_tokens},
        "toolConfig": {
            "tools": [{"toolSpec": {"name": tool_name, "description": tool_name,
                                    "inputSchema": {"json": schema}}}],
            # Claude 5.x models on Bedrock reject a forced tool choice; "auto"
            # plus the instruction below is enough in practice, and we retry once.
            "toolChoice": {"auto": {}},
        },
    }
    req["system"] = [{"text": (system + "\n\n" if system else "") +
                      f"必须调用工具 {tool_name} 输出结果，不要输出其他文字。"}]
    for _ in range(2):
        t0 = time.time()
        resp = client("bedrock-runtime").converse(**req)
        usage = resp.get("usage", {})
        log.info("llm %s %s in=%s out=%s %.1fs", tool_name, req["modelId"],
                 usage.get("inputTokens"), usage.get("outputTokens"), time.time() - t0)
        for block in resp["output"]["message"]["content"]:
            if "toolUse" in block:
                out = block["toolUse"]["input"]
                out["_usage"] = {"in": usage.get("inputTokens"), "out": usage.get("outputTokens")}
                return out
    raise RuntimeError(f"model returned no tool call: {resp['output']}")


def llm_text(prompt: str, *, system: str = "", model: str | None = None,
             max_tokens: int = 1500) -> str:
    req: dict[str, Any] = {
        "modelId": model or config.LLM_MODEL,
        "messages": [{"role": "user", "content": [{"text": prompt}]}],
        "inferenceConfig": {"maxTokens": max_tokens},
    }
    if system:
        req["system"] = [{"text": system}]
    resp = client("bedrock-runtime").converse(**req)
    return "".join(b.get("text", "") for b in resp["output"]["message"]["content"])


def embed(text: str) -> list[float]:
    body = json.dumps({"inputText": text[:8000], "dimensions": config.EMBED_DIM, "normalize": True})
    resp = client("bedrock-runtime").invoke_model(modelId=config.EMBED_MODEL, body=body)
    return json.loads(resp["body"].read())["embedding"]


# ------------------------------------------------------------------ Neptune Analytics
def cypher(query: str, **params) -> list[dict]:
    """Run openCypher on the graph through its private endpoint (IAM-signed)."""
    kwargs: dict[str, Any] = {"graphIdentifier": config.GRAPH_ID, "queryString": query,
                              "language": "OPEN_CYPHER"}
    if params:
        kwargs["parameters"] = params
    for attempt in range(8):
        try:
            resp = client("neptune-graph").execute_query(**kwargs)
            return json.loads(resp["payload"].read()).get("results", [])
        except client("neptune-graph").exceptions.ConflictException:
            time.sleep(0.5 * (attempt + 1))  # concurrent write on the same node/edge
        except client("neptune-graph").exceptions.ThrottlingException:
            time.sleep(2 * (attempt + 1))  # graph session resuming
    raise RuntimeError("neptune query kept conflicting: " + query[:120])


# ------------------------------------------------------------------ OpenSearch Serverless
@lru_cache(maxsize=1)
def search():
    from opensearchpy import AWSV4SignerAuth, OpenSearch, RequestsHttpConnection

    creds = boto3.Session().get_credentials()
    host = config.AOSS_ENDPOINT.replace("https://", "")
    return OpenSearch(
        hosts=[{"host": host, "port": 443}],
        http_auth=AWSV4SignerAuth(creds, config.REGION, "aoss"),
        use_ssl=True, verify_certs=True, connection_class=RequestsHttpConnection,
        timeout=30,
    )


# ------------------------------------------------------------------ ElastiCache (Valkey)
def _iam_token() -> str:
    """IAM auth token for ElastiCache Serverless (valid 15 minutes)."""
    url = (f"http://{config.CACHE_NAME}/?Action=connect&User={config.CACHE_USER}"
           "&ResourceType=ServerlessCache")
    req = AWSRequest(method="GET", url=url)
    creds = boto3.Session().get_credentials().get_frozen_credentials()
    SigV4QueryAuth(creds, "elasticache", config.REGION, expires=900).add_auth(req)
    return req.url.removeprefix("http://")


@lru_cache(maxsize=1)
def cache():
    import redis

    class _IamCreds(redis.CredentialProvider):
        def get_credentials(self):
            return config.CACHE_USER, _iam_token()

    return redis.Redis(host=config.CACHE_ENDPOINT, port=6379, ssl=True,
                       credential_provider=_IamCreds(), socket_timeout=5,
                       socket_connect_timeout=5, decode_responses=True)


def cache_prefix(tenant: str, user: str) -> str:
    # ElastiCache Serverless is cluster mode: the {hash tag} puts all keys of
    # one user in one slot, so multi-key DEL works.
    return f"relmem:{{{config.check_id('tenant', tenant)}:{config.check_id('user', user)}}}:"


def cache_key(tenant: str, user: str, kind: str, ident: str = "") -> str:
    return cache_prefix(tenant, user) + kind + (f":{ident}" if ident else "")


# ------------------------------------------------------------------ AgentCore Memory
def memory():
    return client("bedrock-agentcore")
