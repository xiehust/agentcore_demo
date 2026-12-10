#!/usr/bin/env python3
"""Run every setup step in order. Idempotent — safe to re-run after a failure.

python3 setup_all.py            # all steps
python3 setup_all.py --from 3   # resume at step 3
"""

import argparse
import importlib
import os
import sys

import common
import runbook_links

STEPS = [
    ("setup_role", "IAM roles"),
    ("setup_lambda", "help desk tools Lambda"),
    ("setup_gateway", "gateway + tool target"),
    ("setup_policy_engine", "policy engine + starting policies (ENFORCE)"),
    ("setup_logging", "application logs"),
]


def refuse_older_copy():
    """Stop on a copy set up before the tools were renamed HelpDesk___<tool>, before step 1
    changes its roles or its Lambda: teardown, then setup, is the way on from there."""
    gateway = common.find_gateway()
    if gateway:
        # Built as setup_role.py builds it, for a checkout with no state file yet.
        lambda_arn = common.load_state().get("lambda_arn") or (
            f"arn:aws:lambda:{common.REGION}:{common.account_id()}:function:{common.LAMBDA_NAME}"
        )
        control = common.client("bedrock-agentcore-control")
        targets = common.gateway_targets(control, gateway["gatewayId"])
        common.refuse_older_target(control, gateway["gatewayId"], targets, lambda_arn)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--from", dest="start", type=int, default=1, help="1-based step to resume at"
    )
    arguments = parser.parse_args()

    print(f"profile={common.PROFILE} region={common.REGION}\n")
    refuse_older_copy()
    runbook_links.link(os.path.join(common.DEMO, "runbooks"))
    print("runbooks linked into runbooks/")
    for number, (module_name, label) in enumerate(STEPS, start=1):
        if number < arguments.start:
            print(f"[{number}/{len(STEPS)}] skip {label}")
            continue
        print(f"\n[{number}/{len(STEPS)}] {label}")
        print("-" * 60)
        result = importlib.import_module(module_name).main()
        if result:
            return result

    print("\n" + "=" * 60)
    print(
        "Setup complete. Next: scripts/verify.py, then scripts/drive_traffic.py "
        "(./demo.sh setup runs both, with the sample's Python)"
    )
    state = common.load_state()
    for key in (
        "gateway_id",
        "gateway_url",
        "gateway_arn",
        "policy_engine_arn",
        "policy_engine_mode",
    ):
        print(f"  {key:20s} {state.get(key)}")


if __name__ == "__main__":
    sys.exit(main())
