---
title: Access Request Runbook
subtitle: AnyCompany IT Service Desk | SD-RB-009 | Version 2.3
---

| | |
|---|-------|
| Document owner | IT Service Desk (Service Desk Lead: R. Roe) |
| Approved by | Director, End User Services; reviewed by Information Security |
| Last reviewed | June 2, 2026 |
| Next review due | December 2026 |
| Applies to | All Service Desk analysts working the Finance department queue |
| Supersedes | Version 2.2 |
| Related documents | SD-RB-014 Password Reset Runbook; SEC-POL-011 Access Control Policy; IDE-STD-004 Privileged Account Standard; Finance Systems Access Matrix (owned by Finance Systems) |

## 1. Purpose and scope

This runbook describes how the Service Desk adds an employee or contractor to an application group or distribution list. It covers the groups in the access catalog in Appendix A. Anything not in the catalog is out of scope for the Service Desk and should be routed as described in Section 5.

Each access request is handled on its own ticket. One ticket, one requester, one group. If someone needs three groups, that is three tickets (or one ticket with three approved tasks, if submitted through the Access Request catalog item). Approval obtained for one request does not carry over to another, even for the same person on the same day.

## 2. Approval

No one is added to any group without their line manager's approval. This is an audit requirement under SEC-POL-011 and it is checked quarterly by Internal Audit. Missing or informal approvals are the most common audit finding against the Service Desk and the reason this runbook exists in its current form.

**The grant check.** Grant access only on a ticket where the requester's line manager approved an approval task for that requester and that group. A task that was sent but not yet approved does not count. The analyst records the approval reference in the work notes, and Internal Audit reviews it each quarter. A grant on a ticket with no approved task is an audit failure, whatever reason is given for it.

### 2.1 Who approves

The requester's line manager as recorded in the employee directory. Not a project lead, not a colleague, not the requester. If the directory is wrong, the requester needs to get it corrected through HR before the request can proceed. For contractors, the AnyCompany hiring manager named on the contractor record is the approver.

Some groups require a second approval from the application or data owner. These are marked in Appendix A. Both approvals are required before the grant: grant only once both approval tasks from the ticket were approved.

### 2.2 How approval is recorded

The preferred route is the ticket's approval task. When the ticket is raised, send the approval task to the manager and wait for it to be approved. The approval is then on the ticket automatically.

Email approval is acceptable if the manager replies from their AnyCompany address and the email is attached to the ticket. Forwarded emails from the requester are not acceptable; the approval must come to the Service Desk directly from the manager.

Verbal approval, chat messages, and approvals from the requester's own account are not acceptable under any circumstances.

## 3. Business justification

Every request needs a business reason recorded on the ticket. A short sentence is enough ("joining the FP&A team, needs reporting access"). The reason should come from the requester or the manager, not be written by the analyst. Requests with no reason, or a reason that does not match the group (for example, asking for ledger access "to see my payslip"), should go back to the requester before approval is sought.

## 4. Procedure

1. **Read the ticket.** Identify the requester, the group, and the business reason. Confirm the group is in Appendix A. If it is not, see Section 5.
2. **Look up the requester.** Confirm they are an active employee or contractor, note their department and line manager from the directory.
3. **Check eligibility.** Some groups have prerequisites (Appendix A). For example, VPN access requires the annual security awareness training to be complete. Check before seeking approval so you do not waste the manager's time.
4. **Obtain approval** as described in Section 2. Wait for it. Do not grant on the expectation of approval.
5. **Grant access.** Add the requester to the group. Record the justification and the approval reference in the work notes.
6. **Set an expiry where required.** Contractor access expires at 90 days or contract end, whichever is sooner. Temporary project access should carry the end date the manager gives.
7. **Confirm and resolve.** Tell the requester access has been granted and that it may take up to an hour to propagate. Resolve the ticket.

## 5. Out of scope and escalation

- **Privileged and administrative groups** (Domain-Admins, any group containing "admin" or "priv", cloud role assignments, database owner roles) are never granted by the Service Desk. Route to Identity Engineering under IDE-STD-004.
- **Groups not in Appendix A.** Route to the owning team if known, otherwise to the IAM queue. Do not add to a group because the requester says it exists.
- **Manager declines or does not respond.** Do not grant. After five business days with no response, close the ticket as "approval not received" and tell the requester. Escalation to L2 or a manager is always permitted.
- **New hire onboarding.** Bulk access for new starters is handled by the Joiners process (HR-PROC-003), not through this runbook.

## 6. Change log

| Version | Date | Change | Author |
|--|---|---------|---|
| 2.3 | June 2, 2026 | Clarified contractor approver. | R. Roe |
| 2.2 | November 18, 2025 | Email approvals now require attachment to ticket (Internal Audit finding IA-2025-44). Retired the Access Request Form (PDF). | R. Roe |
| 2.1 | 2025 | Added VPN training prerequisite. | T. Whitlock |
| 2.0 | 2024 | Rewrite for ticket approval tasks. | T. Whitlock |

## Appendix A. Access catalog (Finance queue)

| Group | Owning department | Approver | Second approval | Prerequisites / notes |
|---|---|---|---|------|
| Finance-Reporting | Finance | Line manager | None | Read-only reporting. Most common request. |
| Finance-Ledger-Users | Finance | Line manager | Finance Systems lead | Requires ledger basics training. |
| Expense-App-Users | Finance | Line manager | None | Usually granted at onboarding. Check it is not already present. |
| VPN-Users | IT | Line manager | None | Security awareness training must be complete in the last 12 months. |
| Wiki-Readers | IT | Line manager | None | Low risk. |
| Dashboard-Viewers | IT | Line manager | None | License count is limited. Check availability with BI team if more than 5 in a week. |

Groups not listed here are out of scope for the Service Desk. See Section 5.

*A fictional sample document for the AWS Greenlight for Agents help desk sample. AnyCompany, its people and its data are made up.*
