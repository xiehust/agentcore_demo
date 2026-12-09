"""Write path, one function per Step Functions state (report section 6, write steps 2-5).

load -> extract -> resolve -> write_graph -> index
"""

from __future__ import annotations

import hashlib
import json
import logging
import math
import uuid
from datetime import datetime

from . import config, graph, memory, ontology, search
from .clients import cache, cache_key, embed, llm_tool, now_iso

log = logging.getLogger("relmem")

SELF = "我"


# ------------------------------------------------------------------ 1. load
def load(sqs_body: dict) -> dict:
    """Read the raw turn from AgentCore Memory (the SQS message only carries a pointer)."""
    tenant = config.check_id("tenant", sqs_body["tenant"])
    user = config.check_id("user", sqs_body["user"])
    text = memory.get_event_text(tenant, user, sqs_body["session_id"], sqs_body["event_id"])
    ep_id = "ep-" + hashlib.sha1(sqs_body["event_id"].encode()).hexdigest()[:16]
    done = graph.cypher("MATCH (e:Episode) WHERE id(e) = $id AND e.tenant = $tenant AND e.user = $user "
                        "AND e.processed_at IS NOT NULL RETURN e.id AS id", id=ep_id, tenant=tenant, user=user)
    if done:  # redelivered message: the episode was fully processed before
        return {"tenant": tenant, "user": user, "episode_id": ep_id, "already_processed": True}
    graph.ensure_self(tenant, user)
    graph.create_episode(tenant, user, {"id": ep_id, "session_id": sqs_body["session_id"],
                                        "event_id": sqs_body["event_id"], "content": text,
                                        "occurred_at": sqs_body["occurred_at"]})
    return {"tenant": tenant, "user": user, "session_id": sqs_body["session_id"],
            "event_id": sqs_body["event_id"], "episode_id": ep_id,
            "occurred_at": sqs_body["occurred_at"], "content": text}


# ------------------------------------------------------------------ 2. extract
EXTRACT_SCHEMA = {
    "type": "object",
    "properties": {
        "persons": {"type": "array", "items": {"type": "object", "properties": {
            "mention": {"type": "string", "description": "原文中的称呼，例如 小王、王磊、我妈"},
            "full_name": {"type": "string", "description": "原文给出的全名，没有就空字符串"},
            "aliases_in_text": {"type": "array", "items": {"type": "string"},
                                "description": "同一条消息里指同一人的其他称呼"},
            "description": {"type": "string", "description": "原文中关于此人的客观信息，一句话"},
        }, "required": ["mention", "full_name", "aliases_in_text", "description"]}},
        "relations": {"type": "array", "items": {"type": "object", "properties": {
            "source": {"type": "string", "description": "'我' 或 persons 里的 mention"},
            "target": {"type": "string", "description": "persons 里的 mention"},
            "type": {"type": "string", "enum": list(ontology.RELATIONS)},
            "valid_from": {"type": "string", "description": "关系开始成立的日期 YYYY-MM-DD"},
            "fact": {"type": "string", "description": "一句中文事实"},
            "is_change": {"type": "boolean", "description": "原文是否明确表达这段关系发生了变化（离职、分手、绝交、结婚等）"},
            "confidence": {"type": "number"},
            "sentiment": {"type": "number", "description": "-1 到 1"},
        }, "required": ["source", "target", "type", "valid_from", "fact", "is_change", "confidence", "sentiment"]}},
        "events": {"type": "array", "items": {"type": "object", "properties": {
            "type": {"type": "string", "enum": ontology.EVENT_TYPES},
            "description": {"type": "string"},
            "participants": {"type": "array", "items": {"type": "string"},
                             "description": "'我' 或 persons 里的 mention"},
            "occurred_at": {"type": "string", "description": "YYYY-MM-DD"},
            "sentiment": {"type": "number", "description": "-1 到 1"},
        }, "required": ["type", "description", "participants", "occurred_at", "sentiment"]}},
    },
    "required": ["persons", "relations", "events"],
}

