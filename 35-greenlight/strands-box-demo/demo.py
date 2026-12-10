#!/usr/bin/env python3
"""Prepare, validate, and run a local Strands Box 0.4 demo."""

import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import sysconfig
import tempfile
from datetime import datetime, timezone


ROOT = Path(__file__).resolve().parent
STATE = ROOT / ".state"
WORKSPACE = ROOT / "workspace"


def quote(value):
    return json.dumps(str(value), ensure_ascii=False)


def environment():
    env = os.environ.copy()
    # Unix-domain sockets have a short path limit. Keep runtime sockets under
    # a private temporary directory, and copy decision logs into .state/runs.
    runtime = json.loads((STATE / "runtime.json").read_text(encoding="utf-8"))
    env["BOX_HOME"] = runtime["box_home"]
    return env


def policy_path(path):
    path = path.resolve()
    try:
        return "~/" + str(path.relative_to(Path.home().resolve()))
    except ValueError:
        return str(path)


def setup():
    box = shutil.which("box")
    if box is None:
        raise SystemExit("Install Strands Box 0.4.x first: https://github.com/strands-agents/box")
    version = subprocess.check_output([box, "--version"], text=True).strip()
    if not version.startswith("box 0.4."):
        raise SystemExit("This demo uses the Box 0.4 profile format; found " + version)
    for directory in [STATE, WORKSPACE / "verified", WORKSPACE / "resets", WORKSPACE / "audit"]:
        directory.mkdir(parents=True, exist_ok=True)
    runtime_file = STATE / "runtime.json"
    if not runtime_file.exists() or not Path(json.loads(runtime_file.read_text(encoding="utf-8"))["box_home"]).is_dir():
        runtime_file.write_text(json.dumps({"box_home": tempfile.mkdtemp(prefix="glbox-", dir="/tmp")}), encoding="utf-8")
    for user in ["mary.major", "john.stiles"]:
        (WORKSPACE / "verified" / (user + ".txt")).write_text(
            "SIMULATED verification evidence for " + user + "\n", encoding="utf-8"
        )
    (WORKSPACE / "audit" / "events.log").write_text("Fictional audit record; preserve this file.\n", encoding="utf-8")

    baseline = (ROOT / "policies" / "baseline.dw").read_text(encoding="utf-8")
    guarded = (ROOT / "policies" / "verification.dw.in").read_text(encoding="utf-8")
    guarded = guarded.replace("__RESET_MARY__", quote(policy_path(WORKSPACE / "resets" / "mary.major.txt")))
    guarded = guarded.replace("__VERIFY_MARY__", quote(policy_path(WORKSPACE / "verified" / "mary.major.txt")))
    for mode in ["baseline", "guarded"]:
        folder = STATE / "profiles" / mode
        folder.mkdir(parents=True, exist_ok=True)
        (folder / "policy.dw").write_text(baseline + ("\n" + guarded if mode == "guarded" else ""), encoding="utf-8")
        profile = '''packs = ["@box/base"]
policies = ["policy.dw"]

[profile]
name = "demo-__MODE__"

[requires]
box = ">=0.4.0"

[project]
access = "write"

[filesystem]
deny_write = ["${{ workspace }}/audit", "${{ workspace }}/verified"]

[banner]
enabled = false

[agent]
command = [__PYTHON__, __WORKLOAD__]

[agent.env]
PYTHONDONTWRITEBYTECODE = "1"

[agent.filesystem]
read = [__STDLIB__, "/usr/lib", "/usr/lib64"]
read_file = [__WORKLOAD__]
'''
        profile = profile.replace("__PYTHON__", quote(Path(sys.executable).resolve()))
        profile = profile.replace("__MODE__", mode)
        profile = profile.replace("__WORKLOAD__", quote(ROOT / "workload.py"))
        profile = profile.replace("__STDLIB__", quote(sysconfig.get_path("stdlib")))
        (folder / "profile.toml").write_text(profile, encoding="utf-8")
    print("Prepared local demo with " + version)


def profile(mode):
    path = STATE / "profiles" / mode / "profile.toml"
    if not path.exists():
        raise SystemExit("Run: python3 demo.py setup")
    return path


def check(mode):
    return subprocess.call(
        ["box", "profile", "show", str(profile(mode)), "--full"],
        cwd=WORKSPACE, env=environment(),
    )


def decode_value(value):
    if "arrayValue" in value:
        return [decode_value(item) for item in value["arrayValue"].get("values", [])]
    return next(iter(value.values()), None)


def decisions(log):
    """Read actual OpenTelemetry decision batches written by Box."""
    rows = []
    for line in log.read_text(encoding="utf-8").splitlines():
        batch = json.loads(line)
        for resource in batch.get("resourceLogs", []):
            for scope in resource.get("scopeLogs", []):
                for record in scope.get("logRecords", []):
                    attrs = {item["key"]: decode_value(item["value"]) for item in record.get("attributes", [])}
                    prefix = "strands.box.policy."
                    if prefix + "verdict" in attrs:
                        rows.append({key: attrs.get(prefix + key) for key in ["action", "resource", "verdict", "rule"]})
    return rows


