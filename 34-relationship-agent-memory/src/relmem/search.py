"""OpenSearch Serverless full-text (BM25) index.

One index, one document per searchable thing:
  doc_type = person | fact | event | episode
Each document carries tenant, user and person_ids. Every query has a
mandatory `filter` on tenant + user, so BM25 ranking is computed inside the
caller's own documents (Graphiti's Neptune driver ranks across all tenants
and filters afterwards, see README).
"""

from __future__ import annotations

from . import config
from .clients import search

MAPPING = {
    "settings": {"analysis": {"analyzer": {"zh": {"type": "cjk"}}}},
    "mappings": {"properties": {
        "doc_type": {"type": "keyword"},
        "tenant": {"type": "keyword"},
        "user": {"type": "keyword"},
        "person_ids": {"type": "keyword"},
        "ref_id": {"type": "keyword"},
        "title": {"type": "text", "analyzer": "zh"},
        "text": {"type": "text", "analyzer": "zh"},
        "relation_type": {"type": "keyword"},
        "valid_from": {"type": "keyword"},
        "valid_to": {"type": "keyword"},
        "occurred_at": {"type": "keyword"},
    }},
}


def ensure_index() -> bool:
    os_ = search()
    if os_.indices.exists(index=config.AOSS_INDEX):
        return False
    os_.indices.create(index=config.AOSS_INDEX, body=MAPPING)
    return True


def doc_id(tenant: str, user: str, doc_type: str, ref_id: str) -> str:
    return f"{tenant}.{user}.{doc_type}.{ref_id}"


def upsert(tenant: str, user: str, doc_type: str, ref_id: str, title: str, text: str,
           person_ids: list[str], **extra) -> None:
    body = {"doc_type": doc_type, "tenant": tenant, "user": user, "ref_id": ref_id,
            "title": title, "text": text, "person_ids": person_ids, **extra}
    search().index(index=config.AOSS_INDEX, id=doc_id(tenant, user, doc_type, ref_id), body=body)


def bm25(tenant: str, user: str, query: str, size: int = 10, doc_types: list[str] | None = None) -> list[dict]:
    filters = [{"term": {"tenant": config.check_id("tenant", tenant)}},
               {"term": {"user": config.check_id("user", user)}}]
    if doc_types:
        filters.append({"terms": {"doc_type": doc_types}})
    body = {"size": size, "query": {"bool": {
        "filter": filters,
        "must": [{"multi_match": {"query": query, "fields": ["title^2", "text"]}}]}}}
    hits = search().search(index=config.AOSS_INDEX, body=body)["hits"]["hits"]
    return [{"id": h["_id"], "score": h["_score"], **h["_source"]} for h in hits]


def find_ids(tenant: str, user: str, person_id: str | None = None, size: int = 500) -> list[dict]:
    filters = [{"term": {"tenant": tenant}}, {"term": {"user": user}}]
    if person_id:
        filters.append({"term": {"person_ids": person_id}})
    body = {"size": size, "_source": ["doc_type", "ref_id", "person_ids"],
            "query": {"bool": {"filter": filters}}}
    hits = search().search(index=config.AOSS_INDEX, body=body)["hits"]["hits"]
    return [{"id": h["_id"], **h["_source"]} for h in hits]


def delete_ids(ids: list[str]) -> int:
    n = 0
    for i in ids:
        try:
            search().delete(index=config.AOSS_INDEX, id=i)
            n += 1
        except Exception as exc:  # already gone
            if "not_found" not in str(exc) and "404" not in str(exc):
                raise
    return n


def get(tenant: str, user: str, doc_type: str, ref_id: str) -> dict | None:
    try:
        return search().get(index=config.AOSS_INDEX, id=doc_id(tenant, user, doc_type, ref_id))["_source"]
    except Exception:
        return None