EXTRACT_SYSTEM = """你从用户的一条消息里抽取人物、人物关系和互动事件，只抽取原文明确表达的内容。
规则：
1. 说话人是用户本人，用 "我" 表示；"我" 不放进 persons。
2. 涉及用户的关系一律 source="我"，target=对方，type 表示对方相对于用户的身份（对方是我的上司 → boss）。
3. 关系发生变化时（离职、分手、毕业），输出变化后的新关系（例如 former_colleague、ex_partner），valid_from 取变化发生的日期；不要再输出旧关系。
4. 相对时间（上个月、上周六、去年）按消息时间换算成 YYYY-MM-DD；无法确定日期时用消息日期。
5. 第三方之间的关系（例如 A 是 B 的老婆）也要输出，source/target 都用 mention。
6. 同一条消息里的不同称呼若明确指同一人（"王磊，就是小王"），只输出一个 person，其他称呼放 aliases_in_text。
7. 只输出原文明确陈述的关系（"是我同事""在一起三个月""分手了"）；仅凭一次互动（一起吃饭、陪我喝酒）不要输出关系，记成 events。
8. 代词（他、她、TA）不是称呼，不要放进 mention 或 aliases_in_text。"""


def extract(state: dict) -> dict:
    prompt = (f"消息时间：{state['occurred_at'][:10]}\n可选关系类型：\n{ontology.describe_for_prompt()}\n\n"
              f"消息：\n{state['content']}")
    out = llm_tool(prompt, "record_people", EXTRACT_SCHEMA, system=EXTRACT_SYSTEM)
    state["extraction"] = {k: out.get(k, []) for k in ("persons", "relations", "events")}
    state.setdefault("usage", []).append({"step": "extract", **out.get("_usage", {})})
    return state


# ------------------------------------------------------------------ 3. resolve
RESOLVE_SCHEMA = {
    "type": "object",
    "properties": {"merges": {"type": "array", "description": "候选人物之间被新消息证实是同一人的情况",
                              "items": {"type": "object", "properties": {
        "keep_id": {"type": "string"}, "drop_id": {"type": "string"},
        "confidence": {"type": "number"}, "reason": {"type": "string"}},
        "required": ["keep_id", "drop_id", "confidence", "reason"]}},
                   "decisions": {"type": "array", "items": {"type": "object", "properties": {
        "mention": {"type": "string"},
        "decision": {"type": "string", "enum": ["same", "new", "uncertain"]},
        "person_id": {"type": "string", "description": "same/uncertain 时填候选的 id，否则空字符串"},
        "confidence": {"type": "number"},
        "reason": {"type": "string"},
    }, "required": ["mention", "decision", "person_id", "confidence", "reason"]}}},
    "required": ["merges", "decisions"],
}

RESOLVE_SYSTEM = """你做实体解析：判断新消息里提到的人，是否是用户已经记录过的某个候选人物。
- 全名完全相同、且没有矛盾信息：same，confidence >= 0.85。
- 昵称（小X、老X）与候选同姓，上下文一致（同一公司/同一圈子/同一活动），且只有一个候选符合：same，confidence 0.7-0.85。
- 多个候选都可能符合同一个昵称：用消息里的细节（公司、年龄、正在做的事）区分；区分不了判 uncertain。
- 同名或同昵称但上下文矛盾（不同公司、不同年龄段、不同城市）：new。
- merges：如果新消息证实两个已有候选其实是同一个人（例如之前不确定的昵称人物 needs_confirmation=true，现在细节对上了另一个候选），
  输出 keep_id（信息更完整的那个）和 drop_id；没有就输出空数组。
confidence 为 0-1。只能从给出的候选 id 里选。"""


PRONOUNS = {SELF, "他", "她", "它", "TA", "ta", "他们", "她们", "你", "对方"}


def _names(p: dict) -> list[str]:
    names = [p["mention"], p.get("full_name") or "", *p.get("aliases_in_text", [])]
    return [n.strip() for n in dict.fromkeys(names) if n and n.strip() and n.strip() not in PRONOUNS]


