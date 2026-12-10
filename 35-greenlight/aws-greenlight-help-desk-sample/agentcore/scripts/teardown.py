#!/usr/bin/env python3
"""Delete the sample's resources this directory created. Requires --confirm.

Only touches resources whose names carry the sample's prefix, and this copy's own runs in
traffic/, which go with the log groups they were recorded to. Deletes, in dependency
order: gateway target, gateway, its log deliveries, the engine's policies, policy
engine, Lambda, IAM roles, the gateway's CloudWatch dashboard, which AWS Greenlight puts
after each deploy, and last the Lambda's log group and then the gateway's.

Exits 1 when anything couldn't be deleted, listing it, so a rerun can finish the job:
the state file still names what's left. The log groups are kept then too, since they hold
the recorded week that a setup run before the rerun would keep, and the rerun deletes them.
"""

import argparse
import glob
import os
import shutil
import sys

import common
from setup_logging import LAMBDA_LOG_GROUP, LOG_GROUP
from setup_policy_engine import delete_all_policies

# What couldn't be deleted, with why: main exits 1 when it isn't empty.
FAILED = []


def _delete(label, action):
    try:
        action()
        common.step(f"deleted {label}")
    except common.ClientError as error:
        code = error.response["Error"]["Code"]
        if code in ("ResourceNotFoundException", "NoSuchEntity", "ResourceNotFound"):
            common.step(f"{label} already gone")
        else:
            print(f"    could not delete {label}: {code}")
            FAILED.append(f"{label}: {code}")


def all_deliveries(logs):
    """Every log delivery in the Region, page by page."""
    deliveries, token = [], None
    while True:
        page = logs.describe_deliveries(**({"nextToken": token} if token else {}))
        deliveries.extend(page.get("deliveries", []))
        token = page.get("nextToken")
        if not token:
            return deliveries


def delete_log_deliveries():
    """Delivery sources are bound to one gateway, so a new gateway needs new ones."""
    logs = common.client("logs")
    for delivery in all_deliveries(logs):
        if delivery["deliverySourceName"].startswith(f"{common.GATEWAY_NAME}-"):
            _delete(
                f"delivery {delivery['deliverySourceName']}",
                lambda delivery_id=delivery["id"]: logs.delete_delivery(id=delivery_id),
            )
    # Setup delivers only application logs. Copies set up by an earlier version of the sample also
    # delivered traces, so their sources and destinations go too.
    for log_type in ("application_logs", "traces"):
        source_name = f"{common.GATEWAY_NAME}-{log_type}-source"
        destination_name = f"{common.GATEWAY_NAME}-{log_type}-destination"
        _delete(
            f"delivery source {source_name}",
            lambda name=source_name: logs.delete_delivery_source(name=name),
        )
        _delete(
            f"delivery destination {destination_name}",
            lambda name=destination_name: logs.delete_delivery_destination(name=name),
        )


def dashboard_name(gateway_id):
    """The CloudWatch dashboard AWS Greenlight puts for a gateway after each deploy."""
    return f"PolicyBuilder-{gateway_id}"


def delete_dashboard(gateway_id):
    """The gateway's dashboard, when AWS Greenlight put one. A profile that may not delete
    dashboards is given the command to run instead, and the teardown still finishes."""
    name = dashboard_name(gateway_id)
    cloudwatch = common.client("cloudwatch")
    try:
        cloudwatch.delete_dashboards(DashboardNames=[name])
        common.step(f"deleted dashboard {name}")
    except common.ClientError as error:
        code = error.response["Error"]["Code"]
        if code in ("ResourceNotFound", "ResourceNotFoundException"):
            common.step(f"dashboard {name}: none to delete")
        elif code in ("AccessDenied", "AccessDeniedException"):
            print(
                f"    kept dashboard {name}: this profile can't delete it. Delete it with\n"
                f"    aws cloudwatch delete-dashboards --dashboard-names {name} "
                f"--region {common.REGION} --profile {common.PROFILE}"
            )
        else:
            print(f"    could not delete dashboard {name}: {code}")
            FAILED.append(f"dashboard {name}: {code}")


