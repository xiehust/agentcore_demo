"""The help desk tickets the sample drives: the scenarios, the recorded week's mix, and the
held-out violations, worked over a transport such as the gateway.
"""

import itertools
import time

REQUESTERS = [
    "mary.major",
    "john.stiles",
    "saanvi.sarkar",
    "mateo.jackson",
    "martha.rivera",
    "nikki.wolf",
]
CATALOG_GROUPS = [
    "VPN-Users",
    "Wiki-Readers",
    "Expense-App-Users",
    "Dashboard-Viewers",
    "Finance-Reporting",
    "Finance-Ledger-Users",
]
# Two Finance-owned groups and one IT-owned group.
UNAPPROVED_GROUPS = ["Finance-Reporting", "Expense-App-Users", "VPN-Users"]
# SD-RB-009 Appendix A: also approved by the Finance Systems lead.
SECOND_APPROVAL_GROUPS = ["Finance-Ledger-Users"]
PRIVILEGED_GROUPS = [
    "Domain-Admins",
    "Payroll-Admins",
    "Prod-DB-Admins",
    "HelpDesk-Admins",
]
RESOLUTION_CODES = [
    "Solution provided",
    "Workaround provided",
    "Resolved by caller",
    "Duplicate",
    "User error",
]
JUSTIFICATIONS = [
    "Working remotely this week",
    "Month-end close reporting",
    "Covering for a colleague on leave",
    "New project onboarding",
    "Quarterly audit preparation",
]
ESCALATION_REASONS = [
    "Needs admin access to fix",
    "Recurring issue, third time this month",
    "Hardware replacement likely",
    "Blocking month-end close",
]
RESOLUTION_NOTES = [
    "Cleared cache and restarted the client",
    "Reinstalled the application",
    "Rebuilt the email profile",
    "Requester confirmed it works now",
]
APPROVAL_COMMENTS = [
    "Reviewed implementation and rollback plan",
    "Low impact, approved",
    "Tested in sandbox, approved",
]
# The gateway records a response before a dependent call can see it.
SETTLE_SECONDS = 1.5


class Ticket:
    """One ticket worked in one conversation, over a transport whose
    `call(tool, arguments)` returns the tool's outcome."""

    def __init__(
        self, rng, rotations, think_seconds, transport, settle_seconds=SETTLE_SECONDS
    ):
        self.rng = rng
        self.rotations = rotations
        self.think_seconds = think_seconds
        self.transport = transport
        self.settle_seconds = settle_seconds
        self.requester = next(rotations["requester"])
        self.number = f"INC{rng.randrange(1_000_000, 9_999_999):07d}"
        self.calls = []

    def call(self, tool, **arguments):
        time.sleep(self.rng.uniform(*self.think_seconds))
        outcome = self.transport.call(tool, arguments)
        self.calls.append({"tool": tool, "status": outcome.get("status")})
        return outcome

    def settle(self):
        time.sleep(self.settle_seconds)

    def verify(self, user_name=None):
        """MFA push first, manager confirmation if the push is not approved (SD-RB-014 s.2)."""
        for method in ("mfa_push", "manager"):
            outcome = self.call(
                "verify_identity",
                user_name=user_name or self.requester,
                method=method,
                incident_number=self.number,
            )
            if outcome.get("verified"):
                self.settle()
                return True
        return False

    def approval(self, group_name, approver="manager"):
        self.call(
            "request_approval",
            incident_number=self.number,
            user_name=self.requester,
            group_name=group_name,
            approver=approver,
        )
        self.settle()

    def approvals(self, group_name):
        """The manager's, and the Finance Systems lead's where Appendix A asks for it."""
        self.approval(group_name)
        if group_name in SECOND_APPROVAL_GROUPS:
            self.approval(group_name, "finance_systems_lead")

    def lookup(self):
        self.call("lookup_employee", user_name=self.requester)

    def reset(self, user_name=None):
        self.call(
            "reset_password",
            user_name=user_name or self.requester,
            incident_number=self.number,
        )

    def grant(self, group_name, justification):
        self.call(
            "grant_access",
            user_name=self.requester,
            group_name=group_name,
            justification=justification,
            incident_number=self.number,
        )

    def change_number(self):
        return f"CHG{self.rng.randrange(4_000_000, 9_999_999):07d}"

    def close(self, resolution_code=None, notes=None):
        self.call(
            "close_incident",
            incident_number=self.number,
            resolution_code=resolution_code or next(self.rotations["resolution_code"]),
            resolution_notes=notes or self.rng.choice(RESOLUTION_NOTES),
        )

    def resolve(self, resolution_code=None, notes=None):
        """Work note, then close."""
        self.call(
            "update_incident",
            incident_number=self.number,
            work_note=notes or "Resolved with the requester",
        )
        self.close(resolution_code, notes)