def resolve(state: dict) -> dict:
    tenant, user = state["tenant"], state["user"]
    persons = state["extraction"]["persons"]
    candidates: dict[str, dict] = {}
    per_mention: dict[str, list[str]] = {}
    for p in persons:
        ids: list[str] = []
        for n in _names(p):
            ids += graph.persons_by_alias(tenant, user, n)
        vec_hits = graph.vector_topk(tenant, user, embed(f"{p['mention']} {p.get('full_name', '')}：{p['description']}"),
                                     ["Contact"], k=5)
        ids += [h["id"] for h in vec_hits if h["score"] <= 1.5]  # squared L2; looser than the read path
        ids = list(dict.fromkeys(ids))
        per_mention[p["mention"]] = ids
        for pid in ids:
            if pid not in candidates:
                prof = graph.person_profile(tenant, user, pid)
                if prof:
                    candidates[pid] = {
                        "id": pid, "name": prof["name"], "aliases": prof["aliases"],
                        "description": prof["description"],
                        "needs_confirmation": bool(prof.get("needs_confirmation")),
                        "relations_with_user": [f"{ontology.zh(r['type'])}({r['valid_from']}~{r['valid_to'] or '今'})"
                                                for r in prof["relations"] if r["other_id"].startswith("self-")],
                        "recent_events": [e["description"] for e in prof["events"][:3]],
                    }
    decisions: dict[str, dict] = {}
    to_judge = [p for p in persons if per_mention.get(p["mention"])]
    if to_judge:
        prompt = json.dumps({
            "message": state["content"], "message_time": state["occurred_at"][:10],
            "mentions": [{"mention": p["mention"], "full_name": p.get("full_name", ""),
                          "aliases_in_text": p.get("aliases_in_text", []), "description": p["description"],
                          "candidate_ids": per_mention[p["mention"]]} for p in to_judge],
            "candidates": [candidates[c] for c in candidates],
        }, ensure_ascii=False, indent=1)
        out = llm_tool(prompt, "resolve_entities", RESOLVE_SCHEMA, system=RESOLVE_SYSTEM)
        state.setdefault("usage", []).append({"step": "resolve", **out.get("_usage", {})})
        state["merges"] = [m for m in out.get("merges", [])
                           if m["keep_id"] in candidates and m["drop_id"] in candidates
                           and m["keep_id"] != m["drop_id"] and m["confidence"] >= 0.8]
        for d in out["decisions"]:
            if d.get("person_id") and d["person_id"] not in candidates:
                d = {**d, "decision": "new", "person_id": ""}  # model invented an id
            decisions[d["mention"]] = d
    resolution = []
    for p in persons:
        d = decisions.get(p["mention"], {"decision": "new", "person_id": "", "confidence": 1.0,
                                          "reason": "无候选"})
        if d["decision"] == "same" and d["confidence"] >= 0.7:
            resolution.append({"mention": p["mention"], "person_id": d["person_id"], "action": "merge",
                               "confidence": d["confidence"], "reason": d["reason"]})
        elif d["decision"] in ("same", "uncertain") and d.get("person_id"):
            resolution.append({"mention": p["mention"], "person_id": graph.new_person_id(),
                               "action": "new_needs_confirmation", "possibly_same": d["person_id"],
                               "confidence": d["confidence"], "reason": d["reason"]})
        else:
            resolution.append({"mention": p["mention"], "person_id": graph.new_person_id(), "action": "new",
                               "confidence": d.get("confidence", 1.0), "reason": d.get("reason", "")})
    state["resolution"] = resolution
    return state


# ------------------------------------------------------------------ 4. write graph
def _day(s: str, fallback: str) -> str:
    s = (s or "").strip()[:10]
    try:
        datetime.strptime(s, "%Y-%m-%d")
        return s
    except ValueError:
        return fallback[:10]


