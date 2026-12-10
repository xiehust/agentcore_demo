#!/usr/bin/env bash
# The help desk sample: an agent behind an AgentCore gateway in your AWS account.
#
#   ./demo.sh setup [--week short|full|keep]   the gateway, its tools Lambda, and its policy engine;
#                                             a ticket checked end to end; a recorded week of tool
#                                             calls (short: 30 tickets, full: 105; keep: this
#                                             copy's last one, the default when it has one).
#                                             About 7 minutes, plus up to 15 the first time
#                                             while the gateway's log delivery starts
#   ./demo.sh reset [--clear-logs]            every policy off the engine, the two starting ones
#                                             back, fresh data; --clear-logs also clears the logs
#   ./demo.sh teardown [--yes]                delete what setup made in the account, asking first
#
# The AWS profile comes from --profile or GREENLIGHT_DEMO_PROFILE. The Region comes from --region
# or GREENLIGHT_DEMO_REGION at the first setup (us-east-1 if neither), and is saved for every
# later command.

set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
HELPDESK="$(dirname "$HERE")"
VENV="$HELPDESK/.venv"
BOTO3="boto3>=1.43.92"
SHORT_WEEK=30
export PATH="$HOME/.local/bin:$PATH"

step() { printf '\n[%s] %s\n' "$1" "$2"; }
ok() { printf '  ok  %s\n' "$*"; }
skip() { printf '  --  %s\n' "$*"; }
fail() {
  printf '  xx  %s\n' "$*" >&2
  exit 1
}
confirm() { # confirm <question>: yes with --yes; otherwise ask, no by default
  [[ $YES -eq 1 ]] && return 0
  local answer
  read -r -p "  ?   $1 (y/N) " answer || true
  [[ "$answer" == [yY]* ]]
}

state_file() { # this copy's state file, as scripts/common.py names it
  local prefix="${GREENLIGHT_DEMO_PREFIX:-greenlightdemo}"
  [[ "$prefix" == greenlightdemo ]] && echo demo-state.json || echo "demo-state-$prefix.json"
}

own_runs() { # what drive_traffic.py puts in this copy's traffic/ run names after the time: its prefix
  local prefix="${GREENLIGHT_DEMO_PREFIX:-greenlightdemo}"
  [[ "$prefix" == greenlightdemo ]] || printf -- '-%s' "$prefix"
}

profile() { # GREENLIGHT_DEMO_PROFILE, from --profile or the environment. The Region is the saved one
  [[ -n "${GREENLIGHT_DEMO_PROFILE:-}" ]] || fail "no AWS profile: pass --profile your-profile, or set GREENLIGHT_DEMO_PROFILE"
  export GREENLIGHT_DEMO_PROFILE
}

python() { # the help desk's Python with boto3, made the first time
  if [[ ! -x "$VENV/bin/python" ]] || ! "$VENV/bin/python" -c "import boto3" 2>/dev/null; then
    uv venv --quiet --python 3.12 "$VENV" && uv pip install --quiet --python "$VENV/bin/python" "$BOTO3" ||
      fail "couldn't make $VENV with boto3"
  fi
  "$VENV/bin/python" "$@"
}

setup() {
  local week=""
  while [[ $# -gt 0 ]]; do
    case "$1" in
    --week) week="$2" && shift ;;
    *) fail "setup doesn't take $1: see ./demo.sh --help" ;;
    esac
    shift
  done
  profile
  step 1/3 "The gateway, its tools, and its policy engine"
  python scripts/setup_all.py
  step 2/3 "A ticket end to end, and the starting deny"
  python scripts/verify.py
  step 3/3 "A recorded week of tool calls, for AWS Greenlight to learn from"
  if [[ -z "$week" ]]; then
    # Only a week this copy recorded: traffic/ is shared, and another copy's runs carry its prefix.
    compgen -G "traffic/*Z$(own_runs)-compliant" >/dev/null && week=keep || week=short
  fi
  case "$week" in
  short) python scripts/drive_traffic.py --tickets "$SHORT_WEEK" ;;
  full) python scripts/drive_traffic.py ;;
  keep) skip "kept the last recorded week" ;;
  *) fail "--week takes short, full, or keep" ;;
  esac
  # Last, where the README says to look: the getting started guide asks for it.
  printf '\n  gateway_id: %s\n' "$(python -c 'import json, sys; print(json.load(open(sys.argv[1]))["gateway_id"])' "$(state_file)")"
}

teardown() {
  profile
  # GREENLIGHT_DEMO_PREFIX tears down that copy: its own state file, as scripts/common.py names it.
  local prefix="${GREENLIGHT_DEMO_PREFIX:-greenlightdemo}" state
  state="$(state_file)"
  [[ -f "$state" ]] || {
    skip "nothing to tear down: setup hasn't run here"
    return 0
  }
  python scripts/teardown.py </dev/null | sed '/ with --confirm /d; /^$/d' # demo.sh asks instead
  # What setup and the runs wrote here, which teardown.py keeps. The folders are shared by every
  # copy, so a prefixed copy removes only its state file and its own runs in traffic/: teardown
  # deletes the log group they went to, so setting the copy up again records a new week.
  local local_files=("$state") path
  if [[ "$prefix" == greenlightdemo ]]; then
    for path in logs/ runbooks/ traffic/ .greenlight/; do
      [[ ! -e "$path" ]] || local_files+=("$path")
    done
  else
    for path in traffic/*Z-"$prefix"-compliant traffic/*Z-"$prefix"-violating; do
      [[ ! -e "$path" ]] || local_files+=("$path")
    done
  fi
  printf '  - in this folder: %s\n\n' "$(printf '%s, ' "${local_files[@]}" | sed 's/, $//')"
  if confirm "Delete these"; then
    if python scripts/teardown.py --confirm; then
      rm -rf "${local_files[@]}"
      ok "deleted the help desk sample"
      skip "kept $(basename "$HELPDESK")/.venv, the sample's Python: delete it when you're done with the sample"
    else
      fail "part of the sample is still in the account: fix what teardown names, then run ./demo.sh teardown again"
    fi
  else
    skip "kept the help desk sample"
  fi
}

cd "$HERE"
YES=0
verb="${1:-}"
[[ $# -eq 0 ]] || shift
arguments=()
while [[ $# -gt 0 ]]; do
  case "$1" in
  --yes) YES=1 ;;
  --profile) export GREENLIGHT_DEMO_PROFILE="$2" && shift ;;
  --region) export GREENLIGHT_DEMO_REGION="$2" && shift ;;
  *) arguments+=("$1") ;;
  esac
  shift
done
set -- ${arguments[@]+"${arguments[@]}"}
case "$verb" in
setup) setup "$@" ;;
start)
  [[ -f "$HELPDESK/console/console.py" ]] || fail "this copy has no console: run a ticket with agent/start.sh (see README.md)"
  profile && python -c "" && exec "$VENV/bin/python" "$HELPDESK/console/console.py" --target gateway "$@"
  ;;
stop) skip "nothing runs in the background: the console stops with Ctrl-C" ;;
reset) profile && python scripts/reset.py "$@" ;;
teardown) teardown ;;
-h | --help | "")
  # the comment block at the top, whatever its length
  awk 'NR > 1 && !/^#/ { exit } NR > 1 { sub(/^# ?/, ""); print }' "$HERE/demo.sh"
  if [[ -f "$HELPDESK/console/console.py" ]]; then
    echo "  ./demo.sh start [--port N]                the local console: http://localhost:8080 until Ctrl-C"
  fi
  ;;
*) fail "unknown command $verb: use setup, reset, or teardown" ;;
esac
