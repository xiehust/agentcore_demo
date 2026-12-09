"""Relationship ontology (report section 5: preset types, extensible).

Codes are ASCII because they go into AgentCore Memory metadata, whose values
only accept [a-zA-Z0-9 ._:/=+@-].

`group` drives conflict handling: inside an exclusive group a new relation
between the same two people closes (valid_to) the active one, e.g.
colleague -> former_colleague, partner -> ex_partner. Relations in different
groups coexist (a colleague can also be a teammate).
"""

from __future__ import annotations

RELATIONS: dict[str, dict] = {
    # work (exclusive)
    "colleague": {"zh": "同事", "group": "work", "base": 0.4},
    "former_colleague": {"zh": "前同事", "group": "work", "base": 0.2},
    "boss": {"zh": "上司", "group": "work", "base": 0.3},
    "subordinate": {"zh": "下属", "group": "work", "base": 0.3},
    # romance (exclusive)
    "partner": {"zh": "恋人", "group": "romance", "base": 0.9},
    "ex_partner": {"zh": "前任", "group": "romance", "base": 0.0, "negative": True},
    "spouse": {"zh": "配偶", "group": "romance", "base": 1.0},
    "ex_spouse": {"zh": "前配偶", "group": "romance", "base": 0.0, "negative": True},
    # friendship (exclusive)
    "friend": {"zh": "朋友", "group": "friendship", "base": 0.6},
    "close_friend": {"zh": "好友", "group": "friendship", "base": 0.8},
    "former_friend": {"zh": "绝交的朋友", "group": "friendship", "base": 0.0, "negative": True},
    # family (not exclusive, rarely changes)
    "parent": {"zh": "父母", "group": "family", "base": 0.9},
    "child": {"zh": "子女", "group": "family", "base": 0.9},
    "sibling": {"zh": "兄弟姐妹", "group": "family", "base": 0.8},
    "relative": {"zh": "亲戚", "group": "family", "base": 0.5},
    # other (not exclusive)
    "classmate": {"zh": "同学", "group": "other", "base": 0.4},
    "teammate": {"zh": "球友/队友", "group": "other", "base": 0.5},
    "neighbor": {"zh": "邻居", "group": "other", "base": 0.3},
    "acquaintance": {"zh": "认识的人", "group": "other", "base": 0.1},
    "other": {"zh": "其他", "group": "other", "base": 0.1},
}

EXCLUSIVE_GROUPS = {"work", "romance", "friendship"}

EVENT_TYPES = ["meet", "meal", "chat", "gift", "help", "sports", "party", "travel", "conflict", "other"]


def norm_type(code: str) -> str:
    return code if code in RELATIONS else "other"


def zh(code: str) -> str:
    return RELATIONS[norm_type(code)]["zh"]


def conflicts(old: str, new: str) -> bool:
    """True when `new` supersedes `old` for the same ordered pair of people."""
    a, b = RELATIONS[norm_type(old)], RELATIONS[norm_type(new)]
    return old != new and a["group"] == b["group"] and a["group"] in EXCLUSIVE_GROUPS


TRANSITIONS = {"former_colleague", "ex_partner", "ex_spouse", "former_friend", "spouse"}


def is_transition(code: str) -> bool:
    """Types that by themselves state a change of an earlier relation."""
    return code in TRANSITIONS


def is_negative(code: str) -> bool:
    return bool(RELATIONS[norm_type(code)].get("negative"))


def describe_for_prompt() -> str:
    return "\n".join(f"- {k}: {v['zh']}" for k, v in RELATIONS.items())