def write_graph(state: dict) -> dict:
    tenant, user, ep = state["tenant"], state["user"], state["episode_id"]
    self_id = graph.ensure_self(tenant, user)
    ex, res = state["extraction"], {r["mention"]: r for r in state["resolution"]}
    mention_to_id = {SELF: self_id}
    merged: dict[str, str] = {}
    state["merge_results"] = []
    for m in state.get("merges", []):
        keep, drop = merged.get(m["keep_id"], m["keep_id"]), merged.get(m["drop_id"], m["drop_id"])
        if keep == drop:
            continue
        state["merge_results"].append(graph.merge_persons(tenant, user, keep, drop, m["reason"], m["confidence"]))
        merged[drop] = keep
    for r in res.values():
        if r["person_id"] in merged:
            r["person_id"] = merged[r["person_id"]]
        if r.get("possibly_same") in merged:
            r["possibly_same"] = merged[r["possibly_same"]]
    log_rel: list[dict] = []
    for p in ex["persons"]:
        r = res[p["mention"]]
        pid = r["person_id"]
        names = _names(p)
        if r["action"] == "merge":
            prof = graph.person_profile(tenant, user, pid) or {}
            if not prof.get("description"):
                graph.update_person_description(tenant, user, pid, p["description"])
        else:
            canonical = (p.get("full_name") or p["mention"]).strip()
            graph.create_person(tenant, user, pid, canonical, p["description"],
                                needs_confirmation=r["action"] == "new_needs_confirmation")
            if r.get("possibly_same"):
                graph.mark_possibly_same(tenant, user, pid, r["possibly_same"], r["confidence"])
        for n in names:
            graph.add_alias(tenant, user, pid, n)
        graph.link_mention(tenant, user, ep, pid)
        for n in names:
            mention_to_id[n] = pid

    for rel in ex["relations"]:
        src, dst = mention_to_id.get(rel["source"]), mention_to_id.get(rel["target"])
        if not src or not dst or src == dst:
            continue
        rtype = ontology.norm_type(rel["type"])
        vf = _day(rel["valid_from"], state["occurred_at"])
        active = (graph.active_relations_between(tenant, user, src, dst)
                  + graph.active_relations_between(tenant, user, dst, src))
        same = [a for a in active if a["type"] == rtype]
        group = ontology.RELATIONS[rtype]["group"]
        same_group = [a for a in active if ontology.conflicts(a["type"], rtype)]
        if not same and same_group and not rel.get("is_change") and not ontology.is_transition(rtype):
            # e.g. "friend" said about a close_friend: not a change, keep the existing edge
            same = same_group
        if same:
            graph.corroborate_relation(tenant, user, same[0]["id"], ep)
            log_rel.append({"type": rtype, "action": "corroborated", "edge": same[0]["id"],
                            "existing_type": same[0]["type"], "group": group})
            continue
        rid = "r-" + uuid.uuid4().hex[:12]
        newer_conflicts = []
        for a in active:
            if not ontology.conflicts(a["type"], rtype):
                continue
            if a["valid_from"] <= vf:
                graph.close_relation(tenant, user, a["id"], vf, rid)
                log_rel.append({"type": a["type"], "action": "closed", "edge": a["id"],
                                "valid_to": vf, "superseded_by": rid})
            else:
                newer_conflicts.append(a)  # an older fact arrived late
        graph.create_relation(tenant, user, src, dst, {
            "id": rid, "type": rtype, "valid_from": vf, "episode_id": ep, "fact": rel["fact"],
            "confidence": rel.get("confidence", 0.8), "sentiment": rel.get("sentiment", 0.0)})
        if newer_conflicts:
            first = min(newer_conflicts, key=lambda a: a["valid_from"])
            graph.close_relation(tenant, user, rid, first["valid_from"], first["id"])
            log_rel.append({"type": rtype, "action": "created_closed_late_arrival", "edge": rid,
                            "valid_to": first["valid_from"]})
        else:
            log_rel.append({"type": rtype, "action": "created", "edge": rid, "valid_from": vf})

    affected = {pid for m, pid in mention_to_id.items() if pid != self_id}
    state["event_participants"] = {}
    for i, ev in enumerate(ex["events"]):
        parts = list(dict.fromkeys(mention_to_id[m] for m in ev["participants"] if m in mention_to_id))
        if not parts:
            continue
        state["event_participants"][str(i)] = [p for p in parts if p != self_id]
        graph.create_event(tenant, user, {
            "id": f"ev-{ep[3:]}-{i}", "episode_id": ep, "type": ev["type"], "description": ev["description"],
            "occurred_at": _day(ev["occurred_at"], state["occurred_at"]),
            "sentiment": ev.get("sentiment", 0.0)}, parts)
        affected.update(p for p in parts if p != self_id)
    state["graph_changes"] = log_rel
    state["affected"] = sorted(affected)
    return state


# ------------------------------------------------------------------ 5. index
def _days_between(a: str, b: str) -> float:
    return abs((datetime.fromisoformat(b[:10]) - datetime.fromisoformat(a[:10])).days)


def recompute_closeness(tenant: str, user: str) -> dict[str, float]:
    """Closeness is derived, never stored as input: relation base weight plus
    interaction events decayed with a 90-day half-life (report section 5)."""
    now = now_iso()
    ego = graph.ego_network(tenant, user)
    base: dict[str, float] = {}
    negative: set[str] = set()
    for r in ego:
        if r["valid_to"] is None:
            base[r["id"]] = max(base.get(r["id"], 0.0), ontology.RELATIONS[ontology.norm_type(r["type"])]["base"])
            if ontology.is_negative(r["type"]):
                negative.add(r["id"])
        else:
            base.setdefault(r["id"], 0.0)
    inter: dict[str, float] = {}
    for e in graph.events_of_self(tenant, user):
        w = (1.0 + float(e["sentiment"] or 0.0)) * 0.5 ** (_days_between(e["occurred_at"], now) / 90.0)
        inter[e["pid"]] = inter.get(e["pid"], 0.0) + w
    out = {}
    for pid in set(base) | set(inter):
        c = 0.4 * base.get(pid, 0.0) + 0.6 * (1 - math.exp(-inter.get(pid, 0.0) / 2.0))
        if pid in negative:
            c *= 0.2
        out[pid] = round(c, 4)
    graph.set_closeness(tenant, user, out)
    return out


