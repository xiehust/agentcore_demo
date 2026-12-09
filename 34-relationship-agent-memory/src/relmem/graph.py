"""Neptune Analytics data access. Every query is scoped to (tenant, user).

Node labels
  Person:Self      the user (one per tenant/user)
  Person:Contact   people the user talks about (third parties)
  Alias            a name/nickname; one Alias node may point at several people
  Episode          one ingested message (provenance for every fact)
  Event            an interaction (meal, sports, gift, conflict ...)
Edge labels
  RELATION         typed relation, bi-temporal:
                   valid_from / valid_to   when it is true in the world
                   recorded_at             when the system learned it
                   invalidated_at / invalidated_by  when/why the system closed it
                   source_episode, asserted_by, confidence, sentiment, fact
  ALIAS_OF, MENTIONS, PARTICIPATED_IN, FROM_EPISODE, CO_OCCUR, POSSIBLY_SAME

Every node and edge carries `tenant` and `user` properties; functions here
take them as required arguments and put them in every WHERE clause, so a
query can never reach another user's subgraph.
"""

from __future__ import annotations

import hashlib
import uuid

from . import config
from .clients import cypher, now_iso


def _scope(tenant: str, user: str) -> dict:
    return {"tenant": config.check_id("tenant", tenant), "user": config.check_id("user", user)}


def alias_id(tenant: str, user: str, name: str) -> str:
    return "al-" + hashlib.sha1(f"{tenant}|{user}|{name}".encode()).hexdigest()[:16]


def new_person_id() -> str:
    return "p-" + uuid.uuid4().hex[:12]


# ------------------------------------------------------------------ writes
def ensure_self(tenant: str, user: str) -> str:
    sid = config.self_id(tenant, user)
    cypher("MERGE (s:Person:Self {`~id`: $id}) "
           "ON CREATE SET s.id = $id, s.tenant = $tenant, s.user = $user, s.name = '我', "
           "s.created_at = $now", id=sid, now=now_iso(), **_scope(tenant, user))
    return sid


def create_person(tenant: str, user: str, pid: str, name: str, description: str,
                  needs_confirmation: bool = False) -> None:
    cypher("CREATE (p:Person:Contact {`~id`: $id, id: $id, tenant: $tenant, user: $user, "
           "name: $name, description: $desc, needs_confirmation: $nc, created_at: $now, "
           "closeness: 0.0, pagerank: 0.0})",
           id=pid, name=name, desc=description, nc=needs_confirmation, now=now_iso(),
           **_scope(tenant, user))


def add_alias(tenant: str, user: str, pid: str, name: str) -> None:
    aid = alias_id(tenant, user, name)
    cypher("MERGE (a:Alias {`~id`: $aid}) ON CREATE SET a.tenant = $tenant, a.user = $user, a.name = $name "
           "WITH a MATCH (p:Person) WHERE id(p) = $pid AND p.tenant = $tenant AND p.user = $user "
           "MERGE (a)-[e:ALIAS_OF]->(p) ON CREATE SET e.tenant = $tenant, e.user = $user",
           aid=aid, pid=pid, name=name, **_scope(tenant, user))


def update_person_description(tenant: str, user: str, pid: str, description: str) -> None:
    cypher("MATCH (p:Person) WHERE id(p) = $pid AND p.tenant = $tenant AND p.user = $user "
           "SET p.description = $desc", pid=pid, desc=description, **_scope(tenant, user))


def mark_possibly_same(tenant: str, user: str, new_pid: str, old_pid: str, confidence: float) -> None:
    cypher("MATCH (a:Person), (b:Person) WHERE id(a) = $a AND id(b) = $b "
           "AND a.tenant = $tenant AND a.user = $user AND b.tenant = $tenant AND b.user = $user "
           "MERGE (a)-[e:POSSIBLY_SAME]->(b) SET e.confidence = $c, e.tenant = $tenant, e.user = $user",
           a=new_pid, b=old_pid, c=confidence, **_scope(tenant, user))


def create_episode(tenant: str, user: str, ep: dict) -> None:
    cypher("MERGE (e:Episode {`~id`: $id}) ON CREATE SET e.id = $id, e.tenant = $tenant, "
           "e.user = $user, e.session_id = $sid, e.event_id = $eid, e.content = $content, "
           "e.occurred_at = $at, e.recorded_at = $now",
           id=ep["id"], sid=ep["session_id"], eid=ep["event_id"], content=ep["content"],
           at=ep["occurred_at"], now=now_iso(), **_scope(tenant, user))


