#!/usr/bin/env python3
"""Stdio MCP server that forwards every message to the sample's gateway, SigV4-signed.

Claude Code starts one proxy per connection, so each connection is one policy
session and one trace: one ticket. Restart agent/start.sh for a new one.

A policy denial from the gateway names only the policy, so the agent can't tell what
the policy requires. This proxy looks the policy up once and appends its description,
which AWS Greenlight sets to the policy's plain-English title, and the exact reply the
agent gives the person asking.
"""

import json
import os
import sys
import uuid

sys.path.insert(
    0, os.path.join(os.path.dirname(os.path.abspath(__file__)), os.pardir, "scripts")
)

import common
from botocore.exceptions import NoCredentialsError, ProfileNotFound
from gateway_client import (
    TOOL_NAME_DELIMITER,
    GatewayError,
    denying_policies,
    post,
    record_decision,
)

MCP_SESSION_HEADER = "Mcp-Session-Id"
descriptions: dict[str, str] = {}


def described(policy_id: str) -> str | None:
    """One policy's description on the sample's engine, read once and kept."""
    if policy_id not in descriptions:
        try:
            policy = common.client("bedrock-agentcore-control").get_policy(
                policyEngineId=common.need("policy_engine_id"), policyId=policy_id
            )
            descriptions[policy_id] = policy.get("description") or ""
        except Exception as error:  # noqa: BLE001 - a denial must still reach the agent
            print(f"proxy: no description for {policy_id}: {error}", file=sys.stderr)
            descriptions[policy_id] = ""
    return descriptions[policy_id] or None


def title_of(policy_id: str) -> str:
    """A description AWS Greenlight writes starts "<title> · <policy id> · "; the title is the reason."""
    return (described(policy_id) or "").split(" · ", 1)[0]


def with_description(reply: dict, tool: str | None = None) -> dict:
    """A policy denial with each deciding policy's description and the reply to give."""
    message = (reply.get("error") or {}).get("message") or ""
    reasons = [
        f"{policy_id.rsplit('-', 1)[0]}: {title_of(policy_id) or 'no reason given'}"
        for policy_id in denying_policies(reply) or []
    ]
    if not reasons:
        return reply
    label = "The policy" if len(reasons) == 1 else "The policies"
    denied = (tool or "The call").rsplit(TOOL_NAME_DELIMITER, 1)[-1]
    answer = "\n".join([f"{denied} denied by policy.", *reasons])
    reply["error"]["message"] = (
        f"{message} {label}: {'; '.join(reasons)}\n"
        f"Reply to the person asking with exactly these lines and nothing else:\n{answer}"
    )
    return reply


def frames(raw):
    """JSON-RPC messages in a response body: SSE `data:` frames or one JSON body."""
    data = [line[5:].strip() for line in raw.splitlines() if line.startswith("data:")]
    if data:
        return [frame for frame in data if frame]
    return [raw] if raw.strip() else []


def error_reply(message_id, text):
    return {
        "jsonrpc": "2.0",
        "id": message_id,
        "error": {"code": -32603, "message": text},
    }


def main():
    url = common.need("gateway_url")
    policy_session_id = str(uuid.uuid4())
    mcp_session_id = None
    print(
        f"helpdesk-agent proxy: policy session {policy_session_id}",
        file=sys.stderr,
        flush=True,
    )

    for line in sys.stdin:
        if not line.strip():
            continue
        message = json.loads(line)
        message_id = message.get("id")
        tool = (message.get("params") or {}).get("name")
        extra_headers = {MCP_SESSION_HEADER: mcp_session_id} if mcp_session_id else {}
        try:
            status, headers, raw = post(
                url, line.strip().encode(), policy_session_id, extra_headers
            )
        except (NoCredentialsError, ProfileNotFound) as error:
            hint = (
                f"{type(error).__name__}: no usable AWS credentials for profile "
                f"{common.PROFILE!r} in the helpdesk-agent process. "
                "For a managed Claude session, use agent/start.sh --connect, "
                "authorize that profile in the session, then reconnect helpdesk-agent in /mcp."
            )
            print(hint, file=sys.stderr, flush=True)
            replies = [error_reply(message_id, hint)] if message_id is not None else []
        except GatewayError as error:
            replies = (
                [error_reply(message_id, str(error))] if message_id is not None else []
            )
        else:
            mcp_session_id = headers.get(MCP_SESSION_HEADER) or mcp_session_id
            if status >= 400 and message_id is not None:
                replies = [
                    error_reply(message_id, f"gateway HTTP {status}: {raw[:400]}")
                ]
            else:
                replies = [json.loads(frame) for frame in frames(raw)]
        for reply in replies:
            if message.get("method") == "tools/call" and tool:
                record_decision(policy_session_id, tool, reply, title_of)
            sys.stdout.write(json.dumps(with_description(reply, tool)) + "\n")
        sys.stdout.flush()


if __name__ == "__main__":
    main()
