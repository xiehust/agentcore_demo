#!/usr/bin/env python3
"""Step 4 — create the policy engine, attach it in ENFORCE, and apply the starting policies.

The sample starts where a team running HelpDeskAgent would be: an allowlist of the
nine tools and a forbid on privileged groups (policies/*.cedar), enforced.

UpdateGateway is a full replace — name, role, protocol, and authorizer must all
be passed again or they are dropped.
"""

import glob
import os
import sys
import time

import common
import setup_role

ATTACH_MODE = "ENFORCE"


def ensure_engine(control):
    existing = common.find_policy_engine()
    if existing:
        common.step(
            f"policy engine {common.ENGINE_NAME} already exists ({existing['policyEngineId']})"
        )
        return existing["policyEngineId"], existing["policyEngineArn"]

    created = control.create_policy_engine(
        name=common.ENGINE_NAME,
        description="AWS Greenlight for Agents help desk sample: HelpDeskAgent policy engine",
    )
    engine_id = created["policyEngineId"]
    common.step(f"creating policy engine {common.ENGINE_NAME} ({engine_id})")
    settled = common.wait_until(
        lambda: control.get_policy_engine(policyEngineId=engine_id),
        lambda result: result["status"] in ("ACTIVE", "CREATE_FAILED", "FAILED"),
        label=f"policy engine {common.ENGINE_NAME}",
    )
    if settled["status"] != "ACTIVE":
        sys.exit(f"policy engine failed: {settled.get('statusReasons')}")
    return engine_id, settled["policyEngineArn"]


def attach(control, gateway_id, engine_arn):
    gateway = control.get_gateway(gatewayIdentifier=gateway_id)
    current = gateway.get("policyEngineConfiguration") or {}
    if current.get("arn") == engine_arn and current.get("mode") == ATTACH_MODE:
        common.step(f"engine already attached in {ATTACH_MODE}")
        return

    control.update_gateway(
        gatewayIdentifier=gateway_id,
        name=gateway["name"],
        roleArn=gateway["roleArn"],
        protocolType=gateway["protocolType"],
        authorizerType=gateway["authorizerType"],
        policyEngineConfiguration={"arn": engine_arn, "mode": ATTACH_MODE},
    )
    common.step(f"attaching engine to gateway in {ATTACH_MODE}")
    common.wait_until(
        lambda: control.get_gateway(gatewayIdentifier=gateway_id),
        lambda result: result["status"] in ("READY", "FAILED"),
        label="gateway update",
    )


def list_policies(control, engine_id):
    policies, token = [], None
    while True:
        page = control.list_policies(
            policyEngineId=engine_id, **({"nextToken": token} if token else {})
        )
        policies += page["policies"]
        token = page.get("nextToken")
        if not token:
            return policies


def first_comment(statement):
    """The statement's leading `//` comment, which says what the policy requires."""
    first = statement.strip().splitlines()[0].strip()
    return first.removeprefix("//").strip() if first.startswith("//") else None


def apply_live_policies(control, engine_id, gateway_arn):
    """Create each policies/*.cedar that is not on the engine yet. Permits first:
    a forbid alone is flagged as overly restrictive."""
    existing = {policy["name"] for policy in list_policies(control, engine_id)}
    statements = {}
    for path in glob.glob(os.path.join(common.LIVE_POLICIES, "*.cedar")):
        with open(path) as handle:
            statements[path] = handle.read()
    for path in sorted(statements, key=lambda path: "\nforbid" in statements[path]):
        name = common.LIVE_POLICY_PREFIX + os.path.basename(path).removesuffix(".cedar")
        if name in existing:
            common.step(f"policy {name} already exists")
            continue
        statement = statements[path].replace("${GatewayArn}", gateway_arn)
        policy_id = control.create_policy(
            policyEngineId=engine_id,
            name=name,
            # The gateway's denial names only the policy, so the description is where a
            # caller reads what it requires: the statement's own first comment.
            description=first_comment(statement)
            or f"AWS Greenlight for Agents help desk sample: {name}",
            definition={"cedar": {"statement": statement}},
            validationMode="FAIL_ON_ANY_FINDINGS",
        )["policyId"]
        settled = common.wait_until(
            lambda policy_id=policy_id: control.get_policy(
                policyEngineId=engine_id, policyId=policy_id
            ),
            lambda result: result["status"] not in ("CREATING", "UPDATING"),
            label=f"policy {name}",
        )
        if settled["status"] != "ACTIVE":
            sys.exit(f"policy {name} failed: {settled.get('statusReasons')}")
        common.step(f"created policy {name}")


def delete_all_policies(control, engine_id):
    for policy in list_policies(control, engine_id):
        control.delete_policy(policyEngineId=engine_id, policyId=policy["policyId"])
        common.step(f"deleted policy {policy['name']}")
        time.sleep(0.3)
    common.wait_until(
        lambda: list_policies(control, engine_id),
        lambda policies: not policies,
        label="policy deletion",
    )


def main():
    gateway_id = common.need("gateway_id")
    gateway_arn = common.need("gateway_arn")
    control = common.client("bedrock-agentcore-control")

    engine_id, engine_arn = ensure_engine(control)
    # The gateway role's engine permissions, narrowed from the names step 1 gave to this
    # engine and gateway.
    setup_role.put_policy(
        common.ROLE_NAME,
        setup_role.POLICY_ENGINE_ACCESS,
        setup_role.policy_engine_statements(
            common.need("account_id"), engine_arn, gateway_arn
        ),
    )
    attach(control, gateway_id, engine_arn)
    apply_live_policies(control, engine_id, gateway_arn)

    common.save_state(
        policy_engine_id=engine_id,
        policy_engine_arn=engine_arn,
        policy_engine_mode=ATTACH_MODE,
    )
    print(f"\nengine: {engine_arn}\nmode  : {ATTACH_MODE}")


if __name__ == "__main__":
    sys.exit(main())
