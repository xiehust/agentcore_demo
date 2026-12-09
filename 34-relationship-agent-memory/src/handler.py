"""Lambda entry point for every Step Functions state, the scheduled
algorithms job and read-only inspection used by the demo scripts.

The function runs in the private subnets; it is invoked only by Step
Functions, EventBridge Scheduler and IAM principals allowed
lambda:InvokeFunction (no function URL, no API Gateway).
"""

from __future__ import annotations

import json
import logging
import os

from relmem import algorithms, config, graph, memory, pipeline_delete, pipeline_write, search
from relmem.clients import cache, cache_prefix, cypher

logging.getLogger().setLevel(logging.INFO)
log = logging.getLogger("relmem")

WRITE_STEPS = {
    "extract": pipeline_write.extract,
    "resolve": pipeline_write.resolve,
    "write_graph": pipeline_write.write_graph,
    "index": pipeline_write.index,
}
DELETE_STEPS = {name: getattr(pipeline_delete, name) for name in (
    "audit_start", "verify", "delete_graph", "delete_search", "delete_memory",
    "invalidate_cache", "recompute", "audit_finish", "audit_fail")}


def inspect(ev: dict) -> dict:
    """Read-only views of what the stores hold for one tenant/user."""
    tenant, user = config.check_id("tenant", ev["tenant"]), config.check_id("user", ev["user"])
    s = {"tenant": tenant, "user": user}
    what = ev.get("what", "graph")
    if what == "graph":
        persons = cypher(
            "MATCH (p:Contact) WHERE p.tenant = $tenant AND p.user = $user "
            "OPTIONAL MATCH (a:Alias)-[:ALIAS_OF]->(p) "
            "RETURN p.id AS id, p.name AS name, collect(a.name) AS aliases, p.closeness AS closeness, "
            "p.pagerank AS pagerank, p.community AS community, p.needs_confirmation AS needs_confirmation "
            "ORDER BY p.name", **s)
        rels = cypher(
            "MATCH (a:Person)-[r:RELATION]->(b:Person) WHERE r.tenant = $tenant AND r.user = $user "
            "RETURN a.name AS from_name, r.type AS type, b.name AS to_name, r.valid_from AS valid_from, "
            "r.valid_to AS valid_to, r.recorded_at AS recorded_at, r.invalidated_at AS invalidated_at, "
            "r.invalidated_by AS invalidated_by, r.id AS id, r.source_episode AS source_episode, "
            "r.mentions AS mentions, r.fact AS fact ORDER BY b.name, r.valid_from", **s)
        maybe = cypher(
            "MATCH (a:Person)-[e:POSSIBLY_SAME]->(b:Person) WHERE e.tenant = $tenant AND e.user = $user "
            "RETURN a.name AS new_person, a.id AS new_id, b.name AS candidate, b.id AS candidate_id, "
            "e.confidence AS confidence", **s)
        merges = cypher(
            "MATCH (m:MergeLog) WHERE m.tenant = $tenant AND m.user = $user "
            "RETURN m.id AS id, m.kept AS kept, m.dropped AS dropped, m.dropped_name AS dropped_name, "
            "m.reason AS reason, m.confidence AS confidence, m.moved_edges AS moved_edges, m.at AS at", **s)
        counts = cypher("MATCH (n) WHERE n.tenant = $tenant AND n.user = $user "
                        "RETURN labels(n) AS labels, count(n) AS n", **s)
        return {"persons": persons, "relations": rels, "possibly_same": maybe, "merge_logs": merges,
                "node_counts": counts}
    if what == "find_person":
        name = ev["name"]
        pid = ev.get("person_id", "")
        g_alias = graph.persons_by_alias(tenant, user, name)
        g_text = cypher("MATCH (n) WHERE n.tenant = $tenant AND n.user = $user AND "
                        "(n.name CONTAINS $q OR n.content CONTAINS $q OR n.description CONTAINS $q "
                        "OR n.fact CONTAINS $q) RETURN labels(n) AS labels, id(n) AS id", q=name, **s)
        g_edges = cypher("MATCH ()-[r:RELATION]->() WHERE r.tenant = $tenant AND r.user = $user "
                         "AND r.fact CONTAINS $q RETURN r.id AS id", q=name, **s)
        g_node = cypher("MATCH (n) WHERE id(n) = $pid RETURN id(n) AS id", pid=pid) if pid else []
        os_hits = [{"doc_type": h["doc_type"], "ref_id": h["ref_id"], "text": h["text"][:80]}
                   for h in search.bm25(tenant, user, name, size=20) if name in h["text"] or name in h["title"]]
        os_by_pid = search.find_ids(tenant, user, person_id=pid) if pid else []
        ns = config.person_namespace(tenant, user, pid) if pid else None
        mem_ns = memory.list_records(ns) if ns else []
        mem_all = [r for r in memory.list_records(config.person_namespace(tenant, user))
                   if name in r["content"]["text"]]
        mem_filter = memory.retrieve_person(tenant, user, pid, name) if pid else []
        events = memory.list_actor_events(tenant, user)
        raw_hits = []
        for e in events:
            if name in memory.get_event_text(tenant, user, e["session_id"], e["event_id"]):
                raw_hits.append(e["event_id"])
        return {"name": name, "person_id": pid,
                "neptune": {"alias_lookup": g_alias, "nodes_with_text": g_text, "relation_facts": g_edges,
                            "person_node": g_node},
                "opensearch": {"bm25_hits_containing_name": os_hits, "docs_tagged_person_id": os_by_pid},
                "agentcore": {"records_in_person_namespace": len(mem_ns),
                              "records_in_user_namespace_containing_name": len(mem_all),
                              "retrieve_with_person_id_filter": len(mem_filter),
                              "raw_events_total": len(events), "raw_events_containing_name": len(raw_hits)},
                "cache_keys": sorted(cache().scan_iter(match=cache_prefix(tenant, user) + "*", count=500))}
    if what == "algorithms":
        return {"scores": algorithms.snapshot(tenant, user)}
    raise ValueError(f"unknown inspect view {what}")


def handler(event, context):
    step = event.get("step")
    log.info("step=%s", step)
    if step == "load":
        records = event["input"] if isinstance(event["input"], list) else [event["input"]]
        return pipeline_write.load(json.loads(records[0]["body"]))
    if step in WRITE_STEPS:
        if event["input"].get("already_processed"):
            return event["input"]
        return WRITE_STEPS[step](event["input"])
    if step in DELETE_STEPS:
        if step == "audit_fail":
            state = {**event["state"], "error": event.get("error", {})}
        else:
            state = event["input"]
        return DELETE_STEPS[step](state)
    if step == "algorithms":
        return algorithms.run_all()
    if step == "init_index":
        return {"created": search.ensure_index()}
    if step == "inspect":
        return inspect(event)
    if step == "cypher" and os.environ.get("DEBUG_CYPHER") == "1":
        return cypher(event["query"], **event.get("params", {}))
    raise ValueError(f"unknown step {step}")