def link_mention(tenant: str, user: str, ep_id: str, pid: str) -> None:
    cypher("MATCH (e:Episode), (p:Person) WHERE id(e) = $ep AND id(p) = $pid "
           "AND e.tenant = $tenant AND e.user = $user AND p.tenant = $tenant AND p.user = $user "
           "MERGE (e)-[m:MENTIONS]->(p) ON CREATE SET m.tenant = $tenant, m.user = $user",
           ep=ep_id, pid=pid, **_scope(tenant, user))


def create_event(tenant: str, user: str, ev: dict, participant_ids: list[str]) -> None:
    cypher("MATCH (ep:Episode) WHERE id(ep) = $ep AND ep.tenant = $tenant AND ep.user = $user "
           "CREATE (v:Event {`~id`: $id, id: $id, tenant: $tenant, user: $user, type: $type, "
           "description: $desc, occurred_at: $at, sentiment: $sent})-[f:FROM_EPISODE]->(ep) "
           "SET f.tenant = $tenant, f.user = $user",
           ep=ev["episode_id"], id=ev["id"], type=ev["type"], desc=ev["description"],
           at=ev["occurred_at"], sent=float(ev.get("sentiment", 0.0)), **_scope(tenant, user))
    for pid in participant_ids:
        cypher("MATCH (p:Person), (v:Event) WHERE id(p) = $pid AND id(v) = $vid "
               "AND p.tenant = $tenant AND p.user = $user AND v.tenant = $tenant AND v.user = $user "
               "MERGE (p)-[r:PARTICIPATED_IN]->(v) ON CREATE SET r.tenant = $tenant, r.user = $user",
               pid=pid, vid=ev["id"], **_scope(tenant, user))
    contacts = sorted(p for p in participant_ids if not p.startswith("self-"))
    for i, a in enumerate(contacts):
        for b in contacts[i + 1:]:
            cypher("MATCH (a:Person), (b:Person) WHERE id(a) = $a AND id(b) = $b "
                   "AND a.tenant = $tenant AND a.user = $user AND b.tenant = $tenant AND b.user = $user "
                   "MERGE (a)-[c:CO_OCCUR]->(b) ON CREATE SET c.weight = 0.0, c.tenant = $tenant, c.user = $user "
                   "SET c.weight = c.weight + 1.0", a=a, b=b, **_scope(tenant, user))


def active_relations_between(tenant: str, user: str, src: str, dst: str) -> list[dict]:
    return cypher(
        "MATCH (a:Person)-[r:RELATION]->(b:Person) WHERE id(a) = $a AND id(b) = $b "
        "AND r.tenant = $tenant AND r.user = $user AND r.valid_to IS NULL "
        "RETURN r.id AS id, r.type AS type, r.valid_from AS valid_from",
        a=src, b=dst, **_scope(tenant, user))


def close_relation(tenant: str, user: str, rid: str, valid_to: str, by: str) -> None:
    cypher("MATCH ()-[r:RELATION]->() WHERE r.id = $rid AND r.tenant = $tenant AND r.user = $user "
           "SET r.valid_to = $vt, r.invalidated_at = $now, r.invalidated_by = $by, r.weight = 0.001",
           rid=rid, vt=valid_to, by=by, now=now_iso(), **_scope(tenant, user))


def corroborate_relation(tenant: str, user: str, rid: str, ep_id: str) -> None:
    cypher("MATCH ()-[r:RELATION]->() WHERE r.id = $rid AND r.tenant = $tenant AND r.user = $user "
           "SET r.last_episode = $ep, r.mentions = coalesce(r.mentions, 1) + 1",
           rid=rid, ep=ep_id, **_scope(tenant, user))


def create_relation(tenant: str, user: str, src: str, dst: str, rel: dict) -> None:
    cypher("MATCH (a:Person), (b:Person) WHERE id(a) = $a AND id(b) = $b "
           "AND a.tenant = $tenant AND a.user = $user AND b.tenant = $tenant AND b.user = $user "
           "CREATE (a)-[r:RELATION {id: $id, tenant: $tenant, user: $user, type: $type, "
           "valid_from: $vf, recorded_at: $now, source_episode: $ep, asserted_by: $user, "
           "confidence: $conf, sentiment: $sent, fact: $fact, weight: 0.5, mentions: 1}]->(b)",
           a=src, b=dst, id=rel["id"], type=rel["type"], vf=rel["valid_from"], now=now_iso(),
           ep=rel["episode_id"], conf=float(rel.get("confidence", 0.8)),
           sent=float(rel.get("sentiment", 0.0)), fact=rel["fact"], **_scope(tenant, user))


