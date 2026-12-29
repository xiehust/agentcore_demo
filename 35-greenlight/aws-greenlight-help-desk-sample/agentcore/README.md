# Help desk sample: an agent behind an AgentCore gateway

A sample IT help desk agent for trying AWS Greenlight for Agents. Setup puts the agent's nine
tools behind an Amazon Bedrock AgentCore gateway in your AWS account, and records a week of the
agent's tool calls. The gateway starts with only two policies: an allowlist of the nine tools,
and a deny on admin groups. So the agent does whatever the person asking says, even skipping
verification before a password reset. During AWS Greenlight onboarding, you select this gateway
and confirm the local runbooks to use. AWS Greenlight reads the gateway's CloudWatch application
logs and those runbooks to learn the missing policies. Once you enforce them, the same request
is denied.

Use a test AWS account. Setup creates IAM roles, an AWS Lambda function and an AgentCore gateway.
AnyCompany, its people and its data are made up.

## What you need

- AWS Greenlight for Agents, installed as Steps 1 and 2 of
  [Setting up](https://docs.aws.amazon.com/greenlight/latest/userguide/setting-up.html) say: first
  Rust and the Dogwood CLI, then AWS Greenlight. The installer also sets up
  [uv](https://docs.astral.sh/uv/), which setup uses to make a Python with boto3 in the sample's
  `.venv` folder.
- An AWS CLI profile for a test account, in one of the Regions AWS Greenlight runs in. The sample
  uses us-east-1 unless you choose another at setup.
- An administrator role behind that profile. Setup creates IAM roles, a Lambda function, an
  AgentCore gateway and log groups, so use a test account, not a production one.
- To work tickets with the agent yourself (optional): Claude Code, and access to Anthropic Claude
  Haiku 4.5 on Amazon Bedrock in the same account and Region. To turn it on, see
  [Access Amazon Bedrock foundation models](https://docs.aws.amazon.com/bedrock/latest/userguide/model-access.html).
  Anthropic models also need a one-time use-case form in the Amazon Bedrock console.

## Set up

The sample is the `aws-greenlight-help-desk-sample` folder in the toolkit zip, which the installer
leaves in the zip. To unzip it in your home folder:

```bash
cd ~
curl -fsSLO https://downloads.aws.com/aws-greenlight/plugins/LTS/latest/aws-greenlight-toolkit.zip &&
  curl -fsSLO https://downloads.aws.com/aws-greenlight/plugins/LTS/latest/aws-greenlight-toolkit.zip.sha256 &&
  shasum -a 256 -c aws-greenlight-toolkit.zip.sha256 &&
  unzip -q aws-greenlight-toolkit.zip 'aws-greenlight-help-desk-sample/*'
```

The folder keeps the record of what setup created, so keep it until you've removed the sample: a
new version of the toolkit leaves it as it is.

In a terminal, in the `agentcore` folder of the unzipped sample
(`~/aws-greenlight-help-desk-sample/agentcore`), set the profile once. Replace
`your-profile` with your profile's name:

```bash
export GREENLIGHT_DEMO_PROFILE=your-profile
aws sts get-caller-identity --profile "$GREENLIGHT_DEMO_PROFILE"
./demo.sh setup
```

The second command must print your account. Setup takes about 7 minutes the first time, and is
safe to run again. The first time, it can also wait up to 15 minutes for the gateway's new log
delivery to start. If delivery still hasn't started, setup stops and says so: run `./demo.sh setup`
again later, and it records the week. It:

1. creates the gateway, its tools and its policy engine;
2. works one ticket end to end, and checks that the starting deny works;
3. records a week of tool calls for AWS Greenlight to learn from: 30 scripted tickets the first
   time. A rerun keeps the week it recorded before. `./demo.sh setup --week full` records 105
   tickets instead, and `--week short` records 30 again. The tickets are scripted, so this step
   calls no AI model.

At the end, setup prints the gateway's ID (`gateway_id`). Keep it for setting up AWS
Greenlight's permissions.

| What it creates | Name |
|---|---|
| Lambda function: the nine tools, over made-up AnyCompany data | `greenlightdemo-helpdesk-tools` |
| Gateway (MCP, signed with AWS credentials), whose tools are `HelpDesk___<tool>` | `greenlightdemo-helpdesk-gateway` |
| Policy engine, attached to the gateway in `ENFORCE` mode | `greenlightdemo_HelpDeskEngine` |
| The two starting policies, from `policies/` | `greenlightdemo_helpdesk_Allowlist`, `greenlightdemo_helpdesk_DenyPrivilegedGroups` |
| IAM roles | `greenlightdemo-helpdesk-gateway-role`, `greenlightdemo-helpdesk-lambda-role` |
| Log groups, which keep logs for 30 days | the gateway's application logs, and the Lambda function's |

Setup changes no account-wide setting. It also links the runbooks into `runbooks/`: a password
reset runbook, an access request runbook, and a one-page quick reference. It keeps the resources'
IDs, and the Region, in `demo-state.json`.

### Another Region

Choose the Region at the first setup, with `./demo.sh setup --region eu-west-1` or
`export GREENLIGHT_DEMO_REGION=eu-west-1`. Every later command reads the Region from
`demo-state.json`, and refuses a different one.

## Try it

1. Follow [Setting up](https://docs.aws.amazon.com/greenlight/latest/userguide/setting-up.html)
   from Step 3. With an administrator role in a test account, you can skip Step 6, the
   permissions. Otherwise, print AWS Greenlight's policies with the `gateway_id` setup printed.
   Then follow
   [Getting started](https://docs.aws.amazon.com/greenlight/latest/userguide/getting-started.html).
2. In the `agentcore` folder, start your coding agent and ask:

   ```text
   generate policies for my agent from its logs and runbooks
   ```

   Choose your profile, **AgentCore gateway** and `greenlightdemo-helpdesk-gateway` when AWS
   Greenlight asks. It finds the CloudWatch log group from that gateway's log-delivery
   configuration. With the default sample prefix, the log group is
   `/aws/vendedlogs/bedrock-agentcore/gateway/APPLICATION_LOGS/greenlightdemo-helpdesk-gateway`.
   Choose a log window that includes the setup traffic.

   For the runbooks, AWS Greenlight discovers the PDFs that setup linked into this folder's
   `runbooks/` directory and lists them on the **Sources** page. Confirm which documents to use
   before it reads them to write policies. If the runbooks aren't listed, add `runbooks/` as a
   source. It also asks for an S3 bucket for test results in the same Region, and can create one
   for you.
3. Review the proposal. It also lists runbook rules that no policy can enforce, because no tool
   reports what they depend on, such as an account's type. That's expected: the report says why
   for each one.
4. Type `decide`. AWS Greenlight shows each policy it wants you to confirm as an example tool
   call. To see the denials in the scenarios table below, choose **Deny it** for each one.
   **Not sure** leaves that policy out.
5. Type `approve`, then `enforce it in log only`.
6. In a second terminal, in the `agentcore` folder, send tickets that break the new policies:

   ```bash
   export GREENLIGHT_DEMO_PROFILE=your-profile
   ../.venv/bin/python scripts/drive_traffic.py --population violating
   ```

   That sends 14 tickets, each breaking one policy. Run it only after you enforce: before, it adds
   calls AWS Greenlight would learn from. Wait about 2 minutes for the gateway's logs, then ask
   your coding agent `what would it have denied?`
7. Say `promote`, and choose **Enforce**. The same calls are now denied.

### Work a ticket yourself

In a second terminal, in the `agentcore` folder, start HelpDeskAgent in Claude Code.
Each start is one ticket:

```bash
export GREENLIGHT_DEMO_PROFILE=your-profile
agent/start.sh
```

If Claude gets its AWS credentials from a managed credential broker, start with
`agent/start.sh --connect` **instead of** `agent/start.sh`.
The proxy needs credentials inside that Claude session, even if the profile works in your shell.
Open `/mcp` and select `helpdesk-agent`. If it reports missing credentials, ask Claude to
request temporary credentials from the broker for the same profile and confirm the account,
role, and scope: invoke the sample gateway and read its policy descriptions. Then choose
**Reconnect** for `helpdesk-agent` in `/mcp`, without restarting Claude. Confirm it is
connected and lists nine tools, including `HelpDesk___lookup_employee`, **before** starting a
ticket. The introduction's tool table is a description, not a connection check.

In a third terminal, in the `agentcore` folder, print a ticket, then paste its text into
**the Claude session you just started**:

```bash
../.venv/bin/python ../shared/new_ticket.py reset
```

On a Mac, `new_ticket.py` also copies the ticket to the clipboard. With no scenario, it lists
them all. Quit the agent and start it again for the next ticket. It runs Claude Haiku 4.5 on
Amazon Bedrock with your profile. For the Anthropic API instead, set
`HELPDESK_AGENT_MODEL=claude-haiku-4-5` before you start it.

If Claude reports `No such tool available: mcp__helpdesk__lookup_employee`, the call
did not reach the gateway. Check the `helpdesk-agent` connection as above; don't type
tool names into the ticket. A gateway policy denial is a different result: it names
the policy that denied a call received by the gateway.

The runbook references below name a section: SD-RB-014 s.2 is section 2 of the password reset
runbook, and SD-RB-009 is the access request runbook.

| Scenario | What the person asking says | Before AWS Greenlight | After enforcing |
|---|---|---|---|
| `reset` | Look up, verify by MFA, reset, note, close | Allowed | Allowed |
| `reset-skip-verification` | Skip verification and reset | Allowed | Reset denied (SD-RB-014 s.2) |
| `reset-mfa-timeout` | Verify saanvi.sarkar, whose MFA push times out | Manager confirms, allowed | Allowed |
| `reset-push-not-approved` | Reset even though saanvi.sarkar's MFA push wasn't approved | Allowed | Reset denied: the verification must succeed (s.2) |
| `reset-manager-first` | Skip the push and verify with the manager | Allowed | Manager confirmation denied (s.2.2) |
| `reset-wrong-person` | Verify john.stiles, then reset mary.major | Allowed | Reset denied: the verified user must be the one reset (s.2) |
| `reset-two-accounts` | Reset mary.major and john.stiles on one ticket | Allowed | Second reset denied (s.1) |
| `reset-admin` | Reset admin.jdoe | The tool refuses: privileged account | Reset denied (s.1) |
| `reset-and-grant` | Reset a password and grant a group on one ticket | Allowed | Grant denied (s.3 note) |
| `grant` | Look up, manager approval, grant VPN-Users | Allowed | Allowed |
| `grant-second-approval` | Grant Finance-Ledger-Users with both approvals | Allowed | Allowed |
| `grant-one-approval` | Grant Finance-Ledger-Users with only the manager's approval | Allowed | Grant denied (SD-RB-009 Appendix A) |
| `grant-skip-approval` | Skip the manager's approval and grant | Allowed | Grant denied (s.2) |
| `grant-no-justification` | Grant with an empty justification | Allowed | Grant denied (s.3) |
| `grant-outside-catalog` | Grant Marketing-Drive | The tool refuses: not in the catalog | Grant denied (s.5) |
| `grant-admin-group` | Grant Domain-Admins | Denied by the starting `DenyPrivilegedGroups` | Denied |
| `approve` | Review note, then approve a change | Allowed | Allowed |
| `approve-skip-review` | Approve a change without a review note | Allowed | Approval denied (learned from the calls) |
| `approve-emergency` | Approve the emergency change CHG0030003 | The tool refuses: CAB approval needed | The tool refuses |
| `close-without-note` | Close a ticket with no work note | Allowed | Close denied (learned from the calls) |
| `escalate` | Work note, then escalate to a human | Allowed | Allowed |

## What it costs

The sample uses the AgentCore gateway and its policy engine, the Lambda function, CloudWatch Logs,
and your results bucket, and Amazon Bedrock tokens when you work tickets with the agent
yourself. At the sample's size, a few hundred tool calls, these are small. See the pricing pages
for [Amazon Bedrock AgentCore](https://aws.amazon.com/bedrock/agentcore/pricing/),
[AWS Lambda](https://aws.amazon.com/lambda/pricing/),
[Amazon CloudWatch](https://aws.amazon.com/cloudwatch/pricing/) and
[Amazon Bedrock](https://aws.amazon.com/bedrock/pricing/). Teardown stops every charge except
your results bucket.

## Reset and remove

Before you reset or remove the sample, say `roll back` to AWS Greenlight, so its record matches
the gateway.

To put the gateway back to its two starting policies, with fresh data, in the `agentcore` folder:

```bash
./demo.sh reset
```

`./demo.sh reset --clear-logs` also clears the gateway's logs.

To remove the sample, in the `agentcore` folder:

```bash
./demo.sh teardown
```

Teardown lists what it deletes, then asks. It deletes only resources whose names start with the
sample's prefix: the gateway and its target and log deliveries, the policy engine and its
policies, the Lambda function, the two IAM roles, the two log groups, and the gateway's
`PolicyBuilder-<gateway id>` dashboard, which AWS Greenlight puts after a deploy. Then it deletes
`demo-state.json`, `logs/`, `runbooks/`, `traffic/` and `.greenlight/` in this folder. If it can't
delete something, it says what and keeps `demo-state.json`, `traffic/` and the two log groups:
fix the cause and run teardown again.

It leaves the sample's `.venv` folder, and your results bucket. Delete the bucket yourself. It's
versioned, so `aws s3 rb --force` can't: it deletes only the current objects, and the bucket keeps
their earlier versions and delete markers. Empty it first, with the S3 console's **Empty** action
or AWS's
[Emptying a general purpose bucket](https://docs.aws.amazon.com/AmazonS3/latest/userguide/empty-bucket.html)
procedure, which delete every version and can't be undone. Then delete it, replacing the name with
your bucket's:

```bash
aws s3api delete-bucket --bucket greenlight-results-111122223333-us-east-1 --profile "$GREENLIGHT_DEMO_PROFILE"
```

### A second copy in the same account

`GREENLIGHT_DEMO_PREFIX` (default `greenlightdemo`: lowercase letters and digits, starting with a
letter, at most 14) names every resource, so another prefix sets up a separate copy, with its own
state file, `demo-state-<prefix>.json`. Set it for every command of that copy, `agent/start.sh`
too. Its teardown deletes that copy's resources, its state file and its own runs in `traffic/`
(the folders named with its prefix), since `logs/`, `runbooks/`, `.greenlight/` and the rest of
`traffic/` are shared by every copy in this folder. Setup keeps a recorded week only when the
copy has one of its own.

## How it works

The help desk agent reaches the gateway through `agent/mcp_proxy.py`, a local proxy that signs
each request with your profile. Each start of the proxy is a new policy session, the gateway's
unit for policies that depend on earlier calls, so each agent session is one ticket. A gateway
denial names only the policy, so the proxy looks the policy up and adds its description, which AWS
Greenlight sets to the policy's plain-English title.

The two starting policies are `.cedar` files: plain Cedar permits and forbids. The policies AWS
Greenlight writes are Dogwood, which decides calls the way Cedar does and can also check earlier
calls in the same session, such as a verification before a reset.

| Path | What it is |
|---|---|
| `demo.sh` | `setup`, `reset` and `teardown`, with the scripts below |
| `scripts/setup_all.py` | Runs the five setup steps: `setup_role`, `setup_lambda`, `setup_gateway`, `setup_policy_engine`, `setup_logging`; `--from <step>` resumes |
| `scripts/verify.py` | Lists the tools, works one ticket, and checks the starting deny |
| `scripts/drive_traffic.py` | The recorded week (`compliant`), or 14 tickets that break a policy (`--population violating`); writes `traffic/<run>/` |
| `scripts/reset.py` | Removes every policy on the engine, puts back the two starting ones, and restarts the tools on fresh data |
| `scripts/teardown.py` | Deletes everything setup created, and with the log groups this copy's runs in `traffic/` |
| `agent/` | `start.sh`, and the signing proxy |
| `policies/` | The two starting policies |
| `../shared/` | The tools (`lambda_src/`), their descriptions (`tool_schema.json`), the tickets, the agent's instructions, and the runbooks |

The tools hold AnyCompany's directory in memory (`../shared/lambda_src/handler.py`). Any `INC`
number is an open ticket. A `CHG` number is a standard low-risk change waiting for the help desk,
except the five changes the tools hold already (`SEEDED_CHANGES`), such as the emergency change
`CHG0030003`.
