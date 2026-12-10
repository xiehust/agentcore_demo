"""Shared config, clients, and waiters for the help desk sample's gateway.

One AWS profile drives everything. Every setup step is idempotent: re-running
reuses an existing resource instead of failing.
"""

import json
import os
import re
import sys
import time

import boto3
from botocore.exceptions import ClientError

# The account the sample creates its gateway, Lambda, and engine in: always explicit.
PROFILE = os.environ.get("GREENLIGHT_DEMO_PROFILE")
if not PROFILE:
    sys.exit(
        "set GREENLIGHT_DEMO_PROFILE to the AWS profile the sample should use "
        "(the account to create the gateway and Lambda in)"
    )
DEFAULT_REGION = "us-east-1"

HERE = os.path.dirname(os.path.abspath(__file__))
DEMO = os.path.dirname(HERE)
# The tools, their schemas, and the tickets.
SHARED = os.path.join(DEMO, os.pardir, "shared")
sys.path.insert(0, SHARED)

# Resource names. The engine name must match [A-Za-z][A-Za-z0-9_]* and be <= 48 chars.
# GREENLIGHT_DEMO_PREFIX sets up a second, separate copy of the demo in the same account, with its
# own state file.
PREFIX = os.environ.get("GREENLIGHT_DEMO_PREFIX", "greenlightdemo")
# Lowercase ASCII, and short enough that every name built from it fits: AgentCore's 48 characters,
# and the CloudWatch Logs delivery destination (the prefix plus 46) within 60. Lowercase, since IAM
# role names ignore case: GREENLIGHTDEMO would collide with the default copy's roles.
if not re.fullmatch(r"[a-z][a-z0-9]{0,13}", PREFIX):
    sys.exit(
        "GREENLIGHT_DEMO_PREFIX must be lowercase ASCII letters and digits, starting with a letter, at most 14"
    )
LAMBDA_NAME = f"{PREFIX}-helpdesk-tools"
ROLE_NAME = f"{PREFIX}-helpdesk-gateway-role"
LAMBDA_ROLE_NAME = f"{PREFIX}-helpdesk-lambda-role"
GATEWAY_NAME = f"{PREFIX}-helpdesk-gateway"
TARGET_NAME = "HelpDesk"  # tools are exposed as HelpDesk___<tool>
ENGINE_NAME = f"{PREFIX}_HelpDeskEngine"
# Policy names are unique per account, so the starting policies carry the prefix.
LIVE_POLICY_PREFIX = f"{PREFIX}_helpdesk_"
LIVE_POLICIES = os.path.join(HERE, os.pardir, "policies")
# The recorded runs, one folder each. traffic/ is shared by every copy, so a prefixed copy's run
# names carry its prefix after the time: <time>Z<RUN_COPY>-<population>.
TRAFFIC_DIR = os.path.join(HERE, os.pardir, "traffic")
RUN_COPY = "" if PREFIX == "greenlightdemo" else f"-{PREFIX}"

# AWS_IAM (not NONE): NONE gateways have no per-caller session isolation, which
# makes temporal policy advisory only.
AUTHORIZER_TYPE = "AWS_IAM"
LAMBDA_SRC = os.path.join(SHARED, "lambda_src")
TOOL_SCHEMA = os.path.join(SHARED, "tool_schema.json")
STATE_FILE = os.path.join(
    HERE,
    os.pardir,
    "demo-state.json" if PREFIX == "greenlightdemo" else f"demo-state-{PREFIX}.json",
)


def _region():
    """The Region this copy lives in: the one setup saved, so every later command finds it.

    --region (GREENLIGHT_DEMO_REGION) picks it at the first setup. Afterwards it must agree with
    the saved one: a command run in another Region would find nothing and, in teardown, count
    every resource as already gone.
    """
    given = os.environ.get("GREENLIGHT_DEMO_REGION") or None
    try:
        with open(STATE_FILE) as handle:
            state = json.load(handle)
    except FileNotFoundError:
        state = {}
    except ValueError:
        # Not a fresh copy: defaulting to us-east-1 could find nothing, and teardown would count
        # every resource as already gone.
        sys.exit(
            f"{os.path.basename(STATE_FILE)} isn't valid JSON, so this copy's Region and resources"
            " can't be read from it: fix the file, or delete it if this copy was torn down"
        )
    if not isinstance(state, dict):
        sys.exit(
            f"{os.path.basename(STATE_FILE)} isn't a JSON object, so this copy's Region and"
            " resources can't be read from it: fix the file, or delete it if this copy was torn"
            " down"
        )
    saved = state.get("region")
    if given and saved and given != saved:
        sys.exit(
            f"this copy was set up in {saved}, not {given}: leave out --region "
            f"(and GREENLIGHT_DEMO_REGION), or pass --region {saved}"
        )
    if state and not saved and not given:
        # A copy set up before setup saved its Region: guessing us-east-1 could find nothing,
        # and teardown would count every resource as already gone.
        sys.exit(
            f"{os.path.basename(STATE_FILE)} has no Region (this copy was set up before setup saved"
            " one): pass --region with the Region it was set up in, us-east-1 if you chose none"
        )
    return given or saved or DEFAULT_REGION