def normalize_relations(tenant: str, user: str, src: str, dst: str) -> list[dict]:
    """Make the src->dst timeline consistent inside each exclusive group:
    same type twice -> keep the earlier edge (mentions summed);
    a later edge of another type closes the earlier one at its valid_from."""
    from . import ontology

    s = _scope(tenant, user)
    edges = cypher("MATCH (a:Person)-[r:RELATION]->(b:Person) WHERE id(a) = $a AND id(b) = $b "
                   "AND r.tenant = $tenant AND r.user = $user RETURN r.id AS id, r.type AS type, "
                   "r.valid_from AS vf, r.valid_to AS vt, coalesce(r.mentions, 1) AS m "
                   "ORDER BY r.valid_from", a=src, b=dst, **s)
    changes: list[dict] = []
    by_group: dict[str, list[dict]] = {}
    for e in edges:
        g = ontology.RELATIONS[ontology.norm_type(e["type"])]["group"]
        if g in ontology.EXCLUSIVE_GROUPS:
            by_group.setdefault(g, []).append(e)
    for group in by_group.values():
        prev = None
        for cur in group:
            if prev and cur["type"] == prev["type"]:
                cypher("MATCH ()-[r:RELATION]->() WHERE r.id = $keep AND r.tenant = $tenant AND r.user = $user "
                       "SET r.mentions = $m", keep=prev["id"], m=prev["m"] + cur["m"], **s)
                cypher("MATCH ()-[r:RELATION]->() WHERE r.id = $drop AND r.tenant = $tenant AND r.user = $user "
                       "DELETE r", drop=cur["id"], **s)
                prev["m"] += cur["m"]
                changes.append({"action": "deduplicated", "kept": prev["id"], "removed": cur["id"]})
                continue
            if prev and (prev["vt"] is None or prev["vt"] > cur["vf"]):
                close_relation(tenant, user, prev["id"], cur["vf"], cur["id"])
                changes.append({"action": "closed", "edge": prev["id"], "valid_to": cur["vf"],
                                "superseded_by": cur["id"]})
            prev = cur
    return changes


def merge_persons(tenant: str, user: str, keep: str, drop: str, reason: str, confidence: float) -> dict:
    """Merge `drop` into `keep` (both owned by tenant/user): move aliases, edges,
    mentions and participations, then delete `drop`. A MergeLog node records
    what moved so the merge can be audited (and undone by hand)."""
    s = _scope(tenant, user)
    both = cypher("MATCH (p:Contact) WHERE id(p) IN [$k, $d] AND p.tenant = $tenant AND p.user = $user "
                  "RETURN p.id AS id, p.name AS name", k=keep, d=drop, **s)
    if len(both) != 2:
        raise ValueError("merge candidates must both belong to the user")
    dropped_name = next(b["name"] for b in both if b["id"] == drop)
    moved = []
    for label in ("RELATION", "CO_OCCUR"):
        rows = cypher(f"MATCH (a)-[r:{label}]-(b) WHERE id(b) = $d AND r.tenant = $tenant AND r.user = $user "
                      "RETURN properties(r) AS props, id(startNode(r)) AS s, id(endNode(r)) AS e",
                      d=drop, **s)
        for r in rows:
            src = keep if r["s"] == drop else r["s"]
            dst = keep if r["e"] == drop else r["e"]
            if src == dst:
                continue
            cypher(f"MATCH (a), (b) WHERE id(a) = $a AND id(b) = $b AND a.tenant = $tenant AND a.user = $user "
                   f"AND b.tenant = $tenant AND b.user = $user CREATE (a)-[r:{label}]->(b) SET r += $props",
                   a=src, b=dst, props=r["props"], **s)
            moved.append(r["props"].get("id", label))
    for label, pattern in (("ALIAS_OF", "(x:Alias)-[:ALIAS_OF]->(d)"),
                           ("MENTIONS", "(x:Episode)-[:MENTIONS]->(d)")):
        cypher(f"MATCH {pattern} WHERE id(d) = $d AND x.tenant = $tenant AND x.user = $user "
               f"WITH x MATCH (k:Contact) WHERE id(k) = $k MERGE (x)-[e:{label}]->(k) "
               "ON CREATE SET e.tenant = $tenant, e.user = $user", d=drop, k=keep, **s)
    cypher("MATCH (d:Contact)-[:PARTICIPATED_IN]->(v:Event) WHERE id(d) = $d AND v.tenant = $tenant "
           "AND v.user = $user WITH v MATCH (k:Contact) WHERE id(k) = $k MERGE (k)-[e:PARTICIPATED_IN]->(v) "
           "ON CREATE SET e.tenant = $tenant, e.user = $user", d=drop, k=keep, **s)
    log_id = "ml-" + uuid.uuid4().hex[:12]
    cypher("CREATE (m:MergeLog {`~id`: $id, id: $id, tenant: $tenant, user: $user, kept: $k, dropped: $d, "
           "dropped_name: $n, reason: $reason, confidence: $c, moved_edges: $moved, at: $now})",
           id=log_id, k=keep, d=drop, n=dropped_name, reason=reason, c=confidence,
           moved=",".join(moved), now=now_iso(), **s)
    cypher("MATCH (d:Contact) WHERE id(d) = $d AND d.tenant = $tenant AND d.user = $user DETACH DELETE d",
           d=drop, **s)
    cypher("MATCH (k:Contact) WHERE id(k) = $k SET k.needs_confirmation = false", k=keep)
    norm = normalize_relations(tenant, user, self_id_of(tenant, user), keep)
    return {"merge_log": log_id, "kept": keep, "dropped": drop, "moved_edges": len(moved), "normalized": norm}


