#!/usr/bin/env python3
"""Step 5 — send the gateway's application logs to CloudWatch Logs.

Gateways get no log destination by default, so this is the step most easily
missed. The application logs record each tool call the gateway ran, with its
policy decision: AWS Greenlight learns from them, and reads them again for what
a log-only policy would have denied.

Nothing here changes an account-wide setting. Traces (X-Ray, CloudWatch
Transaction Search) aren't turned on: AWS Greenlight doesn't read them.

Both log groups, the gateway's and the tools Lambda's, keep their logs for
RETENTION_DAYS, and teardown deletes them.
"""

import sys

import common

LOG_GROUP = (
    f"/aws/vendedlogs/bedrock-agentcore/gateway/APPLICATION_LOGS/{common.GATEWAY_NAME}"
)
# The tools Lambda's own log group, which Lambda would otherwise create with no retention.
LAMBDA_LOG_GROUP = f"/aws/lambda/{common.LAMBDA_NAME}"
RETENTION_DAYS = 30


def ensure_log_group(logs, name):
    """The log group, with RETENTION_DAYS; return its ARN for a delivery destination."""
    try:
        logs.create_log_group(logGroupName=name)
        common.step(f"created log group {name}")
    except common.ClientError as error:
        if error.response["Error"]["Code"] != "ResourceAlreadyExistsException":
            raise
        common.step(f"log group {name} already exists")
    logs.put_retention_policy(logGroupName=name, retentionInDays=RETENTION_DAYS)
    common.step(f"{name} keeps logs for {RETENTION_DAYS} days")
    return (
        f"arn:aws:logs:{common.REGION}:{common.need('account_id')}:log-group:{name}:*"
    )


def ensure_delivery(logs, log_type, destination_type, destination_arn, gateway_arn):
    """Wire one delivery source -> destination pair for the gateway."""
    source_name = f"{common.GATEWAY_NAME}-{log_type.lower()}-source"
    destination_name = f"{common.GATEWAY_NAME}-{log_type.lower()}-destination"

    logs.put_delivery_source(
        name=source_name, logType=log_type, resourceArn=gateway_arn
    )
    destination = logs.put_delivery_destination(
        name=destination_name,
        deliveryDestinationType=destination_type,
        deliveryDestinationConfiguration={"destinationResourceArn": destination_arn},
    )
    destination_arn = destination["deliveryDestination"]["arn"]
    try:
        logs.create_delivery(
            deliverySourceName=source_name,
            deliveryDestinationArn=destination_arn,
        )
        common.step(f"delivering {log_type} -> {destination_type}")
    except common.ClientError as error:
        if error.response["Error"]["Code"] != "ConflictException":
            raise
        common.step(f"{log_type} -> {destination_type} delivery already configured")


def main():
    gateway_arn = common.need("gateway_arn")
    logs = common.client("logs")

    log_group_arn = ensure_log_group(logs, LOG_GROUP)
    ensure_log_group(logs, LAMBDA_LOG_GROUP)
    ensure_delivery(logs, "APPLICATION_LOGS", "CWL", log_group_arn, gateway_arn)

    common.save_state(
        application_log_group=LOG_GROUP, lambda_log_group=LAMBDA_LOG_GROUP
    )
    print(f"\napplication logs: {LOG_GROUP}")
    print("Logs lag a minute or two behind the first calls.")


if __name__ == "__main__":
    sys.exit(main())