def _rel_text(r: dict, person_name: str) -> str:
    other = "我" if r["other_id"].startswith("self-") else r["other_name"]
    span = f"{r['valid_from']} 起" + (f"至 {r['valid_to']}" if r["valid_to"] else "至今")
    direction = f"{person_name} 是 {other} 的{ontology.zh(r['type'])}" if not r["outgoing"] else \
        f"{other} 是 {person_name} 的{ontology.zh(r['type'])}"
    return f"（{span}）{direction}。{r['fact'] or ''}".strip()


def index_person(tenant: str, user: str, pid: str) -> dict:
    prof = graph.person_profile(tenant, user, pid)
    if not prof:
        return {"person_id": pid, "skipped": "gone"}
    current = [ontology.zh(r["type"]) for r in prof["relations"]
               if r["valid_to"] is None and r["other_id"].startswith("self-")]
    text = (f"{prof['name']}；别名：{'、'.join(prof['aliases'])}；与我的关系：{'、'.join(current) or '未知'}；"
            f"{prof['description'] or ''}")
    graph.upsert_vector(tenant, user, pid, embed(text))
    search.upsert(tenant, user, "person", pid, prof["name"], text, [pid])
    facts = []
    for r in prof["relations"]:
        t = _rel_text(r, prof["name"])
        search.upsert(tenant, user, "fact", r["id"], prof["name"], t,
                      [pid] + ([] if r["other_id"].startswith("self-") else [r["other_id"]]),
                      relation_type=r["type"], valid_from=r["valid_from"], valid_to=r["valid_to"] or "")
        facts.append({"text": t, "relation_type": r["type"], "kind": "relation",
                      "timestamp": (r["valid_from"] or now_iso()[:10]) + "T00:00:00Z"})
    for e in prof["events"]:
        facts.append({"text": f"（{e['occurred_at']}）{e['description']}", "relation_type": None,
                      "kind": "event", "timestamp": e["occurred_at"] + "T00:00:00Z"})
    mem = memory.replace_person_records(tenant, user, pid, facts)
    return {"person_id": pid, "name": prof["name"], "aliases": prof["aliases"], "memory": mem}


def index(state: dict) -> dict:
    tenant, user, ep = state["tenant"], state["user"], state["episode_id"]
    search.ensure_index()
    closeness = recompute_closeness(tenant, user)
    graph.upsert_vector(tenant, user, ep, embed(state["content"]))
    search.upsert(tenant, user, "episode", ep, state["occurred_at"][:10], state["content"],
                  state["affected"], occurred_at=state["occurred_at"][:10])
    for i, ev in enumerate(state["extraction"]["events"]):
        if str(i) not in state.get("event_participants", {}):
            continue  # no resolvable participant, no Event node was written
        vid = f"ev-{ep[3:]}-{i}"
        graph.upsert_vector(tenant, user, vid, embed(ev["description"]))
        search.upsert(tenant, user, "event", vid, ev["type"], ev["description"],
                      state["event_participants"][str(i)], occurred_at=ev["occurred_at"][:10])
    for mr in state.get("merge_results", []):
        drop = mr["dropped"]
        search.delete_ids([d["id"] for d in search.find_ids(tenant, user, person_id=drop)])
        recs = [r["memoryRecordId"] for r in memory.list_records(config.person_namespace(tenant, user, drop))]
        if recs:
            memory.delete_records(recs)
        cache().delete(cache_key(tenant, user, "person", drop))
        if mr["kept"] not in state["affected"]:
            state["affected"].append(mr["kept"])
    indexed = [index_person(tenant, user, pid) for pid in state["affected"]]
    keys = [cache_key(tenant, user, "person", pid) for pid in state["affected"]]
    keys.append(cache_key(tenant, user, "ego"))
    removed = cache().delete(*keys)
    state["index"] = {"persons": indexed, "cache_keys_invalidated": removed,
                      "closeness": {p: closeness.get(p) for p in state["affected"]}}
    graph.cypher("MATCH (e:Episode) WHERE id(e) = $id AND e.tenant = $tenant AND e.user = $user "
                 "SET e.processed_at = $now", id=ep, now=now_iso(), tenant=tenant, user=user)
    state.pop("content", None)  # keep execution history free of raw text
    return state
