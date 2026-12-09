"""Read path (report section 6, read steps 1-5), runs inside the AgentCore Runtime.

1 understand  people + time in the question (fast model)
2 recall      vector (Neptune, Event/Episode/Person) + BM25 (OpenSearch), fused with RRF
3 expand      1 hop from the user to every contact, 2 hops from matched people
4 rerank      time validity at T, closeness, relevance, pagerank
5 assemble    person profiles from Valkey (cache-aside), answer with the main model
"""

from __future__ import annotations

import json
import logging
import time
from datetime import datetime

from . import graph, memory, ontology, search
from .clients import cache, cache_key, embed, llm_text, llm_tool, now_iso
from . import config

log = logging.getLogger("relmem")

UNDERSTAND_SCHEMA = {
    "type": "object",
    "properties": {
        "mentions": {"type": "array", "items": {"type": "string"},
                     "description": "问题里提到的人物称呼，原样输出；不含 我"},
        "as_of": {"type": "string", "description": "问题问的时间点 YYYY-MM-DD；问现在或未指明则为空字符串"},
        "intent": {"type": "string", "enum": ["relation", "timeline", "recommend", "multi_hop", "other"]},
        "search_query": {"type": "string", "description": "用于检索事件和事实的关键词"},
    },
    "required": ["mentions", "as_of", "intent", "search_query"],
}


# Neptune returns squared L2 distance on normalized Titan v2 vectors (0..4,
# cos = 1 - d/2). Measured on the demo data: the right person <= 1.04,
# unrelated people >= 1.25. shortcut: one fixed threshold, tune per embedding model.
PERSON_MATCH_MAX_DISTANCE = 1.1


def _date_or_today(s: str | None) -> str:
    s = (s or "").strip().strip('"')[:10]
    try:
        datetime.strptime(s, "%Y-%m-%d")
        return s
    except ValueError:
        return now_iso()[:10]


def _valid_at(r: dict, t: str) -> bool:
    return (r.get("valid_from") or "0000") <= t and (not r.get("valid_to") or r["valid_to"] > t)


def _profile(tenant: str, user: str, pid: str, stats: dict) -> dict | None:
    key = cache_key(tenant, user, "person", pid)
    try:
        hit = cache().get(key)
    except Exception as exc:  # cache is an optimisation; fall back to the graph
        log.warning("cache get failed: %s", exc)
        hit = None
    if hit:
        stats["hit"] += 1
        return json.loads(hit)
    stats["miss"] += 1
    prof = graph.person_profile(tenant, user, pid)
    if prof:
        try:
            cache().set(key, json.dumps(prof, ensure_ascii=False), ex=config.CACHE_TTL)
        except Exception as exc:
            log.warning("cache set failed: %s", exc)
    return prof


