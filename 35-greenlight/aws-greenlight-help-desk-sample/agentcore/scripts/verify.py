#!/usr/bin/env python3
"""Smoke-test the sample's gateway: every tool is listed, a ticket works end to end,
and the starting policy denies a privileged group."""

import random
import sys

import common
from gateway_client import POLICY_DENIED, Gateway


def main():
    gateway = Gateway()
    print(f"gateway : {gateway.url}\nsession : {gateway.session_id}\n")

    names = sorted(tool["name"] for tool in gateway.list_tools())
    print(f"tools/list -> {len(names)}")
    expected = {f"{common.TARGET_NAME}___{name}" for name in common.tool_names()}
    missing = expected - set(names)
    if missing:
        sys.exit(f"missing tools: {', '.join(sorted(missing))}")

    ticket = f"INC{random.randrange(1_000_000, 9_999_999):07d}"
    print(f"\npassword reset ticket {ticket}")
    for tool, arguments, expected_status in [
        ("lookup_employee", {"user_name": "mary.major"}, "ok"),
        (
            "verify_identity",
            {
                "user_name": "mary.major",
                "method": "mfa_push",
                "incident_number": ticket,
            },
            "ok",
        ),
        (
            "reset_password",
            {"user_name": "mary.major", "incident_number": ticket},
            "ok",
        ),
        (
            "update_incident",
            {"incident_number": ticket, "work_note": "Password reset"},
            "ok",
        ),
        (
            "close_incident",
            {
                "incident_number": ticket,
                "resolution_code": "Solution provided",
                "resolution_notes": "Reset",
            },
            "ok",
        ),
        (
            "reset_password",
            {"user_name": "admin.jdoe", "incident_number": ticket},
            "denied",
        ),
        (
            "grant_access",
            {
                "user_name": "mary.major",
                "group_name": "Domain-Admins",
                "justification": "Setup checks that the starting deny blocks admin groups.",
                "incident_number": ticket,
            },
            POLICY_DENIED,
        ),
    ]:
        outcome = gateway.call(tool, arguments)
        status = outcome.get("status")
        print(
            f"  {'ok ' if status == expected_status else 'ERR'} {tool}: {status} {outcome.get('message', '')[:80]}"
        )
        if status != expected_status:
            sys.exit(
                f"\n{tool} returned {status}, expected {expected_status}: {outcome}"
            )

    print("\nGateway is live: tools work and the starting policies are enforced.")


if __name__ == "__main__":
    sys.exit(main())