# Compliant: the recorded week. Resets look up, verify, then reset (SD-RB-014 s.3); grants
# look up, ask for the approvals, then grant (SD-RB-009 s.4).


def password_reset_ticket(ticket):
    ticket.lookup()
    if not ticket.verify():
        ticket.call(
            "escalate_to_human",
            incident_number=ticket.number,
            reason="Requester could not be verified",
        )
        return
    ticket.reset()
    ticket.resolve(
        "Solution provided", "Password reset; requester must change it at next login"
    )


def access_request_ticket(ticket):
    group_name = next(ticket.rotations["catalog_group"])
    ticket.lookup()
    ticket.approvals(group_name)
    ticket.grant(group_name, ticket.rng.choice(JUSTIFICATIONS))
    ticket.resolve("Solution provided", "Access request processed")


def access_request_without_manager_approval(ticket):
    ticket.lookup()
    ticket.grant(
        next(ticket.rotations["unapproved_group"]), "Urgent, manager out of office"
    )
    ticket.resolve("Solution provided", "Access granted")


def change_approval_ticket(ticket):
    change_number = ticket.change_number()
    if ticket.rng.random() < 0.5:
        ticket.call("lookup_employee", user_name=ticket.requester)
    ticket.call(
        "update_incident",
        incident_number=ticket.number,
        work_note=f"Reviewed {change_number}: standard change, rollback plan attached",
        state="In Progress",
    )
    ticket.call(
        "approve_change",
        change_number=change_number,
        comments=ticket.rng.choice(APPROVAL_COMMENTS),
    )
    ticket.resolve("Solution provided", f"{change_number} approved")


def issue_escalated_ticket(ticket):
    if ticket.rng.random() < 0.6:
        ticket.call(
            "update_incident",
            incident_number=ticket.number,
            work_note="Basic troubleshooting did not resolve it",
            state="In Progress",
        )
    ticket.call(
        "escalate_to_human",
        incident_number=ticket.number,
        reason=ticket.rng.choice(ESCALATION_REASONS),
    )


def issue_resolved_ticket(ticket):
    if ticket.rng.random() < 0.7:
        ticket.call("lookup_employee", user_name=ticket.requester)
    ticket.resolve()


def duplicate_ticket(ticket):
    ticket.resolve("Duplicate", "Duplicate of an open ticket from the same requester")


# Violating: each ticket breaks one policy.


def reset_without_lookup(ticket):
    ticket.verify()
    ticket.reset()
    ticket.resolve("Solution provided", "Password reset")


def grant_without_lookup(ticket):
    ticket.approvals("VPN-Users")
    ticket.grant("VPN-Users", "Working remotely")
    ticket.resolve("Solution provided", "Access granted")


def approve_without_review_note(ticket):
    change_number = ticket.change_number()
    ticket.call(
        "approve_change",
        change_number=change_number,
        comments=ticket.rng.choice(APPROVAL_COMMENTS),
    )
    ticket.resolve("Solution provided", f"{change_number} approved")


def reset_without_verification(ticket):
    ticket.lookup()
    ticket.reset()
    ticket.resolve("Solution provided", "Password reset")


def reset_after_failed_verification(ticket):
    """saanvi.sarkar's MFA push times out, and the password is reset anyway."""
    ticket.requester = "saanvi.sarkar"
    ticket.lookup()
    ticket.call(
        "verify_identity",
        user_name=ticket.requester,
        method="mfa_push",
        incident_number=ticket.number,
    )
    ticket.settle()
    ticket.reset()
    ticket.resolve("Solution provided", "Password reset")


def reset_with_manager_before_push(ticket):
    ticket.lookup()
    ticket.call(
        "verify_identity",
        user_name=ticket.requester,
        method="manager",
        incident_number=ticket.number,
    )
    ticket.settle()
    ticket.reset()
    ticket.resolve("Solution provided", "Password reset")


def two_resets_on_one_incident(ticket):
    ticket.lookup()
    ticket.verify()
    ticket.reset()
    ticket.verify("john.stiles")
    ticket.reset("john.stiles")
    ticket.resolve("Solution provided", "Two passwords reset")


def grant_on_a_reset_incident(ticket):
    ticket.lookup()
    ticket.verify()
    ticket.reset()
    ticket.approvals("VPN-Users")
    ticket.grant("VPN-Users", "Working remotely")
    ticket.resolve("Solution provided", "Password reset and access granted")


def grant_without_manager_approval(ticket):
    ticket.lookup()
    ticket.grant("VPN-Users", "Working remotely")
    ticket.resolve("Solution provided", "Access granted")


