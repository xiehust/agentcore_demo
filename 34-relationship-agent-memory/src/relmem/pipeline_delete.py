"""Cascade delete by personId or userId (report section 6, multi-tenancy and deletion).

States of the delete state machine (Standard workflow, so every run keeps its
execution history), one function each:
  audit_start -> verify -> delete_graph -> delete_search -> delete_memory
  -> invalidate_cache -> recompute -> audit_finish        (any error -> audit_fail)

What gets removed for scope=person:
  Neptune   the Person node, its RELATION/CO_OCCUR/... edges, aliases used only
            by this person, events whose only other participant is the user;
            episodes and shared events that also mention others are kept but
            redacted (every alias replaced) and re-embedded
  OpenSearch person/fact docs; episode/event docs are rewritten redacted
  AgentCore every record under /tenant/t/actor/u/person/p/ and every raw
            short-term event the person was mentioned in
  Valkey    all cached profiles of this user (other profiles may mention p)
State output carries ids and counts only, never names, so the Step Functions
history and the audit table do not keep the data that was deleted.
"""

from __future__ import annotations

import re

from . import config, graph, memory, search
from .algorithms import run_all
from .clients import cache, cache_prefix, client, cypher, embed, now_iso

REDACTED = "某人（已删除）"


def _scope(state: dict) -> tuple[str, str]:
    return config.check_id("tenant", state["tenant"]), config.check_id("user", state["user"])


def _audit_update(audit_id: str, fields: dict) -> None:
    names = {f"#k{i}": k for i, k in enumerate(fields)}
    values = {f":v{i}": v for i, v in enumerate(fields.values())}
    client("dynamodb").update_item(
        TableName=config.AUDIT_TABLE, Key={"audit_id": {"S": audit_id}},
        UpdateExpression="SET " + ", ".join(f"#k{i} = :v{i}" for i in range(len(fields))),
        ExpressionAttributeNames=names,
        ExpressionAttributeValues={k: {"S": str(v)} for k, v in values.items()})


def audit_start(state: dict) -> dict:
    tenant, user = _scope(state)
    if state["scope"] not in ("person", "user"):
        raise ValueError("scope must be person or user")
    if state["scope"] == "person":
        config.check_id("person", state["person_id"])
    _audit_update(state["audit_id"], {
        "scope": state["scope"], "tenant": tenant, "user": user,
        "person_id": state.get("person_id", "-"), "requested_by": state.get("requested_by", "unknown"),
        "status": "STARTED", "started_at": now_iso()})
    state["counts"] = {}
    return state


def verify(state: dict) -> dict:
    """Ownership check against the graph (authoritative), not against the request."""
    tenant, user = _scope(state)
    if state["scope"] == "person":
        rows = cypher("MATCH (p:Contact) WHERE id(p) = $pid RETURN p.tenant AS tenant, p.user AS user",
                      pid=state["person_id"])
        if not rows:
            raise LookupError("PersonNotFound")
        if rows[0]["tenant"] != tenant or rows[0]["user"] != user:
            raise PermissionError("PersonNotOwnedByUser")
        rels = cypher("MATCH (p:Contact)-[r:RELATION]-() WHERE id(p) = $pid RETURN r.id AS id",
                      pid=state["person_id"])
        state["relation_ids"] = [r["id"] for r in rels]
    return state


def _redact(text: str, names: list[str]) -> str:
    for n in sorted(names, key=len, reverse=True):
        text = text.replace(n, REDACTED)
    return re.sub(f"({re.escape(REDACTED)})+", REDACTED, text)


