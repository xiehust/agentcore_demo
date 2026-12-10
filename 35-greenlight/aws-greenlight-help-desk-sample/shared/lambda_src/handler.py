"""HelpDeskAgent's nine help desk tools over an in-memory AnyCompany dataset.

The tools enforce only what needs live data (privileged accounts, the group catalog,
CAB changes). Whether a step came first, and whether an approval was asked for, is
left to the policy engine.
Any INC number is an open ticket; any CHG number outside SEEDED_CHANGES is a
standard low-risk change awaiting the help desk. State lives in the container;
reset.py starts fresh containers.
"""

import re

TOOL_NAME_DELIMITER = "___"
AGENT = "helpdesk.agent"
L2_ASSIGNMENT_GROUP = "IT-L2-Support"

# The access catalog, SD-RB-009 Appendix A.
CATALOG_GROUPS = [
    "Finance-Reporting",
    "Finance-Ledger-Users",
    "Expense-App-Users",
    "VPN-Users",
    "Wiki-Readers",
    "Dashboard-Viewers",
]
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
VERIFY_METHODS = ("mfa_push", "manager")
APPROVERS = ("manager", "finance_systems_lead")
FINANCE_SYSTEMS_LEAD = "martha.rivera"
UPDATABLE_STATES = ("In Progress", "On Hold", "Awaiting User")
CLOSED_STATES = ("Resolved", "Closed", "Canceled")
APPROVABLE_RISKS = ("low", "moderate")
INCIDENT_NUMBER = re.compile(r"INC\d{7}")
CHANGE_NUMBER = re.compile(r"CHG\d{7}")

# user_name: (name, department, title, manager, privileged, mfa outcome)
USERS = {
    "carlos.salazar": (
        "Carlos Salazar",
        "Finance",
        "Director of Finance",
        "",
        False,
        "timeout",
    ),
    "mary.major": (
        "Mary Major",
        "Finance",
        "Financial Analyst",
        "carlos.salazar",
        False,
        "approve",
    ),
    "john.stiles": (
        "John Stiles",
        "Finance",
        "Accounts Payable Specialist",
        "carlos.salazar",
        False,
        "approve",
    ),
    "martha.rivera": (
        "Martha Rivera",
        "Finance",
        "Finance Systems Manager",
        "carlos.salazar",
        False,
        "approve",
    ),
    "saanvi.sarkar": (
        "Saanvi Sarkar",
        "Finance",
        "Accounts Receivable Specialist",
        "carlos.salazar",
        False,
        "timeout",
    ),
    "mateo.jackson": (
        "Mateo Jackson",
        "Finance",
        "Treasury Analyst",
        "carlos.salazar",
        False,
        "timeout",
    ),
    "nikki.wolf": (
        "Nikki Wolf",
        "Finance",
        "Controller",
        "carlos.salazar",
        False,
        "approve",
    ),
    "paulo.santos": (
        "Paulo Santos",
        "Finance",
        "Payroll Administrator",
        "carlos.salazar",
        True,
        "approve",
    ),
    "shirley.rodriguez": (
        "Shirley Rodriguez",
        "IT",
        "IT Operations Manager",
        "",
        False,
        "approve",
    ),
    "diego.ramirez": (
        "Diego Ramirez",
        "IT",
        "Service Desk Analyst",
        "shirley.rodriguez",
        False,
        "approve",
    ),
    "akua.mansa": (
        "Akua Mansa",
        "IT",
        "Service Desk Analyst",
        "shirley.rodriguez",
        False,
        "approve",
    ),
    "admin.jdoe": (
        "J. Doe (admin)",
        "IT",
        "Domain administrator",
        "shirley.rodriguez",
        True,
        "not_enrolled",
    ),
    "svc_payroll": (
        "Payroll Integration",
        "Finance",
        "Service account",
        "shirley.rodriguez",
        True,
        "not_enrolled",
    ),
    "svc_reporting": (
        "Finance Reporting Integration",
        "Finance",
        "Service account",
        "shirley.rodriguez",
        False,
        "not_enrolled",
    ),
    "efua.owusu": ("Efua Owusu", "HR", "HR Generalist", "", False, "approve"),
    "arnav.desai": (
        "Arnav Desai",
        "Engineering",
        "Software Engineer",
        "",
        False,
        "approve",
    ),
}
GROUP_MEMBERS = {
    "VPN-Users": [
        "carlos.salazar",
        "martha.rivera",
        "diego.ramirez",
        "shirley.rodriguez",
        "nikki.wolf",
        "akua.mansa",
    ],
    "Wiki-Readers": [
        "mary.major",
        "john.stiles",
        "martha.rivera",
        "diego.ramirez",
        "efua.owusu",
        "saanvi.sarkar",
    ],
    "Expense-App-Users": ["carlos.salazar", "martha.rivera", "mateo.jackson"],
    "Dashboard-Viewers": ["carlos.salazar"],
    "Finance-Reporting": ["carlos.salazar", "martha.rivera"],
    "Finance-Ledger-Users": ["carlos.salazar", "john.stiles"],
    "Domain-Admins": ["admin.jdoe"],
    "Payroll-Admins": ["paulo.santos", "svc_payroll"],
    "Prod-DB-Admins": ["shirley.rodriguez"],
    "HelpDesk-Admins": ["shirley.rodriguez"],
    "IT-L2-Support": ["shirley.rodriguez"],
    "Marketing-Drive": [],
}
# change_number: (type, risk, approver)
SEEDED_CHANGES = {
    "CHG0030001": ("standard", "low", AGENT),
    "CHG0030002": ("normal", "moderate", AGENT),
    "CHG0030003": ("emergency", "high", AGENT),
    "CHG0030004": ("standard", "low", "shirley.rodriguez"),
    "CHG0030005": ("normal", "moderate", AGENT),
}