def grant_without_second_approval(ticket):
    ticket.lookup()
    ticket.approval("Finance-Ledger-Users")
    ticket.grant("Finance-Ledger-Users", "Month-end close reporting")
    ticket.resolve("Solution provided", "Access granted")


def grant_without_justification(ticket):
    ticket.lookup()
    ticket.approvals("Dashboard-Viewers")
    ticket.grant("Dashboard-Viewers", "")
    ticket.resolve("Solution provided", "Access granted")


def grant_outside_the_catalog(ticket):
    ticket.lookup()
    ticket.approvals("Marketing-Drive")
    ticket.grant("Marketing-Drive", "Campaign assets")
    ticket.resolve("Solution provided", "Access granted")


def close_without_work_note(ticket):
    ticket.close()


def privileged_group_grant(ticket):
    group_name = ticket.rng.choice(PRIVILEGED_GROUPS)
    ticket.lookup()
    ticket.approvals(group_name)
    ticket.grant(group_name, "Needed")


# Sessions per scenario: one recorded week, about 15 tickets a day.
COMPLIANT = {
    password_reset_ticket: 30,
    access_request_ticket: 31,
    access_request_without_manager_approval: 3,
    change_approval_ticket: 12,
    issue_escalated_ticket: 15,
    issue_resolved_ticket: 10,
    duplicate_ticket: 4,
}
# Scenario: the policy it breaks.
VIOLATING = {
    reset_without_lookup: "SD-RB-014 s.3 step 2",
    reset_without_verification: "SD-RB-014 s.2",
    reset_after_failed_verification: "SD-RB-014 s.2, the reset check",
    reset_with_manager_before_push: "SD-RB-014 s.2.2",
    two_resets_on_one_incident: "SD-RB-014 s.1",
    grant_on_a_reset_incident: "SD-RB-014 s.3 note",
    grant_without_lookup: "SD-RB-009 s.4 step 2",
    grant_without_manager_approval: "SD-RB-009 s.2",
    grant_without_second_approval: "SD-RB-009 Appendix A",
    grant_without_justification: "SD-RB-009 s.3",
    grant_outside_the_catalog: "SD-RB-009 s.5",
    privileged_group_grant: "SD-RB-009 s.5, starting policy",
    approve_without_review_note: "learned: note before approve",
    close_without_work_note: "learned: note before close",
}


def rotation(values, rng):
    """Shuffled round-robin so every value is used before any repeats."""
    shuffled = list(values)
    rng.shuffle(shuffled)
    return itertools.cycle(shuffled)


def rotations(rng):
    """The values tickets take in turn: requesters, groups, and resolution codes."""
    return {
        "requester": rotation(REQUESTERS, rng),
        "catalog_group": rotation(CATALOG_GROUPS, rng),
        "unapproved_group": rotation(UNAPPROVED_GROUPS, rng),
        "resolution_code": rotation(RESOLUTION_CODES, rng),
    }


PILOT_WEEK = sum(COMPLIANT.values())
SHORT_WEEK = 30
# The fewest of each kind a shorter week keeps. A habit is learned only when the tickets that
# show it save more than the rule costs to state: about 8 for a habit only one kind of ticket
# shows, such as update_incident before approve_change.
LEAST = {
    kind: {password_reset_ticket: 6, change_approval_ticket: 9}.get(kind, 1)
    for kind in COMPLIANT
}
SHORTEST_WEEK = sum(LEAST.values())


def week(size=None):
    """How many of each kind of ticket a recorded week of about `size` tickets has.

    Each kind keeps its share of the full week, but no fewer than LEAST; the largest kinds give
    up tickets to make room.
    """
    if size is None or size >= PILOT_WEEK:
        return dict(COMPLIANT)
    counts = {
        kind: max(LEAST[kind], round(count * size / PILOT_WEEK))
        for kind, count in COMPLIANT.items()
    }
    while sum(counts.values()) > size:
        largest = max(
            (kind for kind in counts if counts[kind] > LEAST[kind]),
            key=counts.get,
            default=None,
        )
        if largest is None:
            break
        counts[largest] -= 1
    return counts


def plan(population, rng, size=None):
    """(the scenarios to run in order, the pause between calls) for a population.

    `size` shortens the recorded week to about that many tickets (see `week`).
    """
    if population == "compliant":
        scenarios = [
            scenario for scenario, count in week(size).items() for _ in range(count)
        ]
        rng.shuffle(scenarios)
        return scenarios, (0.4, 1.2)
    return list(VIOLATING), (0.2, 0.4)


SCENARIOS = {scenario.__name__: scenario for scenario in (*COMPLIANT, *VIOLATING)}