def own_runs():
    """This copy's recorded runs in traffic/, by drive_traffic.py's names for them."""
    return sorted(
        path
        for population in ("compliant", "violating", "compliant-incomplete")
        for path in glob.glob(
            os.path.join(
                glob.escape(common.TRAFFIC_DIR), f"*Z{common.RUN_COPY}-{population}"
            )
        )
    )


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--confirm",
        action="store_true",
        help="required — actually delete the sample's resources",
    )
    arguments = parser.parse_args()

    state = common.load_state()
    gateway_id = state.get("gateway_id")
    engine_id = state.get("policy_engine_id")

    targets = [
        "every gateway target" if gateway_id else None,
        f"gateway {common.GATEWAY_NAME}" if gateway_id else None,
        f"log deliveries {common.GATEWAY_NAME}-*",
        f"policy engine {common.ENGINE_NAME} and its policies" if engine_id else None,
        f"lambda {common.LAMBDA_NAME}",
        f"role {common.ROLE_NAME}",
        f"role {common.LAMBDA_ROLE_NAME}",
        f"log groups {LOG_GROUP} and {LAMBDA_LOG_GROUP}",
        f"this copy's {len(own_runs())} recorded runs in traffic/"
        if own_runs()
        else None,
        f"dashboard {dashboard_name(gateway_id)}, if AWS Greenlight put one"
        if gateway_id
        else None,
    ]
    print(f"profile={common.PROFILE} region={common.REGION}")
    print("would delete:")
    for item in filter(None, targets):
        print(f"  - {item}")

    if not arguments.confirm:
        print("\nNothing deleted. Re-run with --confirm to proceed.")
        return 0

    control = common.client("bedrock-agentcore-control")
    if gateway_id and common.find_gateway():
        # Every target on the gateway, not only the saved one: a copy set up before a rename
        # can hold an older target, and the gateway can't be deleted while one remains.
        failed_before = len(FAILED)
        for target_id in [
            item["targetId"] for item in common.gateway_targets(control, gateway_id)
        ]:
            _delete(
                f"gateway target {target_id}",
                lambda target_id=target_id: control.delete_gateway_target(
                    gatewayIdentifier=gateway_id, targetId=target_id
                ),
            )
        if len(FAILED) > failed_before:
            # A target that couldn't be deleted keeps the gateway: skip it, delete the rest,
            # and let the FAILED summary say to run teardown again.
            FAILED.append(
                f"gateway {common.GATEWAY_NAME}: a target couldn't be deleted"
            )
        else:
            # The gateway can't be deleted while a target is still deleting.
            common.wait_until(
                lambda: common.gateway_targets(control, gateway_id),
                lambda targets: not targets,
                label="gateway target deletion",
            )
            _delete(
                "gateway", lambda: control.delete_gateway(gatewayIdentifier=gateway_id)
            )
            common.wait_until(
                common.find_gateway,
                lambda gateway: gateway is None,
                label="gateway deletion",
            )
    delete_log_deliveries()
    if engine_id:
        _delete("policies", lambda: delete_all_policies(control, engine_id))
        _delete(
            "policy engine",
            lambda: control.delete_policy_engine(policyEngineId=engine_id),
        )

    _delete(
        f"lambda {common.LAMBDA_NAME}",
        lambda: common.client("lambda").delete_function(
            FunctionName=common.LAMBDA_NAME
        ),
    )

    iam = common.client("iam")
    for role_name, inline in [
        (common.ROLE_NAME, ["InvokeToolLambda", "PolicyEngineAccess"]),
        (common.LAMBDA_ROLE_NAME, ["WriteOwnLogs"]),
    ]:
        for policy_name in inline:
            _delete(
                f"{role_name}/{policy_name}",
                lambda r=role_name, p=policy_name: iam.delete_role_policy(
                    RoleName=r, PolicyName=p
                ),
            )
        if (
            role_name == common.LAMBDA_ROLE_NAME
        ):  # attached by earlier versions of the sample
            _delete(
                f"{role_name} managed policy",
                lambda role=role_name: iam.detach_role_policy(
                    RoleName=role,
                    PolicyArn="arn:aws:iam::aws:policy/service-role/AWSLambdaBasicExecutionRole",
                ),
            )
        _delete(f"role {role_name}", lambda r=role_name: iam.delete_role(RoleName=r))

    if gateway_id:
        delete_dashboard(gateway_id)

    # Last, so they're deleted only when nothing else is left, and the gateway's last of all: it
    # holds the recorded week, so a failure before it keeps the week, its runs and its logs.
    logs = common.client("logs")
    for log_group in (LAMBDA_LOG_GROUP, LOG_GROUP):
        if FAILED:
            # The recorded week is in them, and traffic/ stays until a teardown finishes, so
            # a setup run before the rerun keeps that week: they go with the rest.
            print(f"    kept log group {log_group} until the rest is deleted")
            FAILED.append(f"log group {log_group}: kept until the rest is deleted")
            continue
        _delete(
            f"log group {log_group}",
            lambda name=log_group: logs.delete_log_group(logGroupName=name),
        )
    # With the logs gone, a run kept in traffic/ would have setup keep a week that isn't there.
    if not FAILED:
        for run in own_runs():
            try:
                shutil.rmtree(run)
                common.step(f"deleted traffic/{os.path.basename(run)}")
            except OSError as error:
                print(f"    could not delete traffic/{os.path.basename(run)}: {error}")
                FAILED.append(f"traffic/{os.path.basename(run)}: {error}")

    if FAILED:
        print("\nNot everything was deleted:", file=sys.stderr)
        for item in FAILED:
            print(f"  - {item}", file=sys.stderr)
        print(
            f"{os.path.basename(common.STATE_FILE)} still names them: fix the cause and run "
            "teardown again.",
            file=sys.stderr,
        )
        return 1
    print(
        f"\nDone: everything setup created is deleted. {os.path.basename(common.STATE_FILE)} now "
        "names nothing that exists (./demo.sh teardown deletes it)."
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