REGION = _region()

_SESSION = None


def session():
    global _SESSION
    if _SESSION is None:
        _SESSION = boto3.Session(profile_name=PROFILE, region_name=REGION)
    return _SESSION


def client(service):
    return session().client(service, region_name=REGION)


def account_id():
    return client("sts").get_caller_identity()["Account"]


def load_state():
    try:
        with open(STATE_FILE) as handle:
            return json.load(handle)
    except FileNotFoundError:
        return {}


def save_state(**updates):
    """Merge updates into the state file so later steps can find earlier output.

    The Region goes in with the first save, so later commands run in the same one.
    """
    state = load_state()
    state.setdefault("region", REGION)
    state.update(updates)
    with open(STATE_FILE, "w") as handle:
        json.dump(state, handle, indent=2, sort_keys=True)
    return state


def need(key):
    value = load_state().get(key)
    if not value:
        sys.exit(
            f"missing {key} in {os.path.basename(STATE_FILE)} — run the earlier setup step first"
        )
    return value


def tool_schema():
    with open(TOOL_SCHEMA) as handle:
        return json.load(handle)


def tool_names():
    return [tool["name"] for tool in tool_schema()]


def step(message):
    print(f"==> {message}", flush=True)


def wait_until(describe, is_ready, *, label, attempts=40, delay=3):
    """Poll describe() until is_ready(result); fail loudly on timeout."""
    for _ in range(attempts):
        result = describe()
        if is_ready(result):
            return result
        time.sleep(delay)
    sys.exit(f"timed out waiting for {label} after {attempts * delay}s")


def find_gateway(name=GATEWAY_NAME):
    control = client("bedrock-agentcore-control")
    paginator = (
        control.get_paginator("list_gateways")
        if control.can_paginate("list_gateways")
        else None
    )
    items = []
    if paginator:
        for page in paginator.paginate():
            items.extend(page.get("items", []))
    else:
        items = control.list_gateways().get("items", [])
    for item in items:
        if item.get("name") == name:
            return item
    return None


def find_policy_engine(name=ENGINE_NAME):
    """Every page: an account with many engines lists them over several."""
    control = client("bedrock-agentcore-control")
    token = None
    while True:
        page = control.list_policy_engines(**({"nextToken": token} if token else {}))
        for item in page.get("policyEngines", []):
            if item.get("name") == name:
                return item
        token = page.get("nextToken")
        if not token:
            return None


def gateway_targets(control, gateway_id):
    """Every target on the gateway, page by page."""
    targets, token = [], None
    while True:
        page = control.list_gateway_targets(
            gatewayIdentifier=gateway_id, **({"nextToken": token} if token else {})
        )
        targets.extend(page.get("items", []))
        token = page.get("nextToken")
        if not token:
            return targets


def refuse_older_target(control, gateway_id, targets, lambda_arn):
    """Stop on a copy set up before the tools were renamed HelpDesk___<tool>. Its gateway serves
    the same Lambda under the older target name, so setup would add a second target beside it,
    and the starting policies, which name HelpDesk___<tool>, would allow none of its tools."""
    for item in targets:
        if item.get("name") == TARGET_NAME:
            continue
        configuration = control.get_gateway_target(
            gatewayIdentifier=gateway_id, targetId=item["targetId"]
        ).get("targetConfiguration", {})
        if (
            configuration.get("mcp", {}).get("lambda", {}).get("lambdaArn")
            == lambda_arn
        ):
            sys.exit(
                f"this copy was set up before its tools were renamed {TARGET_NAME}___<tool>, and "
                f"its gateway still serves them as {item.get('name')}___<tool>: run "
                "./demo.sh teardown, then ./demo.sh setup again"
            )


__all__ = [
    "AUTHORIZER_TYPE",
    "ENGINE_NAME",
    "GATEWAY_NAME",
    "LAMBDA_NAME",
    "LAMBDA_ROLE_NAME",
    "LAMBDA_SRC",
    "LIVE_POLICIES",
    "LIVE_POLICY_PREFIX",
    "PREFIX",
    "PROFILE",
    "RUN_COPY",
    "REGION",
    "ROLE_NAME",
    "TARGET_NAME",
    "TOOL_SCHEMA",
    "TRAFFIC_DIR",
    "ClientError",
    "account_id",
    "client",
    "find_gateway",
    "find_policy_engine",
    "gateway_targets",
    "load_state",
    "need",
    "refuse_older_target",
    "save_state",
    "session",
    "step",
    "tool_names",
    "tool_schema",
    "wait_until",
]