def self_id_of(tenant: str, user: str) -> str:
    return config.self_id(tenant, user)


# ------------------------------------------------------------------ reads
def roster(tenant: str, user: str) -> list[dict]:
    """All contacts with their aliases and current relation types (for prompts)."""
    rows = cypher(
        "MATCH (p:Contact) WHERE p.tenant = $tenant AND p.user = $user "
        "OPTIONAL MATCH (a:Alias)-[:ALIAS_OF]->(p) "
        "WITH p, collect(DISTINCT a.name) AS aliases "
        "OPTIONAL MATCH (x:Person)-[r:RELATION]->(p) WHERE r.valid_to IS NULL "
        "RETURN p.id AS id, p.name AS name, p.description AS description, aliases, "
        "collect(DISTINCT r.type) AS relations, p.needs_confirmation AS needs_confirmation",
        **_scope(tenant, user))
    return rows


def persons_by_alias(tenant: str, user: str, name: str) -> list[str]:
    rows = cypher("MATCH (a:Alias)-[:ALIAS_OF]->(p:Person) WHERE id(a) = $aid "
                  "AND a.tenant = $tenant AND a.user = $user AND p.tenant = $tenant AND p.user = $user "
                  "RETURN p.id AS id", aid=alias_id(tenant, user, name), **_scope(tenant, user))
    return [r["id"] for r in rows]


def _vec_literal(embedding: list[float]) -> str:
    # Neptune Analytics does not accept query parameters inside CALL, so the
    # embedding is inlined. Only floats produced by the embedding model get here.
    return "[" + ",".join(repr(float(x)) for x in embedding) + "]"


def vector_topk(tenant: str, user: str, embedding: list[float], labels: list[str], k: int = 5) -> list[dict]:
    """Vector search with an in-database pre-filter on label + tenant + user.

    tenant/user are validated by check_id ([a-z0-9-]) and labels are constants,
    so inlining them into the filter literal cannot inject Cypher.
    """
    sc = _scope(tenant, user)
    for lb in labels:
        if lb not in ("Contact", "Event", "Episode", "Person"):
            raise ValueError(lb)
    label_f = (f'{{equals: {{property: "~label", value: "{labels[0]}"}}}}' if len(labels) == 1 else
               "{orAll: [" + ", ".join(f'{{equals: {{property: "~label", value: "{lb}"}}}}' for lb in labels) + "]}")
    vfilter = (f'{{andAll: [{label_f}, {{equals: {{property: "tenant", value: "{sc["tenant"]}"}}}}, '
               f'{{equals: {{property: "user", value: "{sc["user"]}"}}}}]}}')
    rows = cypher(
        f"CALL neptune.algo.vectors.topK.byEmbedding({{embedding: {_vec_literal(embedding)}, "
        f"topK: {int(k)}, vertexFilter: {vfilter}}}) "
        "YIELD node, score WITH node, score WHERE node.tenant = $tenant AND node.user = $user "
        "RETURN id(node) AS id, labels(node) AS labels, score, node.name AS name, "
        "node.description AS description, node.content AS content, node.occurred_at AS occurred_at",
        **sc)
    return rows


def upsert_vector(tenant: str, user: str, node_id: str, embedding: list[float]) -> None:
    cypher("MATCH (n) WHERE id(n) = $id AND n.tenant = $tenant AND n.user = $user "
           f"CALL neptune.algo.vectors.upsert(n, {_vec_literal(embedding)}) YIELD success RETURN success",
           id=node_id, **_scope(tenant, user))