def answer(tenant: str, user: str, question: str) -> dict:
    t0 = time.time()
    timings: dict[str, float] = {}
    q = llm_tool(f"今天是 {now_iso()[:10]}。问题：{question}", "understand_question",
                 UNDERSTAND_SCHEMA, model=config.FAST_MODEL, max_tokens=500)
    as_of = _date_or_today(q.get("as_of"))
    timings["understand"] = round(time.time() - t0, 2)

    # 1b. resolve mentions: alias table first, then vector search on Person nodes
    matched: dict[str, str] = {}
    for m in q["mentions"]:
        ids = graph.persons_by_alias(tenant, user, m)
        if not ids:
            hits = graph.vector_topk(tenant, user, embed(m), ["Contact"], k=1)
            ids = [h["id"] for h in hits[:1] if h["score"] <= PERSON_MATCH_MAX_DISTANCE]
        for pid in ids:
            matched[pid] = m
    timings["resolve"] = round(time.time() - t0, 2)

    # 2. hybrid recall
    qtext = q["search_query"] or question
    vec = graph.vector_topk(tenant, user, embed(qtext), ["Event", "Episode"], k=8)
    bm = search.bm25(tenant, user, qtext, size=8, doc_types=["fact", "event", "episode"])
    rrf: dict[str, dict] = {}
    for rank, h in enumerate(vec):
        rrf.setdefault(h["id"], {"id": h["id"], "text": h.get("description") or h.get("content"),
                                 "when": h.get("occurred_at"), "score": 0.0, "via": []})
        rrf[h["id"]]["score"] += 1 / (60 + rank)
        rrf[h["id"]]["via"].append("vector")
    for rank, h in enumerate(bm):
        key = h["ref_id"]
        rrf.setdefault(key, {"id": key, "text": h["text"], "when": h.get("occurred_at") or h.get("valid_from"),
                             "score": 0.0, "via": [], "person_ids": h.get("person_ids", [])})
        rrf[key]["score"] += 1 / (60 + rank)
        rrf[key]["via"].append("bm25")
        rrf[key]["person_ids"] = h.get("person_ids", [])
    evidence = sorted(rrf.values(), key=lambda x: -x["score"])[:8]
    relevance: dict[str, float] = {}
    for e in evidence:
        for pid in e.get("person_ids", []):
            relevance[pid] = relevance.get(pid, 0.0) + e["score"]
    timings["recall"] = round(time.time() - t0, 2)

    # 3. graph expansion
    ego = graph.ego_network(tenant, user)
    hop2 = graph.two_hop(tenant, user, list(matched))
    timings["expand"] = round(time.time() - t0, 2)

    # 4. rerank people
    people: dict[str, dict] = {}
    for r in ego:
        p = people.setdefault(r["id"], {"id": r["id"], "name": r["name"], "closeness": r["closeness"] or 0.0,
                                        "pagerank": r["pagerank"] or 0.0, "community": r["community"],
                                        "valid_relations": [], "past_relations": []})
        bucket = "valid_relations" if _valid_at(r, as_of) else "past_relations"
        p[bucket].append({"type": r["type"], "zh": ontology.zh(r["type"]),
                          "valid_from": r["valid_from"], "valid_to": r["valid_to"]})
    max_rel = max(relevance.values(), default=1.0) or 1.0
    max_pr = max((p["pagerank"] for p in people.values()), default=1.0) or 1.0
    for p in people.values():
        rel = 1.0 if p["id"] in matched else relevance.get(p["id"], 0.0) / max_rel
        valid = bool(p["valid_relations"])
        negative = any(ontology.is_negative(r["type"]) for r in p["valid_relations"])
        p["score"] = round((0.35 * rel + 0.45 * p["closeness"] + 0.2 * p["pagerank"] / max_pr)
                           * (1.0 if valid else 0.3) * (0.2 if negative else 1.0), 4)
        p["matched"] = p["id"] in matched
    ranked = sorted(people.values(), key=lambda p: -p["score"])
    focus = [p["id"] for p in ranked if p["matched"]] + [p["id"] for p in ranked if not p["matched"]][:5]
    timings["rerank"] = round(time.time() - t0, 2)

    # 5. assemble context
    stats = {"hit": 0, "miss": 0}
    profiles = [x for x in (_profile(tenant, user, pid, stats) for pid in focus) if x]
    mem_hits = {}
    for pid in list(matched)[:2]:
        try:
            mem_hits[pid] = memory.retrieve_person(tenant, user, pid, question, top_k=3)
        except Exception as exc:
            mem_hits[pid] = [{"error": str(exc)[:200]}]
    context = {
        "today": now_iso()[:10], "as_of": as_of,
        "ranked_people": [{k: p[k] for k in ("name", "score", "closeness", "community",
                                              "valid_relations", "past_relations")} for p in ranked[:8]],
        "profiles": [{"name": x["name"], "aliases": x["aliases"],
                      "relations": [{"with": "我" if r["other_id"].startswith("self-") else r["other_name"],
                                     "type": ontology.zh(r["type"]), "from": r["valid_from"],
                                     "to": r["valid_to"], "fact": r["fact"]} for r in x["relations"]],
                      "recent_events": [f"{e['occurred_at']} {e['description']}" for e in x["events"][:5]]}
                     for x in profiles],
        "second_hop": hop2,
        "evidence": [{"text": e["text"], "when": e["when"], "via": e["via"]} for e in evidence],
        "agentcore_memory": {matched[k]: [h.get("text") for h in v] for k, v in mem_hits.items()},
    }
    system = ("你是用户的人际关系助理。只根据给出的记忆上下文回答，不要编造。"
              "回答关系问题时以 as_of 时间点有效的关系为准（valid_to 为空或晚于 as_of），并说明关系何时变化。"
              "推荐人选时按 ranked_people 的 score 排序考虑，排除前任、绝交等负面关系或已失效关系的人，并给出理由。"
              "上下文里没有的人物，直接说没有相关记忆。用中文简洁回答。")
    text = llm_text(f"问题：{question}\n\n记忆上下文：\n{json.dumps(context, ensure_ascii=False)}", system=system)
    timings["answer"] = round(time.time() - t0, 2)
    return {"answer": text, "understanding": q, "as_of": as_of,
            "matched": [{"person_id": k, "mention": v} for k, v in matched.items()],
            "ranked_people": [{k: p[k] for k in ("name", "score", "closeness", "pagerank", "community", "matched")}
                              | {"valid": [r["zh"] for r in p["valid_relations"]],
                                 "past": [r["zh"] for r in p["past_relations"]]} for p in ranked[:8]],
            "evidence": context["evidence"], "agentcore_memory": context["agentcore_memory"],
            "cache": stats, "timings": timings}
