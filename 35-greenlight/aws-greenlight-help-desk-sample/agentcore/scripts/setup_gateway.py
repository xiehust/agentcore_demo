#!/usr/bin/env python3
"""Step 3 — create the gateway and attach the Lambda tool target.

The target name becomes the tool prefix: tools surface over MCP as
`HelpDesk___<tool>`, and Cedar actions use that same prefixed name.
"""

import sys

import common


def ensure_gateway(control, role_arn):
    existing = common.find_gateway()
    if existing:
        common.step(
            f"gateway {common.GATEWAY_NAME} already exists ({existing['gatewayId']})"
        )
        return control.get_gateway(gatewayIdentifier=existing["gatewayId"])

    control.create_gateway(
        name=common.GATEWAY_NAME,
        roleArn=role_arn,
        protocolType="MCP",
        authorizerType=common.AUTHORIZER_TYPE,
        description="AWS Greenlight for Agents help desk sample: HelpDeskAgent gateway",
    )
    common.step(f"creating gateway {common.GATEWAY_NAME} ({common.AUTHORIZER_TYPE})")
    gateway_id = common.find_gateway()["gatewayId"]
    return common.wait_until(
        lambda: control.get_gateway(gatewayIdentifier=gateway_id),
        lambda result: result["status"] in ("READY", "FAILED"),
        label=f"gateway {common.GATEWAY_NAME}",
    )


def ensure_target(control, gateway_id, lambda_arn):
    """The tool target, created, or updated when `tool_schema.json` changed."""
    target = {
        "name": common.TARGET_NAME,
        "description": "HelpDeskAgent help desk tools (Lambda)",
        "targetConfiguration": {
            "mcp": {
                "lambda": {
                    "lambdaArn": lambda_arn,
                    "toolSchema": {"inlinePayload": common.tool_schema()},
                }
            }
        },
        "credentialProviderConfigurations": [
            {"credentialProviderType": "GATEWAY_IAM_ROLE"}
        ],
    }
    targets = common.gateway_targets(control, gateway_id)
    common.refuse_older_target(control, gateway_id, targets, lambda_arn)
    existing = next(
        (item for item in targets if item.get("name") == common.TARGET_NAME), None
    )
    if existing:
        target_id = existing["targetId"]
        current = control.get_gateway_target(
            gatewayIdentifier=gateway_id, targetId=target_id
        )
        tools = current["targetConfiguration"]["mcp"]["lambda"]["toolSchema"]
        if tools.get("inlinePayload") == common.tool_schema():
            common.step(f"target {common.TARGET_NAME} already exists ({target_id})")
            return target_id
        control.update_gateway_target(
            gatewayIdentifier=gateway_id, targetId=target_id, **target
        )
        common.step(f"updating target {common.TARGET_NAME}'s tools ({target_id})")
    else:
        target_id = control.create_gateway_target(
            gatewayIdentifier=gateway_id, **target
        )["targetId"]
        common.step(f"creating target {common.TARGET_NAME} ({target_id})")
    common.wait_until(
        lambda: control.get_gateway_target(
            gatewayIdentifier=gateway_id, targetId=target_id
        ),
        lambda result: result["status"] in ("READY", "FAILED"),
        label=f"target {common.TARGET_NAME}",
    )
    return target_id


def main():
    role_arn = common.need("gateway_role_arn")
    lambda_arn = common.need("lambda_arn")
    control = common.client("bedrock-agentcore-control")

    gateway = ensure_gateway(control, role_arn)
    if gateway["status"] == "FAILED":
        sys.exit(f"gateway failed: {gateway.get('statusReasons')}")

    gateway_id = gateway["gatewayId"]
    target_id = ensure_target(control, gateway_id, lambda_arn)

    common.save_state(
        gateway_id=gateway_id,
        gateway_arn=gateway["gatewayArn"],
        gateway_url=gateway["gatewayUrl"],
        target_id=target_id,
        target_name=common.TARGET_NAME,
    )
    print(f"\ngateway id : {gateway_id}\ngateway url: {gateway['gatewayUrl']}")
    print(
        "actions    : "
        + ", ".join(f"{common.TARGET_NAME}___{name}" for name in common.tool_names())
    )


if __name__ == "__main__":
    sys.exit(main())
