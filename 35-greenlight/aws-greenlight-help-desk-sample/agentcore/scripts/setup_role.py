#!/usr/bin/env python3
"""Step 1 — IAM roles for the sample: one for the Lambda, one for the Gateway.

The gateway role needs Policy permissions on top of lambda:InvokeFunction. The
console/CLI-created role omits them, and without them policies land in
CREATE_FAILED and temporal evaluation fails.
"""

import json
import sys
import time

import common


def _trust(service):
    return json.dumps(
        {
            "Version": "2012-10-17",
            "Statement": [
                {
                    "Effect": "Allow",
                    "Principal": {"Service": service},
                    "Action": "sts:AssumeRole",
                }
            ],
        }
    )


def ensure_role(name, trust_service, description):
    iam = common.client("iam")
    try:
        role = iam.create_role(
            RoleName=name,
            AssumeRolePolicyDocument=_trust(trust_service),
            Description=description,
        )["Role"]
        common.step(f"created role {name}")
    except common.ClientError as error:
        if error.response["Error"]["Code"] != "EntityAlreadyExists":
            raise
        role = iam.get_role(RoleName=name)["Role"]
        common.step(f"role {name} already exists")
    return role["Arn"]


# The gateway role's inline policy for its policy engine.
POLICY_ENGINE_ACCESS = "PolicyEngineAccess"
# The Lambda role's inline policy: writing the function's own logs, and nothing else.
LAMBDA_LOGS = "WriteOwnLogs"
# What earlier versions of the sample attached instead, which allows log writes anywhere.
BASIC_EXECUTION = "arn:aws:iam::aws:policy/service-role/AWSLambdaBasicExecutionRole"
# How long a new inline policy is given to take effect before the managed one it replaces goes:
# IAM changes take a few seconds to reach every Region.
IAM_SETTLE_SECONDS = 10


def lambda_log_statements(account):
    """AWSLambdaBasicExecutionRole's three log actions, on the function's own log group only."""
    log_group = f"arn:aws:logs:{common.REGION}:{account}:log-group:/aws/lambda/{common.LAMBDA_NAME}"
    return [
        {
            "Sid": "OwnLogGroup",
            "Effect": "Allow",
            "Action": "logs:CreateLogGroup",
            "Resource": f"{log_group}:*",
        },
        {
            "Sid": "OwnLogStreams",
            "Effect": "Allow",
            "Action": ["logs:CreateLogStream", "logs:PutLogEvents"],
            "Resource": f"{log_group}:log-stream:*",
        },
    ]


def policy_engine_statements(account, engine_arn, gateway_arn):
    """What the gateway needs to evaluate its engine's policies: AgentCore's documented
    permissions on that engine and gateway, and a workload access token in the account's
    directory."""
    return [
        {
            "Sid": "PolicyEngineConfiguration",
            "Effect": "Allow",
            "Action": "bedrock-agentcore:GetPolicyEngine",
            "Resource": engine_arn,
        },
        {
            "Sid": "PolicyEngineAuthorization",
            "Effect": "Allow",
            "Action": [
                "bedrock-agentcore:AuthorizeAction",
                "bedrock-agentcore:PartiallyAuthorizeActions",
            ],
            "Resource": [engine_arn, gateway_arn],
        },
        {
            "Sid": "WorkloadAccessToken",
            "Effect": "Allow",
            "Action": "bedrock-agentcore:GetWorkloadAccessToken",
            "Resource": [
                f"arn:aws:bedrock-agentcore:{common.REGION}:{account}:workload-identity-directory/default",
                f"arn:aws:bedrock-agentcore:{common.REGION}:{account}:workload-identity-directory/default/workload-identity/*",
            ],
        },
    ]


def put_policy(role_name, policy_name, statements):
    common.client("iam").put_role_policy(
        RoleName=role_name,
        PolicyName=policy_name,
        PolicyDocument=json.dumps({"Version": "2012-10-17", "Statement": statements}),
    )
    common.step(f"attached inline policy {policy_name} to {role_name}")


def main():
    account = common.account_id()
    lambda_arn = (
        f"arn:aws:lambda:{common.REGION}:{account}:function:{common.LAMBDA_NAME}"
    )

    lambda_role_arn = ensure_role(
        common.LAMBDA_ROLE_NAME,
        "lambda.amazonaws.com",
        "Execution role for the AWS Greenlight for Agents help desk sample's tools Lambda",
    )
    put_policy(common.LAMBDA_ROLE_NAME, LAMBDA_LOGS, lambda_log_statements(account))
    iam = common.client("iam")
    attached = iam.list_attached_role_policies(RoleName=common.LAMBDA_ROLE_NAME)
    if any(
        policy["PolicyArn"] == BASIC_EXECUTION
        for policy in attached["AttachedPolicies"]
    ):
        # A copy set up by an earlier version: its wider managed policy goes once the inline one
        # has taken effect, so the tools Lambda is never left unable to write its logs.
        time.sleep(IAM_SETTLE_SECONDS)
        try:
            iam.detach_role_policy(
                RoleName=common.LAMBDA_ROLE_NAME, PolicyArn=BASIC_EXECUTION
            )
            common.step(
                f"detached AWSLambdaBasicExecutionRole from {common.LAMBDA_ROLE_NAME}"
            )
        except common.ClientError as error:
            if error.response["Error"]["Code"] != "NoSuchEntity":
                raise

    gateway_role_arn = ensure_role(
        common.ROLE_NAME,
        "bedrock-agentcore.amazonaws.com",
        "Gateway role for the AWS Greenlight for Agents help desk sample's gateway",
    )
    put_policy(
        common.ROLE_NAME,
        "InvokeToolLambda",
        [
            {
                "Effect": "Allow",
                "Action": "lambda:InvokeFunction",
                "Resource": [lambda_arn, f"{lambda_arn}:*"],
            }
        ],
    )
    # Policy-engine permissions the auto-created role does not include. On a first setup the
    # engine and the gateway don't exist yet, so these name them by the IDs AgentCore gives them
    # (the name, a hyphen, a suffix), and setup_policy_engine.py narrows them to the two ARNs
    # once both exist. A rerun names the two ARNs the state file holds, so it never widens them.
    state = common.load_state()
    put_policy(
        common.ROLE_NAME,
        POLICY_ENGINE_ACCESS,
        policy_engine_statements(
            account,
            state.get("policy_engine_arn")
            or f"arn:aws:bedrock-agentcore:{common.REGION}:{account}:policy-engine/{common.ENGINE_NAME}-*",
            state.get("gateway_arn")
            or f"arn:aws:bedrock-agentcore:{common.REGION}:{account}:gateway/{common.GATEWAY_NAME}-*",
        ),
    )

    common.save_state(
        account_id=account,
        lambda_role_arn=lambda_role_arn,
        gateway_role_arn=gateway_role_arn,
    )
    print(f"\nlambda role : {lambda_role_arn}\ngateway role: {gateway_role_arn}")
    print("IAM propagation can take ~10s; the next step waits where needed.")


if __name__ == "__main__":
    sys.exit(main())
