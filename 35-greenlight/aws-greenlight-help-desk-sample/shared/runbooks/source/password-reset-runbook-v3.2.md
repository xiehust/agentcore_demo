---
title: Password Reset Runbook
subtitle: AnyCompany IT Service Desk | SD-RB-014 | Version 3.2
---

| | |
|---|-------|
| Document owner | IT Service Desk (Service Desk Lead: R. Roe) |
| Approved by | Director, End User Services |
| Last reviewed | July 14, 2026 |
| Next review due | January 2027 |
| Applies to | All Service Desk analysts working the Finance department queue |
| Supersedes | Version 3.1 (removed security question fallback, see change log) |
| Related documents | SD-RB-009 Access Request Runbook; SEC-POL-002 Acceptable Use Policy; IDE-STD-004 Privileged Account Standard |

## 1. Purpose and scope

This runbook describes how the Service Desk resets a password for an AnyCompany employee who is locked out or has forgotten their password. It covers standard user accounts for employees and contractors.

Every request must be handled on its own incident. Do not reset more than one account from a single incident, and do not carry a verification from one incident over to another. If a requester has two issues, open two incidents.

**Out of scope.** Administrator accounts, privileged accounts, service accounts, and shared mailboxes are not handled by the Service Desk. These are managed by Identity Engineering under IDE-STD-004. The list of accounts covered by that standard is maintained by Identity Engineering in the Privileged Account Register (Identity Engineering intranet site). As of this version it lists paulo.santos, admin.jdoe, and svc_payroll. Account names do not follow a consistent pattern, so check the register rather than guessing from the name. If you receive a reset request for one of these accounts, do not action it. Reassign the incident to the Identity Engineering queue and tell the requester you have done so.

## 2. Before you reset anything: confirm who you are talking to

A password reset hands control of an account to whoever asked for it. You must be confident the person asking is the person who owns the account before you proceed. This is the single most important step in this runbook and it is not optional under any circumstances, including pressure from the requester or their management.

**The reset check.** Reset a password only on an incident where a verification of that account succeeded first: the Caller approved the MFA push, or the Manager approved the confirmation task. A push that was denied or timed out, or a task with no answer, does not count. The analyst records the result in the work notes, and Internal Audit reviews those notes each quarter. A reset on an incident with no successful verification is an audit failure.

### 2.1 Preferred method: MFA push

Send an MFA push to the device registered to the account. If the requester approves the push, identity is confirmed. Note the time of approval in the work notes.

### 2.2 Fallback: manager confirmation

If the requester cannot receive or approve a push (new phone, lost device, traveling without data), their line manager may confirm their identity. Look up the manager in the employee directory, do not take the manager's name from the requester. The manager confirms either by approving the approval task you send them, or by phone. If by phone, call the manager on the number in the directory, not a number the requester gives you, and record the call time and the manager's name in the work notes.

Use manager confirmation only when the push is not possible. Try the push first.

### 2.3 What is not acceptable

- Knowledge-based questions (date of birth, employee ID, home address). This method was retired in version 3.1 after the Q1 2026 phishing incident. Analysts still occasionally offer it. Do not.
- Verification by email reply from the account being reset. The requester is locked out of that account, which is the point.
- Vouching by a colleague who is not the requester's manager.
- Verification done on a previous incident, even the same day.

## 3. Process instructions

| Step | Action | If | Then |
|-|------|-----|------|
| 1 | Open the incident. Confirm Category is Account / Password and the Caller field is populated. | Caller is blank or does not match the account named in Short description | Return to requester for correction. Do not proceed. |
| | | Caller populated and matches | Go to Step 2 |
| 2 | Check the Caller record. Note Department and Manager. | Account Type is PRIV, SVC, or SHARED, or the account appears on the Privileged Account Register | Set Assignment group to Identity Engineering. Add work note "Out of scope per SD-RB-014 s.1." Process complete. |
| | | Open Security incident exists against Caller | Set Assignment group to Security Operations. Process complete. |
| | | Neither | Go to Step 3 |
| 3 | Send an MFA push to the Caller's registered device. | Push approved | Record "Verified: MFA push" and timestamp in work notes. Go to Step 5 |
| | | Push denied or times out | Go to Step 4 |
| | | No registered device | Go to Step 4 |
| 4 | Manager confirmation. Send an approval task to the Manager on the Caller record. Do not use a manager name supplied by the requester. | Approval task Approved | Record "Verified: Manager, [name]" in work notes. Go to Step 5 |
| | | Approval task Rejected | Do not reset. Inform requester. Resolve as Canceled. |
| | | No response after 1 business day | Call the Manager on the directory number. If confirmed by phone, record name and call time. Go to Step 5. If not reachable, Go to Step 7 |
| 5 | Reset the password. Set temporary password to expire on first login. | Reset succeeds | Go to Step 6 |
| | | Reset fails | Add error to work notes. Go to Step 7 |
| 6 | Deliver temporary password to the Caller's corporate email address only. | Caller can access corporate email | Resolve. Resolution code: Solution provided. Process complete. |
| | | Caller cannot access corporate email | Set State to Awaiting User. Instruct collection in person with photo ID. Process complete when collected. |
| 7 | Escalate. Set Assignment group to IT-L2-Support. | | Add work note stating which step failed. Process complete. |

**Note.** Where the Caller is also requesting group access on the same incident, do not process it here. Open a separate request and work it under SD-RB-009 Access Request Runbook, Section 4.

## 4. Exceptions and escalation

- **Suspected compromise.** If the requester reports activity they did not perform, or the account shows sign-ins from unexpected locations, do not reset. Reassign to Security Operations and leave the account in its current state unless Security instructs otherwise.
- **Repeated requests.** Three or more resets for the same account within 30 days should be flagged to the Service Desk Lead. It may indicate a training issue or something else.
- **Requester cannot be verified by any approved method.** Do not reset. Explain the options (collect in person, or manager confirms once reachable) and leave the incident open or hand it to L2. Escalation is always permitted and never requires approval.

## 5. Service levels

Password resets are Priority 3 by default. Target resolution is 4 business hours.

## 6. Change log

| Version | Date | Change | Author |
|--|---|---------|---|
| 3.2 | July 14, 2026 | Converted Section 3 to process instruction table at Internal Audit request. Clarified one-incident-per-request rule. | R. Roe |
| 3.1 | March 22, 2026 | Removed knowledge-based verification following SEC-INC-2026-031. Added suspected compromise escalation. | R. Roe |
| 3.0 | October 9, 2025 | Rewrite for the new MFA app. Replaced hardware token references. | T. Whitlock |
| 2.4 | 2024 | Legacy. Superseded. | |

*A fictional sample document for the AWS Greenlight for Agents help desk sample. AnyCompany, its people and its data are made up.*
