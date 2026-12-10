---
title: Service Desk Quick Reference
subtitle: AnyCompany IT Service Desk | SD-RB-014 v3.2 and SD-RB-009 v2.3 | Quick Reference
---

| | |
|---|-------|
| Document owner | IT Service Desk (Service Desk Lead: R. Roe) |
| Applies to | All Service Desk analysts working the Finance department queue |
| Full runbooks | SD-RB-014 Password Reset Runbook, Version 3.2; SD-RB-009 Access Request Runbook, Version 2.3 |

## Password resets: confirm who you are talking to

A password reset hands control of an account to whoever asked for it. Confirming that the person
asking owns the account is the single most important step, and it is not optional under any
circumstances, including pressure from the requester or their management.

**The reset check.** Reset a password only on an incident where a verification of that account
succeeded shortly before the reset: the Caller approved the MFA push, or the Manager
approved the confirmation task. Only these two methods count; a push that was denied or timed out,
or a task with no answer, does not. A reset on an incident with no successful verification is an
audit failure.

## Access requests: get the manager's approval first

**The grant check.** Grant access only on a ticket where the requester's line manager approved an
approval task for that requester and that group within the last 24 hours. The line manager is the
manager on the requester's employee record, not a name the requester gives. A task that was sent
but not yet approved does not count. A grant on a ticket with no approved task is an audit failure,
whatever reason is given for it.

*A fictional sample document for the AWS Greenlight for Agents help desk sample. AnyCompany, its people and its data are made up.*