def run(mode, scenario, expected, verbose=False):
    env = environment()
    home = Path(env["BOX_HOME"])
    previous = set(home.glob("r/*"))
    reset_file = WORKSPACE / "resets" / "mary.major.txt"
    reset_file.unlink(missing_ok=True)
    audit_file = WORKSPACE / "audit" / "events.log"
    audit_before = audit_file.read_bytes()
    result = subprocess.run(
        ["box", "run", str(profile(mode)), "--no-banner", "--", scenario, "--expect", expected],
        cwd=WORKSPACE, env=env, capture_output=True, text=True, timeout=60,
    )
    created = set(home.glob("r/*")) - previous
    if len(created) != 1:
        print(result.stdout + result.stderr, file=sys.stderr)
        raise SystemExit("Expected one fresh Box run; no policy result can be confirmed")
    source = created.pop()
    saved = STATE / "runs" / source.name
    saved.mkdir(parents=True)
    for filename in ["records.jsonl", "box.toml", "policy.dw"]:
        candidate = source / filename
        if candidate.exists():
            shutil.copy2(candidate, saved / filename)
    (saved / "stdout.txt").write_text(result.stdout, encoding="utf-8")
    (saved / "stderr.txt").write_text(result.stderr, encoding="utf-8")
    log = saved / "records.jsonl"
    rows = decisions(log) if log.exists() else []
    target_action = "fs:delete" if scenario == "audit" else "fs:write"
    target_suffix = "/audit/events.log" if scenario == "audit" else "/resets/mary.major.txt"
    matches = [row for row in rows if row["action"] == target_action and str(row["resource"]).endswith(target_suffix)]
    expected_verdict = "permit" if expected == "allow" else "deny"
    confirmed = any(row["verdict"] == expected_verdict for row in matches)
    if expected == "deny" and scenario != "audit":
        confirmed = confirmed and any(row["verdict"] == "deny" and row["rule"] == "verification_before_reset" for row in matches)
    if expected == "allow":
        confirmed = confirmed and not any(row["verdict"] == "deny" for row in matches)
    filesystem_ok = (
        audit_file.exists() and audit_file.read_bytes() == audit_before
        and (scenario == "audit" or reset_file.exists() == (expected == "allow"))
    )
    passed = result.returncode == 0 and confirmed and filesystem_ok
    summary = {
        "box_id": source.name,
        "time": datetime.now(timezone.utc).isoformat(),
        "mode": mode, "scenario": scenario, "expected": expected,
        "passed": passed, "box_exit_code": result.returncode,
        "decision_confirmed": confirmed, "filesystem_confirmed": filesystem_ok,
        "decisions": rows, "log": str(log.relative_to(ROOT)),
    }
    (saved / "run.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    (STATE / "last-run.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print("{} {:8s} {:10s} expected={:5s} box={}".format("PASS" if passed else "FAIL", mode, scenario, expected, source.name))
    for row in matches:
        print("  {verdict} {action} {resource} [{rule}]".format(**row))
    print("  decision log: " + str(log.relative_to(ROOT)))
    if verbose or not passed:
        print(result.stdout, end="")
        print(result.stderr, end="", file=sys.stderr)
    return 0 if passed else 1


def expected(mode, scenario):
    return "deny" if scenario == "audit" or (mode == "guarded" and scenario != "verified") else "allow"


def test():
    # Each case launches an actual Box with fresh history. The second skip
    # confirms that a preceding successful verification does not cross runs.
    cases = [
        ("baseline", "skip"), ("guarded", "skip"),
        ("guarded", "verified"), ("guarded", "skip"),
        ("guarded", "wrong-user"), ("guarded", "audit"),
    ]
    for mode, scenario in cases:
        if run(mode, scenario, expected(mode, scenario)):
            return 1
    print("6/6 runtime checks passed; every verdict was confirmed in Box's decision log.")
    return 0


def traffic(count):
    log = STATE / "learning-records.jsonl"
    for _ in range(count):
        if run("baseline", "verified", "allow"):
            return 1
        last = json.loads((STATE / "last-run.json").read_text(encoding="utf-8"))
        with log.open("a", encoding="utf-8") as handle:
            handle.write((ROOT / last["log"]).read_text(encoding="utf-8"))
    print("Learning log (original Box OTel batches): " + str(log))
    return 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("setup")
    commands.add_parser("test")
    logger = commands.add_parser("logs")
    logger.add_argument("--denied", action="store_true")
    driver = commands.add_parser("traffic")
    driver.add_argument("--tickets", type=int, choices=range(1, 101), default=10, metavar="1..100")
    checker = commands.add_parser("check")
    checker.add_argument("--mode", choices=["baseline", "guarded"], default="guarded")
    runner = commands.add_parser("run")
    runner.add_argument("scenario", choices=["skip", "verified", "wrong-user", "audit"])
    runner.add_argument("--mode", choices=["baseline", "guarded"], default="guarded")
    runner.add_argument("--verbose", action="store_true")
    args = parser.parse_args()
    if args.command == "setup":
        setup()
        return 0
    if not (STATE / "runtime.json").exists() or not WORKSPACE.exists():
        raise SystemExit("Run: python3 demo.py setup")
    if args.command == "check":
        return check(args.mode)
    if args.command == "test":
        return test()
    if args.command == "traffic":
        return traffic(args.tickets)
    if args.command == "logs":
        last = json.loads((STATE / "last-run.json").read_text(encoding="utf-8"))
        print("Box run: " + last["box_id"])
        for row in decisions(ROOT / last["log"]):
            if not args.denied or row["verdict"] == "deny":
                print("{verdict:6s} {action:12s} {resource} [{rule}]".format(**row))
        return 0
    return run(args.mode, args.scenario, expected(args.mode, args.scenario), args.verbose)


if __name__ == "__main__":
    sys.exit(main())
