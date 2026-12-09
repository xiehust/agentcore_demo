"""AgentCore Runtime entry point (report section 6: App -> AgentCore Runtime).

Inbound auth is a Cognito JWT checked by AgentCore before the request reaches
this container (customJWTAuthorizer). Tenant and user come from the verified
token claims (`custom:tenant`, `cognito:username`), never from the payload,
so a caller can only read, write or delete inside its own namespace.

Payload {"action": ...}
  chat    {"text", "occurred_at"?}  store the turn as an AgentCore Memory
                                    event and queue it for the write pipeline
  ask     {"question"}              answer with the read pipeline
  forget  {"person_id"}             start the cascade-delete workflow for one
                                    of the caller's own contacts
"""

from __future__ import annotations

import base64
import json
import logging
import time
import uuid
from datetime import datetime, timezone

from bedrock_agentcore.runtime import BedrockAgentCoreApp

from relmem import config, graph, memory, pipeline_read
from relmem.clients import client, now_iso

logging.basicConfig(level=logging.INFO)
log = logging.getLogger("relmem")
app = BedrockAgentCoreApp()


def _identity(context) -> tuple[str, str]:
    headers = (getattr(context, "request_headers", None) or {})
    auth = headers.get("Authorization", "")
    if not auth.lower().startswith("bearer "):
        raise PermissionError("missing bearer token")  # fail closed
    # The signature, issuer, audience and expiry were verified by AgentCore's
    # JWT authorizer; here we only read the claims.
    body = auth.split()[1].split(".")[1]
    claims = json.loads(base64.urlsafe_b64decode(body + "=" * (-len(body) % 4)))
    tenant = claims.get("custom:tenant")
    user = claims.get("cognito:username")
    if not tenant or not user:
        raise PermissionError("token has no tenant/user claim")
    return config.check_id("tenant", tenant), config.check_id("user", user)


def _iso(s: str | None) -> str:
    if not s:
        return now_iso()
    dt = datetime.fromisoformat(s.replace("Z", "+00:00"))
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def chat(tenant: str, user: str, session_id: str, payload: dict) -> dict:
    text = str(payload["text"])[:4000]
    occurred_at = _iso(payload.get("occurred_at"))
    event_id = memory.create_event(tenant, user, session_id, text, occurred_at)
    body = {"tenant": tenant, "user": user, "session_id": session_id, "event_id": event_id,
            "occurred_at": occurred_at}
    msg = client("sqs").send_message(
        QueueUrl=config.QUEUE_URL, MessageBody=json.dumps(body),
        MessageGroupId=config.actor_id(tenant, user),  # FIFO per user: episodes apply in order
        MessageDeduplicationId=uuid.uuid5(uuid.NAMESPACE_URL, event_id).hex)
    return {"stored": {"memory_event_id": event_id, "actor_id": config.actor_id(tenant, user),
                       "session_id": session_id, "occurred_at": occurred_at},
            "queued": msg["MessageId"]}


def forget(tenant: str, user: str, payload: dict) -> dict:
    pid = config.check_id("person", payload["person_id"])
    if not graph.person_profile(tenant, user, pid):
        # Do not reveal whether the id exists under another user.
        return {"error": "no such person in your memory"}
    audit_id = f"del-{int(time.time())}-{uuid.uuid4().hex[:8]}"
    ex = client("stepfunctions").start_execution(
        stateMachineArn=config.DELETE_SM_ARN, name=audit_id,
        input=json.dumps({"audit_id": audit_id, "scope": "person", "tenant": tenant, "user": user,
                          "person_id": pid, "requested_by": f"runtime-user:{tenant}/{user}"}))
    return {"audit_id": audit_id, "execution_arn": ex["executionArn"]}


@app.entrypoint
def invoke(payload, context=None):
    t0 = time.time()
    tenant, user = _identity(context)
    session_id = getattr(context, "session_id", None) or f"s-{uuid.uuid4().hex}"
    action = (payload or {}).get("action", "ask")
    try:
        if action == "chat":
            out = chat(tenant, user, session_id, payload)
        elif action == "ask":
            out = pipeline_read.answer(tenant, user, str(payload["question"])[:2000])
        elif action == "forget":
            out = forget(tenant, user, payload)
        else:
            out = {"error": f"unknown action {action}"}
    except (ValueError, KeyError) as exc:  # bad input: answer, do not crash the session
        out = {"error": f"bad request: {exc}"}
    return {"tenant": tenant, "user": user, "action": action, "secs": round(time.time() - t0, 2), **out}


if __name__ == "__main__":
    app.run()