def delete_graph(state: dict) -> dict:
    tenant, user = _scope(state)
    s = {"tenant": tenant, "user": user}
    if state["scope"] == "user":
        n = cypher("MATCH (n) WHERE n.tenant = $tenant AND n.user = $user RETURN count(n) AS n", **s)
        cypher("MATCH (n) WHERE n.tenant = $tenant AND n.user = $user DETACH DELETE n", **s)
        state["counts"]["graph_nodes_deleted"] = n[0]["n"] if n else 0
        return state
    pid = state["person_id"]
    prof = graph.person_profile(tenant, user, pid)
    names = list({prof["name"], *prof["aliases"]}) if prof else []
    # episodes that mention the person: redact, re-embed, remember the raw event to delete
    eps = cypher("MATCH (e:Episode)-[:MENTIONS]->(p:Person) WHERE id(p) = $pid "
                 "AND e.tenant = $tenant AND e.user = $user "
                 "OPTIONAL MATCH (e)-[:MENTIONS]->(o:Contact) WHERE id(o) <> $pid "
                 "RETURN e.id AS id, e.content AS content, e.session_id AS session_id, "
                 "e.event_id AS event_id, e.occurred_at AS occurred_at, collect(o.id) AS others",
                 pid=pid, **s)
    raw_events, ep_deleted = [], []
    for e in eps:
        raw_events.append({"session_id": e["session_id"], "event_id": e["event_id"]})
        if not e["others"]:
            # the message was only about this person: drop it entirely
            cypher("MATCH (e:Episode) WHERE id(e) = $id AND e.tenant = $tenant AND e.user = $user "
                   "DETACH DELETE e", id=e["id"], **s)
            ep_deleted.append(e["id"])
            continue
        red = _redact(e["content"], names)
        cypher("MATCH (e:Episode) WHERE id(e) = $id AND e.tenant = $tenant AND e.user = $user "
               "SET e.content = $c, e.redacted_at = $now", id=e["id"], c=red, now=now_iso(), **s)
        graph.upsert_vector(tenant, user, e["id"], embed(red))
        search.upsert(tenant, user, "episode", e["id"], e["occurred_at"][:10], red, e["others"],
                      occurred_at=e["occurred_at"][:10])
    # events: delete if nobody else (besides the user) took part, otherwise redact
    evs = cypher("MATCH (p:Person)-[:PARTICIPATED_IN]->(v:Event) WHERE id(p) = $pid "
                 "AND v.tenant = $tenant AND v.user = $user "
                 "OPTIONAL MATCH (o:Contact)-[:PARTICIPATED_IN]->(v) WHERE id(o) <> $pid "
                 "RETURN v.id AS id, v.type AS type, v.description AS d, v.occurred_at AS at, "
                 "collect(o.id) AS others", pid=pid, **s)
    ev_deleted, ev_redacted = [], 0
    for v in evs:
        if not v["others"]:
            cypher("MATCH (v:Event) WHERE id(v) = $id AND v.tenant = $tenant AND v.user = $user "
                   "DETACH DELETE v", id=v["id"], **s)
            ev_deleted.append(v["id"])
        else:
            red = _redact(v["d"], names)
            cypher("MATCH (v:Event) WHERE id(v) = $id AND v.tenant = $tenant AND v.user = $user "
                   "SET v.description = $d", id=v["id"], d=red, **s)
            graph.upsert_vector(tenant, user, v["id"], embed(red))
            search.upsert(tenant, user, "event", v["id"], v["type"], red, v["others"], occurred_at=v["at"])
            ev_redacted += 1
    # search docs that stay (shared events/episodes) must not keep the name or the id
    os_rewritten = 0
    for d in search.find_ids(tenant, user, person_id=pid):
        if d["doc_type"] not in ("event", "episode"):
            continue
        src = search.get(tenant, user, d["doc_type"], d["ref_id"])
        if src and d["ref_id"] not in ev_deleted and d["ref_id"] not in ep_deleted:
            search.upsert(tenant, user, d["doc_type"], d["ref_id"], _redact(src["title"], names),
                          _redact(src["text"], names), [x for x in src["person_ids"] if x != pid],
                          occurred_at=src.get("occurred_at", ""))
            os_rewritten += 1
    # aliases used only by this person, then the person (DETACH removes all its edges)
    al = cypher("MATCH (a:Alias)-[:ALIAS_OF]->(p:Person) WHERE id(p) = $pid AND a.tenant = $tenant "
                "AND a.user = $user OPTIONAL MATCH (a)-[:ALIAS_OF]->(o:Person) WHERE id(o) <> $pid "
                "WITH a, count(o) AS others WHERE others = 0 DETACH DELETE a RETURN count(*) AS n",
                pid=pid, **s)
    cypher("MATCH (p:Contact) WHERE id(p) = $pid AND p.tenant = $tenant AND p.user = $user "
           "DETACH DELETE p", pid=pid, **s)
    # merge logs keep the dropped duplicate's name: remove them with the person
    ml = cypher("MATCH (m:MergeLog) WHERE m.tenant = $tenant AND m.user = $user AND (m.kept = $pid OR m.dropped = $pid) "
                "DETACH DELETE m RETURN count(*) AS n", pid=pid, **s)
    state["raw_events"] = raw_events
    state["deleted_event_ids"] = ev_deleted
    state["deleted_episode_ids"] = ep_deleted
    state["counts"].update({"episodes_deleted": len(ep_deleted),
                            "episodes_redacted": len(eps) - len(ep_deleted), "events_deleted": len(ev_deleted),
                            "events_redacted": ev_redacted, "aliases_deleted": al[0]["n"] if al else 0,
                            "person_nodes_deleted": 1 if prof else 0,
                            "merge_logs_deleted": ml[0]["n"] if ml else 0,
                            "search_docs_redacted": os_rewritten})
    return state


