#!/usr/bin/env bash
# Usage: ./invoke.sh <privileged|standard> <action> [session-id]
#   action: probe | apt_install | docker_test | all | cleanup
# Without a session ID a new one is generated. Every session ID used is
# appended to .sessions so cleanup.sh can delete the sessions afterwards.
set -euo pipefail
cd "$(dirname "$0")"
source .state.env

MODE=${1:?privileged or standard}
ACTION=${2:-probe}
case "$MODE" in
  privileged) ARN=$PRIV_ARN ;;
  standard)   ARN=$STD_ARN ;;
  *) echo "mode must be privileged or standard" >&2; exit 2 ;;
esac
SID=${3:-$MODE-demo-$(cat /proc/sys/kernel/random/uuid)}
echo "$SID" >> .sessions

mkdir -p results
OUT="results/${MODE}_${ACTION}_$(date -u +%Y%m%dT%H%M%SZ).json"
printf '{"action":"%s"}' "$ACTION" > /tmp/privmode-payload.json
echo "runtime : ${ARN##*/}"
echo "session : $SID"
START=$(date +%s)
aws bedrock-agentcore invoke-agent-runtime --region "$REGION" \
  --cli-read-timeout 0 \
  --agent-runtime-arn "$ARN" --qualifier DEFAULT \
  --runtime-session-id "$SID" \
  --payload fileb:///tmp/privmode-payload.json \
  "$OUT" >/dev/null
echo "elapsed : $(( $(date +%s) - START ))s"
echo "output  : $OUT"
python3 -m json.tool --no-ensure-ascii "$OUT" | head -c 6000
echo
