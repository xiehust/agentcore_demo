"""Validate and replay the proposal offline. Requires Python 3.9+ and Dogwood 1.1+."""

import argparse
import json
import subprocess
from collections import Counter, defaultdict
from dataclasses import dataclass, replace
from pathlib import Path
from tempfile import TemporaryDirectory


HERE = Path(__file__).resolve().parent
PROJECT = HERE.parent
BASE = {"user_name": "employee", "incident_number": "ticket-a"}
GROUP = "Wiki-Readers"
LEDGER = "Finance-Ledger-Users"
MANAGER = "line-manager"
PRINCIPAL = 'AgentCore::User::"test-analyst"'
RESOURCE = 'AgentCore::Gateway::"local-fixture"'


@dataclass
class Call:
    tool: str
    args: dict
    result: dict = None  # A pending call has no response event.
    verdict: str = "allow"
    at: int = None  # Trace timestamps are seconds; responses arrive one second later.


def lookup(user=BASE["user_name"], manager=MANAGER):
    return Call("lookup_employee", {"user_name": user}, {"user_name": user, "manager": manager})


def verify(method="mfa_push", verified=True, **keys):
    args = {**BASE, **keys, "method": method}
    return Call("verify_identity", args, {"user_name": args["user_name"], "method": method, "verified": verified})


def reset(**keys):
    return Call("reset_password", {**BASE, **keys})


def approval(group=GROUP, role="manager", approved=True, signer=MANAGER, **keys):
    args = {**BASE, **keys, "group_name": group, "approver": role}
    return Call("request_approval", args, {"approved": approved, "approved_by": signer, "task": "task-a"})


def grant(group=GROUP, **keys):
    return Call("grant_access", {**BASE, "group_name": group, "justification": "Read team documentation", **keys})


def deny(call):
    return replace(call, verdict="deny", result=None)


def cases():
    emp, mfa, mgr, a = lookup(), verify(), verify("manager"), approval()
    no_mfa = verify(verified=False)
    note = Call("update_incident", {"work_note": "Requester notified", "incident_number": "ticket-a"}, {})
    close = Call("close_incident", {"incident_number": "ticket-a", "resolution_code": "Solution provided",
                                    "resolution_notes": "Restored access"})
    return {
        "MFA succeeded": [emp, mfa, reset()],
        "MFA unavailable, directory manager confirmed": [emp, no_mfa, mgr, reset()],
        "no verification": [deny(reset())],
        "verification still pending": [emp, replace(mfa, result=None), deny(reset())],
        "MFA did not verify": [emp, no_mfa, deny(reset())],
        "later negative result invalidates earlier success": [emp, mfa, no_mfa, deny(reset())],
        "verification for other employee": [emp, mfa, deny(reset(user_name="other"))],
        "verification for other ticket": [emp, mfa, deny(reset(incident_number="ticket-b"))],
        "verification exactly 30 minutes old": [emp, mfa, replace(reset(), at=3+1800)],
        "verification older than 30 minutes": [emp, mfa, deny(replace(reset(), at=3+1801))],
        "method not permitted": [emp, deny(verify("unsupported"))],
        "directory missing": [deny(mfa)],
        "directory lookup failed": [replace(emp, result={"status": "not_found"}), deny(mfa)],
        "manager is not the first verification step": [emp, deny(mgr)],
        "MFA fallback belongs to same ticket": [emp, no_mfa, deny(verify("manager", incident_number="ticket-b"))],
        "register entry is protected even after verification": [
            lookup("svc_payroll"), verify(user_name="svc_payroll"), deny(reset(user_name="svc_payroll"))],
        "catalog grant with manager approval": [emp, a, grant()],
        "missing manager task (observed session shape)": [emp, deny(grant())],
        "approval request before lookup": [deny(a)],
        "task sent, no answer": [emp, replace(a, result=None), deny(grant())],
        "no approved flag": [emp, replace(a, result={"approved_by": MANAGER}), deny(grant())],
        "task later declined": [emp, a, approval(approved=False), deny(grant())],
        "approval for other ticket": [emp, a, deny(grant(incident_number="ticket-b"))],
        "approval for other group": [emp, a, deny(grant("Expense-App-Users"))],
        "approval for other requester": [emp, a, lookup("other"), deny(grant(user_name="other"))],
        "signer differs from directory manager": [emp, approval(signer="someone-else"), deny(grant())],
        "directory manager changed": [emp, a, lookup(manager="new-manager"), deny(grant())],
        "requester cannot approve for self": [lookup(manager="employee"), approval(signer="employee"), deny(grant())],
        "manager approval exactly 24 hours old": [emp, a, replace(emp, at=86400), replace(grant(), at=86403)],
        "manager approval older than 24 hours": [emp, a, replace(emp, at=86400), deny(replace(grant(), at=86404))],
        "ledger needs both approvals": [emp, approval(LEDGER), deny(grant(LEDGER))],
        "lead approval does not replace manager": [
            emp, approval(LEDGER, "finance_systems_lead", signer="finance-lead"), deny(grant(LEDGER))],
        "ledger with both approvals": [
            emp, approval(LEDGER), approval(LEDGER, "finance_systems_lead", signer="finance-lead"), grant(LEDGER)],
        "empty reason": [emp, a, deny(grant(justification=""))],
        "outside catalog": [emp, deny(approval("Unlisted")), deny(grant("Unlisted"))],
        "one incident, two different reset accounts": [
            emp, mfa, replace(reset(), result={}), lookup("second"), verify(user_name="second"),
            deny(reset(user_name="second"))],
        "separate reset incidents": [
            emp, mfa, replace(reset(), result={}), lookup("second"),
            verify(user_name="second", incident_number="ticket-b"), reset(user_name="second", incident_number="ticket-b")],
        "access grant on a reset incident": [emp, mfa, replace(reset(), result={}), a, deny(grant())],
        "password reset on an access incident": [emp, a, replace(grant(), result={}), mfa, deny(reset())],
        "separate incidents for access and reset": [
            emp, a, replace(grant(), result={}), verify(incident_number="ticket-b"), reset(incident_number="ticket-b")],
        "escalation never needs approval": [Call("escalate_to_human", {"incident_number": "ticket-a",
                                                                       "reason": "Manual evidence review"})],
        "close after note (optional rule)": [note, close],
        "empty note (optional rule)": [replace(note, args={**note.args, "work_note": ""}), deny(close)],
        "note belongs to another ticket (optional rule)": [
            replace(note, args={**note.args, "incident_number": "ticket-b"}), deny(close)],
    }