def person_profile(tenant: str, user: str, pid: str) -> dict | None:
    """Profile used for prompts and cached in Valkey: aliases, all relation
    edges (active and closed), recent events, scores."""
    rows = cypher(
        "MATCH (p:Person) WHERE id(p) = $pid AND p.tenant = $tenant AND p.user = $user "
        "OPTIONAL MATCH (a:Alias)-[:ALIAS_OF]->(p) "
        "RETURN p.id AS id, p.name AS name, p.description AS description, "
        "p.closeness AS closeness, p.pagerank AS pagerank, p.community AS community, "
        "p.needs_confirmation AS needs_confirmation, collect(DISTINCT a.name) AS aliases",
        pid=pid, **_scope(tenant, user))
    if not rows:
        return None
    prof = rows[0]
    prof["relations"] = cypher(
        "MATCH (a:Person)-[r:RELATION]-(b:Person) WHERE id(b) = $pid "
        "AND r.tenant = $tenant AND r.user = $user "
        "RETURN r.id AS id, r.type AS type, a.id AS other_id, a.name AS other_name, "
        "startNode(r) = b AS outgoing, r.valid_from AS valid_from, r.valid_to AS valid_to, "
        "r.recorded_at AS recorded_at, r.invalidated_at AS invalidated_at, r.fact AS fact, "
        "r.source_episode AS source_episode ORDER BY r.valid_from",
        pid=pid, **_scope(tenant, user))
    prof["events"] = cypher(
        "MATCH (p:Person)-[:PARTICIPATED_IN]->(v:Event) WHERE id(p) = $pid "
        "AND v.tenant = $tenant AND v.user = $user "
        "OPTIONAL MATCH (o:Person)-[:PARTICIPATED_IN]->(v) WHERE id(o) <> $pid "
        "RETURN v.id AS id, v.type AS type, v.description AS description, "
        "v.occurred_at AS occurred_at, v.sentiment AS sentiment, collect(o.name) AS with "
        "ORDER BY v.occurred_at DESC LIMIT 8",
        pid=pid, **_scope(tenant, user))
    return prof


def ego_network(tenant: str, user: str) -> list[dict]:
    """Every contact with relation edges from the user (1 hop) and scores."""
    return cypher(
        "MATCH (s:Self)-[r:RELATION]->(p:Contact) WHERE s.tenant = $tenant AND s.user = $user "
        "AND r.tenant = $tenant AND r.user = $user "
        "RETURN p.id AS id, p.name AS name, p.closeness AS closeness, p.pagerank AS pagerank, "
        "p.community AS community, r.type AS type, r.valid_from AS valid_from, r.valid_to AS valid_to",
        **_scope(tenant, user))


def two_hop(tenant: str, user: str, pids: list[str]) -> list[dict]:
    """Relations of the matched people to other contacts (2nd hop from the user)."""
    if not pids:
        return []
    return cypher(
        "MATCH (p:Contact)-[r:RELATION]-(q:Contact) WHERE id(p) IN $pids "
        "AND r.tenant = $tenant AND r.user = $user AND q.tenant = $tenant AND q.user = $user "
        "RETURN p.id AS from_id, p.name AS from_name, q.id AS to_id, q.name AS to_name, "
        "r.type AS type, startNode(r) = p AS outgoing, r.valid_from AS valid_from, "
        "r.valid_to AS valid_to, r.fact AS fact",
        pids=pids, **_scope(tenant, user))


def events_of_self(tenant: str, user: str) -> list[dict]:
    return cypher(
        "MATCH (s:Self)-[:PARTICIPATED_IN]->(v:Event)<-[:PARTICIPATED_IN]-(p:Contact) "
        "WHERE s.tenant = $tenant AND s.user = $user AND v.tenant = $tenant AND v.user = $user "
        "RETURN p.id AS pid, v.type AS type, v.occurred_at AS occurred_at, v.sentiment AS sentiment",
        **_scope(tenant, user))


def set_closeness(tenant: str, user: str, values: dict[str, float]) -> None:
    for pid, c in values.items():
        cypher("MATCH (p:Contact) WHERE id(p) = $pid AND p.tenant = $tenant AND p.user = $user "
               "SET p.closeness = $c "
               "WITH p MATCH (s:Self)-[r:RELATION]->(p) WHERE r.valid_to IS NULL SET r.weight = $w",
               pid=pid, c=c, w=max(c, 0.001), **_scope(tenant, user))
