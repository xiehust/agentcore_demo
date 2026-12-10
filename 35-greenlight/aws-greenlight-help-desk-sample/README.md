# AWS Greenlight for Agents: help desk sample

A sample IT help desk agent to try AWS Greenlight for Agents on. Setup puts the agent's nine tools
behind an Amazon Bedrock AgentCore gateway in your AWS test account, and records a week of the
agent's tool calls. AWS Greenlight then learns the policies the gateway is missing, from those
calls and the help desk's runbooks, and enforces them.

AnyCompany, its people and its data are made up.

This folder comes in the AWS Greenlight toolkit zip, beside the toolkit's
`aws-greenlight-for-agents` folder. Start with [agentcore/README.md](agentcore/README.md): what you need, setup (about 7 minutes,
plus up to 15 the first time while the gateway's log delivery starts), trying it with AWS
Greenlight, what it costs, and how to remove it.

| Folder | What it is |
|---|---|
| `agentcore/` | Setup, teardown and the agent, for an AgentCore gateway |
| `shared/` | The tools, the tickets, the agent's instructions, and the runbooks |
