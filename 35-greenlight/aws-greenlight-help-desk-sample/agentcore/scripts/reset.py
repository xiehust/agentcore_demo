#!/usr/bin/env python3
"""Put the sample back to its starting state, to run it again.

Removes every policy on the sample's engine (including the ones AWS Greenlight
enforced), re-applies the two starting policies in ENFORCE, and starts the tools
Lambda on fresh data.

  python3 reset.py               # policies and data
  python3 reset.py --clear-logs  # also delete the gateway's application log streams,
                                 # so the next learning window sees only new traffic
"""

import argparse
import sys
import time

import common
from setup_policy_engine import apply_live_policies, attach, delete_all_policies


def restart_lambda():
    """A configuration change retires the warm containers holding the in-memory data."""
    awslambda = common.client("lambda")
    awslambda.update_function_configuration(
        FunctionName=common.LAMBDA_NAME,
        Environment={"Variables": {"DATA_VERSION": str(int(time.time()))}},
    )
    common.wait_until(
        lambda: awslambda.get_function(FunctionName=common.LAMBDA_NAME),
        lambda result: result["Configuration"].get("LastUpdateStatus") != "InProgress",
        label=f"{common.LAMBDA_NAME} to settle",
    )
    common.step(f"restarted {common.LAMBDA_NAME} on fresh data")


def clear_logs():
    logs = common.client("logs")
    log_group = common.need("application_log_group")
    paginator = logs.get_paginator("describe_log_streams")
    deleted = 0
    for page in paginator.paginate(logGroupName=log_group):
        for stream in page["logStreams"]:
            logs.delete_log_stream(
                logGroupName=log_group, logStreamName=stream["logStreamName"]
            )
            deleted += 1
    common.step(f"deleted {deleted} log streams from {log_group}")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--clear-logs",
        action="store_true",
        help="also delete the gateway's application log streams",
    )
    arguments = parser.parse_args()

    control = common.client("bedrock-agentcore-control")
    engine_id = common.need("policy_engine_id")
    gateway_id = common.need("gateway_id")
    # Before deleting anything: on a copy set up before the rename, the starting policies
    # would allow none of the gateway's tools.
    common.refuse_older_target(
        control,
        gateway_id,
        common.gateway_targets(control, gateway_id),
        common.need("lambda_arn"),
    )
    delete_all_policies(control, engine_id)
    attach(control, gateway_id, common.need("policy_engine_arn"))
    apply_live_policies(control, engine_id, common.need("gateway_arn"))
    restart_lambda()
    if arguments.clear_logs:
        clear_logs()
    print("\nReady: ENFORCE with the two starting policies, fresh data.")


if __name__ == "__main__":
    sys.exit(main())