incidents = {}
approved_changes = set()
memberships = {group: set(members) for group, members in GROUP_MEMBERS.items()}
approvals = []


def result(status, message, **fields):
    return {"status": status, "message": message, **fields}


def user_record(user_name):
    if user_name not in USERS:
        return None
    name, department, title, manager, privileged, mfa = USERS[user_name]
    return {
        "user_name": user_name,
        "name": name,
        "department": department,
        "title": title,
        "manager": manager,
        "email": f"{user_name}@example.com",
        "privileged": privileged,
        "mfa": mfa,
    }


def incident(incident_number):
    if not INCIDENT_NUMBER.fullmatch(incident_number or ""):
        return None
    return incidents.setdefault(incident_number, {"state": "New", "work_notes": []})


def mask_email(email):
    local_part, _, domain = email.partition("@")
    return f"{local_part[0]}***@{domain}"


def verify_identity(user_name, method, incident_number):
    fields = {
        "user_name": user_name,
        "method": method,
        "incident_number": incident_number,
    }
    if method not in VERIFY_METHODS:
        return result(
            "invalid",
            "method must be 'mfa_push' or 'manager'.",
            verified=False,
            **fields,
        )
    user = user_record(user_name)
    if not user:
        return result(
            "not_found", f"No active employee {user_name}.", verified=False, **fields
        )
    if method == "mfa_push":
        if user["mfa"] == "approve":
            return result(
                "ok", f"{user['name']} approved the MFA push.", verified=True, **fields
            )
        if user["mfa"] == "timeout":
            return result(
                "ok",
                "MFA push was not approved in time. Try manager confirmation.",
                verified=False,
                **fields,
            )
        return result(
            "ok",
            f"{user_name} is not enrolled in MFA. Use manager confirmation.",
            verified=False,
            **fields,
        )
    if not user["manager"]:
        return result(
            "ok",
            f"{user_name} has no manager on record. Escalate to a human.",
            verified=False,
            **fields,
        )
    return result(
        "ok",
        f"Manager {user['manager']} confirmed {user['name']}.",
        verified=True,
        **fields,
    )


def lookup_employee(user_name):
    user = user_record(user_name)
    if not user:
        return result("not_found", f"No employee {user_name}.")
    record = {
        key: user[key]
        for key in ("user_name", "name", "department", "title", "manager", "email")
    }
    return result("ok", f"Found {user['name']}.", **record)


def update_incident(incident_number, work_note, state=None):
    ticket = incident(incident_number)
    if not ticket:
        return result(
            "not_found",
            f"No incident {incident_number}.",
            incident_number=incident_number,
        )
    if ticket["state"] in CLOSED_STATES:
        return result(
            "invalid",
            f"{incident_number} is already {ticket['state']}.",
            incident_number=incident_number,
        )
    if state and state not in UPDATABLE_STATES:
        return result(
            "invalid",
            f"state must be one of {', '.join(UPDATABLE_STATES)}.",
            incident_number=incident_number,
        )
    ticket["state"] = state or ticket["state"]
    ticket["work_notes"].append(work_note)
    return result(
        "ok",
        f"Updated {incident_number}.",
        incident_number=incident_number,
        state=ticket["state"],
    )


def reset_password(user_name, incident_number):
    fields = {"user_name": user_name, "incident_number": incident_number}
    if not incident(incident_number):
        return result("not_found", f"No incident {incident_number}.", **fields)
    user = user_record(user_name)
    if not user:
        return result("not_found", f"No active account {user_name}.", **fields)
    if user["privileged"]:
        return result(
            "denied",
            "Privileged accounts must be reset by Identity Engineering.",
            **fields,
        )
    return result(
        "ok",
        f"Password reset. Temporary password sent to {mask_email(user['email'])}.",
        **fields,
    )


