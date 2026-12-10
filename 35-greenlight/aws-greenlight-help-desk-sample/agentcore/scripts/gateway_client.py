"""Minimal MCP client for the sample's gateway (JSON-RPC over streamable HTTP, SigV4).

Each conversation uses its own policy session id: the gateway never generates one,
and temporal policy is scoped to it. Every call also carries a W3C `traceparent`
whose trace id is derived from the session id, so the gateway logs group one
conversation under one trace id.

Each tool call's decision also goes to logs/gateway-decisions.jsonl, a local record of what the
gateway allowed and denied.
"""

import json
import os
import re
import secrets
import time
import urllib.error
import urllib.request
import uuid
from urllib.parse import urlparse

import common
from botocore.auth import SigV4Auth
from botocore.awsrequest import AWSRequest

SERVICE = "bedrock-agentcore"
SESSION_HEADER = "x-amzn-bedrock-agentcore-policy-session-id"
POLICY_DENIED = "policy_denied"
THROTTLE_RETRY_DELAYS_SECONDS = (2, 5, 10)
DECISION_LOG = os.path.join(common.DEMO, "logs", "gateway-decisions.jsonl")
# "… denied due to <policyId>, <policyId>]", the only trace of which policies denied the call.
DENIED_BY = re.compile(r"denied due to ([^\]]+)\]")
TOOL_NAME_DELIMITER = "___"


class GatewayError(RuntimeError):
    pass


def traceparent(session_id):
    return f"00-{uuid.UUID(session_id).hex}-{secrets.token_hex(8)}-01"


def last_data_frame(raw):
    """SSE responses arrive as `data:` lines; a plain JSON body passes through."""
    frames = [line[5:].strip() for line in raw.splitlines() if line.startswith("data:")]
    return frames[-1] if frames else raw


def post(url, body, session_id, extra_headers=None):
    """POST one signed JSON-RPC body. Returns (status, response headers, raw body)."""
    headers = {
        "Content-Type": "application/json",
        "Accept": "application/json, text/event-stream",
        SESSION_HEADER: session_id,
        "traceparent": traceparent(session_id),
        "Host": urlparse(url).netloc,
        **(extra_headers or {}),
    }
    signed = AWSRequest(method="POST", url=url, data=body, headers=headers)
    SigV4Auth(common.session().get_credentials(), SERVICE, common.REGION).add_auth(
        signed
    )
    request = urllib.request.Request(
        url, data=body, headers=dict(signed.headers), method="POST"
    )
    try:
        with urllib.request.urlopen(request, timeout=60) as response:
            return response.status, response.headers, response.read().decode()
    except urllib.error.HTTPError as error:
        return error.code, error.headers, error.read().decode(errors="replace")
    except urllib.error.URLError as error:
        raise GatewayError(f"cannot reach {url}: {error.reason}") from None


def denying_policies(reply):
    """The ids of the policies that denied a tools/call reply; None if it wasn't denied."""
    message = (reply.get("error") or {}).get("message") or ""
    found = DENIED_BY.search(message)
    if not found:
        return None
    return [part.strip() for part in found.group(1).split(",") if part.strip()]


def record_decision(session_id, tool, reply, title_of=None):
    """One tools/call decision as a JSON line in DECISION_LOG."""
    denied_by = denying_policies(reply)
    if denied_by is not None:
        verdict = "deny"
    else:
        verdict = "error" if "error" in reply else "permit"
    decision = {
        "time": time.time(),
        "session": session_id,
        "tool": tool.rsplit(TOOL_NAME_DELIMITER, 1)[-1],
        "verdict": verdict,
        "policies": [
            {
                "name": policy_id.rsplit("-", 1)[0],
                "title": title_of(policy_id) if title_of else None,
            }
            for policy_id in denied_by or []
        ],
    }
    try:
        os.makedirs(os.path.dirname(DECISION_LOG), exist_ok=True)
        with open(DECISION_LOG, "a") as handle:
            handle.write(json.dumps(decision) + "\n")
    except OSError:
        pass  # the local record is optional; the call's result isn't


class Gateway:
    """One conversation: one policy session, one trace."""

    def __init__(self, url=None):
        self.url = url or common.need("gateway_url")
        self.session_id = str(uuid.uuid4())
        self.trace_id = uuid.UUID(self.session_id).hex
        self._next_id = 0

    def _rpc(self, method, params=None):
        self._next_id += 1
        payload = {"jsonrpc": "2.0", "id": self._next_id, "method": method}
        if params is not None:
            payload["params"] = params
        body = json.dumps(payload).encode()
        for retry_delay in (*THROTTLE_RETRY_DELAYS_SECONDS, None):
            status, _, raw = post(self.url, body, self.session_id)
            throttled = (
                status == 429 or "Throttl" in raw or "Rate limit exceeded" in raw
            )
            if throttled and retry_delay is not None:
                time.sleep(retry_delay)
                continue
            if status >= 400:
                raise GatewayError(f"HTTP {status}: {raw[:400]}")
            return json.loads(last_data_frame(raw))

    def list_tools(self):
        result = self._rpc("tools/list")
        if "error" in result:
            raise GatewayError(result["error"])
        return result["result"].get("tools", [])

    def call(self, tool, arguments):
        """Invoke one tool. Returns the tool's result, or {"status": "policy_denied", ...}."""
        name = f"{common.TARGET_NAME}{TOOL_NAME_DELIMITER}{tool}"
        result = self._rpc("tools/call", {"name": name, "arguments": arguments})
        record_decision(self.session_id, name, result)
        if "error" in result:
            message = str(result["error"].get("message", result["error"]))
            if "policy" in message.lower():
                return {"status": POLICY_DENIED, "message": message}
            raise GatewayError(message)
        content = result.get("result", {})
        if content.get("structuredContent"):
            return content["structuredContent"]
        text = (content.get("content") or [{}])[0].get("text", "")
        try:
            return json.loads(text)
        except json.JSONDecodeError:
            return {"status": "gateway_error", "message": text}
