"""Settings read from environment variables (set by deploy_app.sh)."""

from __future__ import annotations

import os
import re

REGION = os.environ.get("AWS_REGION", "us-west-2")
GRAPH_ID = os.environ.get("GRAPH_ID", "")
AOSS_ENDPOINT = os.environ.get("AOSS_ENDPOINT", "")
AOSS_INDEX = os.environ.get("AOSS_INDEX", "relmem-docs")
CACHE_ENDPOINT = os.environ.get("CACHE_ENDPOINT", "")
CACHE_NAME = os.environ.get("CACHE_NAME", "")
CACHE_USER = os.environ.get("CACHE_USER", "")
CACHE_TTL = int(os.environ.get("CACHE_TTL", "600"))
MEMORY_ID = os.environ.get("MEMORY_ID", "")
QUEUE_URL = os.environ.get("QUEUE_URL", "")
DELETE_SM_ARN = os.environ.get("DELETE_SM_ARN", "")
AUDIT_TABLE = os.environ.get("AUDIT_TABLE", "")
LLM_MODEL = os.environ.get("LLM_MODEL", "us.anthropic.claude-sonnet-5-5")
FAST_MODEL = os.environ.get("FAST_MODEL", "us.anthropic.claude-haiku-5-5")
EMBED_MODEL = os.environ.get("EMBED_MODEL", "amazon.titan-embed-text-v2:0")
EMBED_DIM = 1024
# "Now" for validity checks and decay. Overridable so the demo is reproducible.
NOW_OVERRIDE = os.environ.get("RELMEM_NOW", "")

_ID = re.compile(r"^[a-z0-9][a-z0-9-]{0,62}$")


def check_id(kind: str, value: str) -> str:
    """Tenant / user / person ids go into namespaces, cache keys and actor ids:
    accept only a conservative charset so none of those can be spoofed or broken."""
    if not isinstance(value, str) or not _ID.match(value):
        raise ValueError(f"invalid {kind}: {value!r}")
    return value


def actor_id(tenant: str, user: str) -> str:
    return f"{check_id('tenant', tenant)}_{check_id('user', user)}"


def person_namespace(tenant: str, user: str, person_id: str | None = None) -> str:
    ns = f"/tenant/{check_id('tenant', tenant)}/actor/{check_id('user', user)}/"
    if person_id:
        ns += f"person/{check_id('person', person_id)}/"
    return ns


def self_id(tenant: str, user: str) -> str:
    return f"self-{check_id('tenant', tenant)}-{check_id('user', user)}"