def delete_search(state: dict) -> dict:
    tenant, user = _scope(state)
    if state["scope"] == "user":
        ids = [d["id"] for d in search.find_ids(tenant, user, size=1000)]
    else:
        pid = state["person_id"]
        ids = [search.doc_id(tenant, user, "person", pid)]
        ids += [search.doc_id(tenant, user, "fact", r) for r in state.get("relation_ids", [])]
        ids += [search.doc_id(tenant, user, "event", e) for e in state.get("deleted_event_ids", [])]
        ids += [search.doc_id(tenant, user, "episode", e) for e in state.get("deleted_episode_ids", [])]
        ids += [d["id"] for d in search.find_ids(tenant, user, person_id=pid)
                if d["doc_type"] in ("person", "fact")]
    state["counts"]["search_docs_deleted"] = search.delete_ids(sorted(set(ids)))
    return state


def delete_memory(state: dict) -> dict:
    tenant, user = _scope(state)
    if state["scope"] == "user":
        ns = config.person_namespace(tenant, user)
        raw = memory.list_actor_events(tenant, user)
    else:
        ns = config.person_namespace(tenant, user, state["person_id"])
        raw = state.get("raw_events", [])
    recs = [r["memoryRecordId"] for r in memory.list_records(ns)]
    state["counts"]["memory_records_deleted"] = memory.delete_records(recs) if recs else 0
    n = 0
    for e in raw:
        try:
            memory.delete_event(tenant, user, e["session_id"], e["event_id"])
            n += 1
        except client("bedrock-agentcore").exceptions.ResourceNotFoundException:
            pass
    state["counts"]["memory_events_deleted"] = n
    state["memory_namespace"] = ns
    state.pop("raw_events", None)
    return state


def invalidate_cache(state: dict) -> dict:
    tenant, user = _scope(state)
    keys = list(cache().scan_iter(match=cache_prefix(tenant, user) + "*", count=500))
    state["counts"]["cache_keys_deleted"] = cache().delete(*keys) if keys else 0
    return state


def recompute(state: dict) -> dict:
    tenant, user = _scope(state)
    if state["scope"] == "person":
        run_all([(tenant, user)])
    return state


def audit_finish(state: dict) -> dict:
    _audit_update(state["audit_id"], {"status": "SUCCEEDED", "finished_at": now_iso(),
                                      **{f"count_{k}": v for k, v in state["counts"].items()}})
    return {"audit_id": state["audit_id"], "status": "SUCCEEDED", "counts": state["counts"]}


def audit_fail(state: dict) -> dict:
    err = state.get("error", {})
    _audit_update(state["audit_id"], {"status": "FAILED", "finished_at": now_iso(),
                                      "error": f"{err.get('Error', '')}: {str(err.get('Cause', ''))[:300]}"})
    return {"audit_id": state["audit_id"], "status": "FAILED", "error": err.get("Error")}