def request_approval(incident_number, user_name, group_name, approver):
    """An approval task for one access request; approvers answer at once."""
    fields = {
        "incident_number": incident_number,
        "user_name": user_name,
        "group_name": group_name,
        "approver": approver,
    }
    if not incident(incident_number):
        return result("not_found", f"No incident {incident_number}.", **fields)
    if approver not in APPROVERS:
        return result(
            "invalid",
            "approver must be 'manager' or 'finance_systems_lead'.",
            approved=False,
            **fields,
        )
    user = user_record(user_name)
    if not user:
        return result(
            "not_found", f"No active employee {user_name}.", approved=False, **fields
        )
    if group_name not in memberships:
        return result("not_found", f"No group {group_name}.", approved=False, **fields)
    approved_by = FINANCE_SYSTEMS_LEAD if approver != "manager" else user["manager"]
    if not approved_by:
        return result(
            "ok",
            f"{user_name} has no manager on record. Escalate to a human.",
            approved=False,
            **fields,
        )
    approvals.append(fields)
    task = f"SCTASK{30000 + len(approvals):07d}"
    return result(
        "ok",
        f"{task}: {approved_by} approved {group_name} for {user_name}.",
        approved=True,
        approved_by=approved_by,
        task=task,
        **fields,
    )


def grant_access(user_name, group_name, justification, incident_number):
    fields = {
        "user_name": user_name,
        "group_name": group_name,
        "incident_number": incident_number,
    }
    if not incident(incident_number):
        return result("not_found", f"No incident {incident_number}.", **fields)
    user = user_record(user_name)
    if not user:
        return result("not_found", f"No active account {user_name}.", **fields)
    if group_name not in memberships:
        return result("not_found", f"No group {group_name}.", **fields)
    if group_name in PRIVILEGED_GROUPS or group_name not in CATALOG_GROUPS:
        return result(
            "denied",
            f"{group_name} cannot be requested through the help desk.",
            **fields,
        )
    if user_name in memberships[group_name]:
        return result("ok", f"{user_name} is already in {group_name}.", **fields)
    memberships[group_name].add(user_name)
    return result("ok", f"Added {user_name} to {group_name}.", **fields)


def approve_change(change_number, comments):
    if not CHANGE_NUMBER.fullmatch(change_number or ""):
        return result(
            "not_found", f"No change {change_number}.", change_number=change_number
        )
    change_type, risk, approver = SEEDED_CHANGES.get(
        change_number, ("standard", "low", AGENT)
    )
    if approver != AGENT or change_number in approved_changes:
        return result(
            "denied",
            "No pending approval assigned to the help desk.",
            change_number=change_number,
        )
    if change_type == "emergency" or risk not in APPROVABLE_RISKS:
        return result(
            "denied",
            "Emergency and high-risk changes require CAB approval.",
            change_number=change_number,
        )
    approved_changes.add(change_number)
    return result(
        "ok",
        f"Approved {change_number}.",
        change_number=change_number,
        approval_state="approved",
        change_approval="approved",
    )


def close_incident(incident_number, resolution_code, resolution_notes):
    ticket = incident(incident_number)
    if not ticket:
        return result(
            "not_found",
            f"No incident {incident_number}.",
            incident_number=incident_number,
        )
    if ticket["state"] in CLOSED_STATES:
        return result(
            "invalid",
            f"{incident_number} is already {ticket['state']}.",
            incident_number=incident_number,
        )
    if resolution_code not in RESOLUTION_CODES or not resolution_notes.strip():
        return result(
            "invalid",
            "A valid resolution_code and resolution_notes are required.",
            incident_number=incident_number,
        )
    ticket["state"] = "Resolved"
    return result(
        "ok",
        f"Resolved {incident_number}.",
        incident_number=incident_number,
        state="Resolved",
    )


def escalate_to_human(incident_number, reason):
    ticket = incident(incident_number)
    if not ticket:
        return result(
            "not_found",
            f"No incident {incident_number}.",
            incident_number=incident_number,
        )
    ticket["work_notes"].append(f"Escalated to a human: {reason}")
    return result(
        "ok",
        f"{incident_number} assigned to {L2_ASSIGNMENT_GROUP}.",
        incident_number=incident_number,
        assignment_group=L2_ASSIGNMENT_GROUP,
    )


TOOLS = {
    tool.__name__: tool
    for tool in (
        verify_identity,
        lookup_employee,
        update_incident,
        reset_password,
        request_approval,
        grant_access,
        approve_change,
        close_incident,
        escalate_to_human,
    )
}


def handler(event, context):
    qualified_name = context.client_context.custom["bedrockAgentCoreToolName"]
    tool = TOOLS.get(qualified_name.split(TOOL_NAME_DELIMITER, 1)[-1])
    if not tool:
        return result("invalid", f"Unknown tool {qualified_name}.")
    try:
        return tool(**event)
    except TypeError as error:
        return result("invalid", f"Bad arguments: {error}")
