"""AgentCore Memory: short-term events (raw turns) and per-person records.

Short-term: one event per user message, actorId = "<tenant>_<user>".
Long-term:  records written by the pipeline into
            /tenant/{t}/actor/{userId}/person/{personId}/
            with metadata tenant_id, person_id, relation_type, record_kind
            (all four are indexed keys on the memory, so they can be filtered).
"""

from __future__ import annotations

import hashlib
from datetime import datetime

from . import config
from .clients import memory


def _dt(iso: str) -> datetime:
    return datetime.fromisoformat(iso.replace("Z", "+00:00"))


def create_event(tenant: str, user: str, session_id: str, text: str, occurred_at: str) -> str:
    resp = memory().create_event(
        memoryId=config.MEMORY_ID, actorId=config.actor_id(tenant, user), sessionId=session_id,
        eventTimestamp=_dt(occurred_at),
        payload=[{"conversational": {"content": {"text": text}, "role": "USER"}}],
        metadata={"tenant_id": {"stringValue": tenant}},
    )
    return resp["event"]["eventId"]


def get_event_text(tenant: str, user: str, session_id: str, event_id: str) -> str:
    ev = memory().get_event(memoryId=config.MEMORY_ID, actorId=config.actor_id(tenant, user),
                            sessionId=session_id, eventId=event_id)["event"]
    return "\n".join(p["conversational"]["content"]["text"] for p in ev["payload"]
                     if "conversational" in p)


def delete_event(tenant: str, user: str, session_id: str, event_id: str) -> None:
    memory().delete_event(memoryId=config.MEMORY_ID, actorId=config.actor_id(tenant, user),
                          sessionId=session_id, eventId=event_id)


def list_actor_events(tenant: str, user: str) -> list[dict]:
    actor = config.actor_id(tenant, user)
    out = []
    try:
        sessions = memory().list_sessions(memoryId=config.MEMORY_ID, actorId=actor).get("sessionSummaries", [])
    except memory().exceptions.ResourceNotFoundException:  # actor has no events (yet / any more)
        return []
    for s in sessions:
        token = None
        while True:
            kw = {"memoryId": config.MEMORY_ID, "actorId": actor, "sessionId": s["sessionId"],
                  "includePayloads": False, "maxResults": 100}
            if token:
                kw["nextToken"] = token
            resp = memory().list_events(**kw)
            out += [{"session_id": s["sessionId"], "event_id": e["eventId"]} for e in resp.get("events", [])]
            token = resp.get("nextToken")
            if not token:
                break
    return out


def list_records(namespace: str) -> list[dict]:
    """Records under a namespace prefix (namespacePath = hierarchical)."""
    out, token = [], None
    while True:
        kw = {"memoryId": config.MEMORY_ID, "namespacePath": namespace, "maxResults": 100}
        if token:
            kw["nextToken"] = token
        resp = memory().list_memory_records(**kw)
        out += resp.get("memoryRecordSummaries", [])
        token = resp.get("nextToken")
        if not token:
            return out


def delete_records(record_ids: list[str]) -> int:
    n = 0
    for i in range(0, len(record_ids), 100):
        chunk = record_ids[i:i + 100]
        resp = memory().batch_delete_memory_records(
            memoryId=config.MEMORY_ID, records=[{"memoryRecordId": r} for r in chunk])
        n += len(resp.get("successfulRecords", chunk))
    return n


def replace_person_records(tenant: str, user: str, person_id: str, facts: list[dict]) -> dict:
    """Rewrite the person's namespace: delete its records, then create one record per fact.

    facts: [{"text", "relation_type", "kind", "timestamp"}]
    """
    ns = config.person_namespace(tenant, user, person_id)
    old = [r["memoryRecordId"] for r in list_records(ns)]
    deleted = delete_records(old) if old else 0
    records = []
    for f in facts[:100]:
        rid = hashlib.sha1(f"{ns}|{f['text']}".encode()).hexdigest()[:40]
        records.append({
            "requestIdentifier": rid,
            "namespaces": [ns],
            "content": {"text": f["text"]},
            "timestamp": _dt(f["timestamp"]),
            "metadata": {
                "tenant_id": {"stringValue": tenant},
                "person_id": {"stringValue": person_id},
                "relation_type": {"stringValue": f.get("relation_type") or "none"},
                "record_kind": {"stringValue": f.get("kind", "fact")},
            },
        })
    created = 0
    if records:
        resp = memory().batch_create_memory_records(memoryId=config.MEMORY_ID, records=records)
        created = len(resp.get("successfulRecords", []))
        failed = resp.get("failedRecords", [])
        if failed:
            raise RuntimeError(f"batch_create_memory_records failed: {failed[:3]}")
    return {"namespace": ns, "deleted": deleted, "created": created}


def retrieve_person(tenant: str, user: str, person_id: str, query: str, top_k: int = 5) -> list[dict]:
    """Semantic search inside the user's namespace, filtered by person_id metadata."""
    resp = memory().retrieve_memory_records(
        memoryId=config.MEMORY_ID, namespacePath=config.person_namespace(tenant, user),
        searchCriteria={"searchQuery": query, "topK": top_k, "metadataFilters": [{
            "left": {"metadataKey": "person_id"}, "operator": "EQUALS_TO",
            "right": {"metadataValue": {"stringValue": person_id}}}]})
    return [{"text": r["content"]["text"], "score": r.get("score"), "namespaces": r.get("namespaces")}
            for r in resp.get("memoryRecordSummaries", [])]
