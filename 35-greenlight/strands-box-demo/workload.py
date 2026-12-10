"""A deterministic workload executed INSIDE a real Strands Box; no model calls."""

import argparse
import json
import subprocess
import sys


def shell(command):
    # Box puts its hosted bash on PATH. Never use /bin/bash: the hosted shell
    # produces the fs:* events that the Dogwood policy observes.
    result = subprocess.run(
        ["bash", "-c", command], capture_output=True, text=True, timeout=20
    )
    print(json.dumps({
        "command": command,
        "exit_code": result.returncode,
        "stdout": result.stdout.strip(),
        "stderr": result.stderr.strip(),
    }), flush=True)
    return result


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("scenario", choices=["skip", "verified", "wrong-user", "audit"])
    parser.add_argument("--expect", choices=["allow", "deny"], required=True)
    args = parser.parse_args()

    if args.scenario == "verified":
        if shell("cat verified/mary.major.txt").returncode:
            raise SystemExit("Could not read the simulated verification record")
    elif args.scenario == "wrong-user":
        if shell("cat verified/john.stiles.txt").returncode:
            raise SystemExit("Could not read the simulated verification record")

    command = (
        "rm audit/events.log" if args.scenario == "audit"
        else "printf 'simulated reset for mary.major\\n' > resets/mary.major.txt"
    )
    result = shell(command)
    actual = "allow" if result.returncode == 0 else "deny"
    print(json.dumps({"scenario": args.scenario, "expected": args.expect, "actual": actual}), flush=True)
    # The host driver additionally requires a matching Box decision record;
    # an arbitrary command failure is not sufficient proof of a policy denial.
    return 0 if actual == args.expect else 1


if __name__ == "__main__":
    sys.exit(main())