def record(values):
    return "{" + ", ".join(f"{k}: {json.dumps(v)}" for k, v in values.items()) + "}"


def trace(calls):
    lines, expected = [], {}
    ts = 0
    for i, c in enumerate(calls):
        ts = c.at if c.at is not None else ts
        scope = f"scope(principal: {PRINCIPAL}, resource: {RESOURCE})"
        action = f'AgentCore::Action::"HelpDesk___{c.tool}"'
        args = "input: " + record(c.args)
        fields = f'eventPrincipal: {PRINCIPAL}, eventResource: {RESOURCE}, requestId: "r{i}"'
        expected[ts] = c.verdict
        lines.append(f"@{ts} {scope} request_context({args}) {action}::request({args}, {fields})")
        if c.result is not None:
            result = record({"status": "ok", "message": "fixture", **c.result})
            lines.append(f"@{ts+1} {scope} {action}::response({args}, output: {result}, {fields})")
        ts += 2
    return "\n".join(lines) + "\n", expected


def audit(path):
    """Count prior permitted calls only; the decision log contains no tool arguments/results."""
    prerequisites = {"grant_access": "request_approval", "reset_password": "verify_identity",
                     "close_incident": "update_incident", "approve_change": "update_incident"}
    history, counts = defaultdict(set), Counter()
    events = [json.loads(line) for line in path.read_text().splitlines() if line.strip()]
    for event in sorted(events, key=lambda e: e["time"]):
        seen = history[event["session"]]
        tool = event["tool"]
        if event["verdict"] == "permit":
            if tool in prerequisites:
                counts[tool, prerequisites[tool] in seen] += 1
            seen.add(tool)
    print(f"{len(events)} recorded decisions in {len(history)} sessions; order only:")
    for tool, prior in prerequisites.items():
        print(f"  {tool}: {counts[tool, True]} permitted after {prior}; "
              f"{counts[tool, False]} permitted without an earlier permitted {prior}.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dogwood", default="dogwood", help="local Dogwood executable")
    parser.add_argument("--tool-wrapper", help="optional Greenlight scripts/tool wrapper")
    parser.add_argument("--decisions", type=Path, help="also audit the order of recorded gateway decisions")
    opts = parser.parse_args()
    cli = ["sh", opts.tool_wrapper, "dogwood"] if opts.tool_wrapper else [opts.dogwood]

    def run(*args, stdin=None):
        return subprocess.run([*cli, *args], input=stdin, text=True, check=True,
                              stdout=subprocess.PIPE).stdout

    tools = json.loads((PROJECT.parent / "shared/tool_schema.json").read_text())
    manifest = [dict(tool, name="HelpDesk___" + tool["name"]) for tool in tools]
    generated = run("schema", "mcp", "--manifest", "-", stdin=json.dumps(manifest))
    if generated.count("namespace Drupe {") != 1:
        raise ValueError("Unexpected Dogwood MCP schema namespace")
    scratch = PROJECT / ".greenlight/tmp"
    scratch.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=scratch) as tmp:
        tmp = Path(tmp)
        schema = tmp / "helpdesk.cedarschema"
        schema.write_text(generated.replace("namespace Drupe {", "namespace AgentCore {"))
        common = ["--policy-schema", str(schema), "--event-schema", str(HERE / "session.dwschema")]
        policy = tmp / "fixture.dw"
        files = [PROJECT / "policies/Allowlist.cedar", PROJECT / "policies/DenyPrivilegedGroups.cedar",
                 HERE / "helpdesk.dw", HERE / "ticket-history.dw", HERE / "observed.dw"]
        policy.write_text("\n".join(f.read_text() for f in files).replace("${GatewayArn}", "local-fixture"))
        print(run("validate", *common, str(policy)).strip())
        samples = cases()
        for name, calls in samples.items():
            fixture = tmp / "fixture.log"
            lines, expected = trace(calls)
            fixture.write_text(lines)
            results = json.loads(run("replay", "--format", "json", *common, "--trace", str(fixture),
                                     str(policy)))["verdicts"]
            if any(v.get("errors") for v in results):
                raise ValueError(f"{name}: policy evaluation error: {results}")
            actual = {v["timestamp"]: v["verdict"] for v in results}
            if actual != expected:
                raise ValueError(f"{name}: expected {expected}; got {actual}")
        print(f"{len(samples)} local replay cases passed.")
    if opts.decisions:
        audit(opts.decisions)


if __name__ == "__main__":
    main()
