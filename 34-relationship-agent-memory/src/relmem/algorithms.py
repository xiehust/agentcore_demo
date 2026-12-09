"""Periodic graph algorithms (report section 6, write step 5), run by EventBridge Scheduler.

- pageRank.mutate on Person nodes over RELATION edges weighted by `weight`
  (= closeness on active edges, 0.001 on closed ones) -> Person.pagerank
- louvain.mutate on Contact nodes over CO_OCCUR + RELATION -> Contact.community
  (the Self node is excluded, otherwise every contact would join one
  community through the user)

Both run on the whole graph. Tenants and users never share edges, so the
results inside one user's subgraph are not influenced by other users.
"""

from __future__ import annotations

import time

from .clients import cypher, now_iso
from .graph import _scope
from .pipeline_write import recompute_closeness


def run_all(users: list[tuple[str, str]] | None = None) -> dict:
    t0 = time.time()
    out: dict = {"started_at": now_iso()}
    if users is None:
        users = [(r["tenant"], r["user"]) for r in cypher(
            "MATCH (s:Self) RETURN s.tenant AS tenant, s.user AS user")]
    out["closeness_users"] = 0
    for tenant, user in users:
        recompute_closeness(tenant, user)
        out["closeness_users"] += 1
    out["pagerank"] = cypher(
        "CALL neptune.algo.pageRank.mutate({writeProperty: 'pagerank', vertexLabels: ['Person'], "
        "edgeLabels: ['RELATION'], edgeWeightProperty: 'weight', edgeWeightType: 'double', "
        "numOfIterations: 20}) YIELD success RETURN success")
    out["louvain"] = cypher(
        "CALL neptune.algo.louvain.mutate({writeProperty: 'community', vertexLabels: ['Contact'], "
        "edgeLabels: ['CO_OCCUR', 'RELATION'], maxLevels: 3, maxIterations: 10}) "
        "YIELD success RETURN success")
    out["secs"] = round(time.time() - t0, 1)
    return out


def snapshot(tenant: str, user: str) -> list[dict]:
    return cypher(
        "MATCH (p:Contact) WHERE p.tenant = $tenant AND p.user = $user "
        "RETURN p.name AS name, p.closeness AS closeness, p.pagerank AS pagerank, "
        "p.community AS community ORDER BY p.closeness DESC", **_scope(tenant, user))
