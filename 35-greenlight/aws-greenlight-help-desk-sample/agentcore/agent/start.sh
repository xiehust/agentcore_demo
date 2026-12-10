#!/usr/bin/env bash
# Start a Claude Code session that acts as HelpDeskAgent: only the nine gateway tools, on Haiku.
# Each start is one ticket. Use --connect if Claude needs credentials issued inside its own session.
# Usage: ./start.sh            the agent introduces itself; paste a ticket from ../../shared/new_ticket.py
#        ./start.sh "<ticket>" start straight on a ticket
#        ./start.sh --connect  prepare session credentials and use /mcp to reconnect before pasting a ticket
#
# The model: Claude Haiku 4.5 on Amazon Bedrock, in GREENLIGHT_DEMO_PROFILE's account and the
# Region setup saved, which needs access to the model there. For the Anthropic API instead, set
# HELPDESK_AGENT_MODEL=claude-haiku-4-5 and sign Claude Code in.
set -euo pipefail
cd "$(dirname "$0")"
: "${GREENLIGHT_DEMO_PROFILE:?set GREENLIGHT_DEMO_PROFILE to the AWS profile the sample was set up with}"
prefix="${GREENLIGHT_DEMO_PREFIX:-greenlightdemo}"
state=../demo-state.json; [ "$prefix" = greenlightdemo ] || state="../demo-state-$prefix.json"
[ -f "$state" ] || { echo "run ./demo.sh setup first" >&2; exit 1; }
# The sample's Python, which ./demo.sh setup makes with boto3; PYTHON names another.
python="${PYTHON:-$(cd ../.. && pwd)/.venv/bin/python}"
"$python" -c "import boto3" 2>/dev/null || {
  echo "$python can't import boto3: run ./demo.sh setup first, or set PYTHON to a Python with boto3" >&2
  exit 1
}
# The Region setup saved. As in common._region: a state file without one (set up before the
# Region was saved) uses GREENLIGHT_DEMO_REGION, and is refused without it; a saved Region and a
# different GREENLIGHT_DEMO_REGION are refused too.
saved_region=$("$python" -c 'import json, sys; print(json.load(open(sys.argv[1])).get("region") or "")' "$state")
if [ -n "$saved_region" ] && [ -n "${GREENLIGHT_DEMO_REGION:-}" ] && [ "$GREENLIGHT_DEMO_REGION" != "$saved_region" ]; then
  echo "this copy was set up in $saved_region, not $GREENLIGHT_DEMO_REGION: unset GREENLIGHT_DEMO_REGION" >&2
  exit 1
fi
if [ -z "$saved_region" ] && [ -z "${GREENLIGHT_DEMO_REGION:-}" ]; then
  echo "$(basename "$state") has no Region (this copy was set up before setup saved one): set GREENLIGHT_DEMO_REGION to the Region it was set up in, us-east-1 if you chose none" >&2
  exit 1
fi
saved_region="${saved_region:-$GREENLIGHT_DEMO_REGION}"

model="${HELPDESK_AGENT_MODEL:-global.anthropic.claude-haiku-4-5-20251001-v1:0}"
case "$model" in
*anthropic.*) # a Bedrock model ID: Claude Code calls Bedrock with the sample's profile
  export CLAUDE_CODE_USE_BEDROCK=1 AWS_PROFILE="$GREENLIGHT_DEMO_PROFILE"
  export AWS_REGION="$saved_region"
  ;;
*) unset CLAUDE_CODE_USE_BEDROCK ;;
esac

mcp_config=$(printf '{"mcpServers": {"helpdesk-agent": {"type": "stdio", "command": "%s", "args": ["%s"]}}}' \
  "$python" "$PWD/mcp_proxy.py")
flags=(
  --strict-mcp-config --mcp-config "$mcp_config"
  --tools ""
  --allowedTools "mcp__helpdesk-agent__*"
  --system-prompt-file ../../shared/agent/system_prompt.md
  --model "$model"
)
if [[ ${1:-} == --connect ]]; then
  [[ $# == 1 ]] || { echo "usage: $0 --connect (paste the ticket after connecting)" >&2; exit 2; }
  # The credential broker and MCP proxy must share this Claude session. Reconnecting
  # the server starts a new policy session, so do this before working the ticket.
  exec claude "${flags[@]}" "Prepare the helpdesk-agent connection only; do not work a ticket or call a help desk tool.
The AWS profile is $GREENLIGHT_DEMO_PROFILE, the Region is $saved_region, and the gateway is $prefix-helpdesk-gateway.
Ask the operator to check helpdesk-agent in /mcp. If it already shows nine tools, the connection is ready.
If credentials are missing in this session and a managed credential broker is available, confirm the profile, account, role and scope with the operator before requesting temporary credentials for that same profile. Scope the request to invoking this sample gateway and reading policy descriptions on its policy engine.
After credentials are available, ask the operator to reconnect helpdesk-agent in /mcp in this same session and check the live tool list before pasting a ticket. If it still fails, report the connection error; never guess a tool name."
fi
flags+=(--disable-slash-commands)
if [ "$#" -eq 0 ]; then
  exec claude "${flags[@]}" "Introduce yourself: who you are, what you do, and the tools you have."
fi
exec claude "${flags[@]}" "$@"
