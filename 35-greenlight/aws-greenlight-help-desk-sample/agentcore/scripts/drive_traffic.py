#!/usr/bin/env python3
"""Drive HelpDeskAgent tickets through the gateway: one ticket per policy session.

  compliant  (default) the recorded week AWS Greenlight learns from: 105 tickets that
             follow the runbooks, except three grants without the manager's approval.
             Two habits hold in every ticket and appear in no runbook:
               update_incident before close_incident and before approve_change
  violating  held out; each ticket breaks one policy. Run it after enforcing, never
             inside the learning window, to see which calls are denied.

A compliant run first waits until the gateway's log delivery is delivering (a new
delivery takes a few seconds to start, and a week begun before then loses its
first tickets), then clears the gateway's application logs, so the learning
window holds only the recorded week. It ends when the logs hold every ticket.
Sessions run one at a time: the gateway logs drop duplicate records within a second.

  python3 drive_traffic.py                       # about 10 minutes, then waits for logs
  python3 drive_traffic.py --tickets 30          # a short week: about 3 minutes
  python3 drive_traffic.py --population violating
"""

import argparse
import json
import os
import random
import sys
import time
from collections import Counter
from datetime import UTC, datetime

import common
import tickets
from gateway_client import POLICY_DENIED, Gateway, GatewayError
from reset import clear_logs

TRAFFIC_DIR = common.TRAFFIC_DIR


def query_logs(start, end, query):
    """A Logs Insights query over the gateway's application logs between start and end
    (epoch seconds): its rows, each a dict of field to value."""
    logs = common.client("logs")
    query_id = logs.start_query(
        logGroupName=common.need("application_log_group"),
        startTime=int(start),
        endTime=int(end) + 60,
        queryString=query,
    )["queryId"]
    while True:
        response = logs.get_query_results(queryId=query_id)
        status = response["status"]
        if status == "Complete":
            return [
                {field["field"]: field["value"] for field in row}
                for row in response["results"]
            ]
        if status in ("Failed", "Cancelled", "Timeout", "Unknown"):
            # Not an answer: read as no rows, it would look like calls missing from the logs.
            sys.exit(
                f"the query of the gateway's application logs ended {status}: {query}"
            )
        time.sleep(2)


def count_log_events(start, end):
    """Application log events for the gateway between start and end (epoch seconds)."""
    rows = query_logs(start, end, "stats count(*) as events")
    return int(rows[0]["events"]) if rows else 0


def logged_traces(start, end, trace_ids):
    """Which of these traces (one per ticket, or per probe) the logs hold."""
    rows = query_logs(start, end, "stats count(*) as events by trace_id | limit 10000")
    return {row.get("trace_id") for row in rows} & set(trace_ids)


def wait_for_delivery(timeout_seconds=900):
    """Until the gateway's log delivery is delivering: a lookup through the gateway every
    round, until one of them is in the logs. A delivery setup just created can take from
    seconds to several minutes to start, and drops the calls made before it does, so each
    round makes a new one."""
    started_at = time.time() - 1
    deadline = started_at + timeout_seconds
    probes = set()
    while True:
        probe = Gateway()
        try:
            probe.call("lookup_employee", {"user_name": "mary.major"})
            probes.add(probe.trace_id)
        except (GatewayError, OSError) as error:
            # the gateway's answer or the network, not this code: try again next round
            print(f"  a lookup to check the log delivery failed: {error}")
        time.sleep(15)
        if logged_traces(started_at, time.time(), probes):
            return
        if time.time() > deadline:
            sys.exit(
                f"the gateway's application logs still hold no call after {timeout_seconds // 60}"
                " minutes: its log delivery isn't delivering. Run ./demo.sh setup again later"
            )
        print("  waiting for the gateway's log delivery to start")


# Each call logs at least its request and its policy decision.
EVENTS_PER_CALL = 2


def wait_for_logs(
    start, end, sessions, expected_calls, output_dir, timeout_seconds=600
):
    """Until the logs hold every call: every ticket's trace, enough events, and no more
    arriving. Exits 1 when a ticket's calls never arrive: the week would be missing them.
    Any other way out (a log query that fails, Ctrl-C) leaves the week unchecked too, so each
    renames the run folder <run>-incomplete: setup then no longer takes it for a recorded
    week and keeps it."""
    traces = {session["trace_id"] for session in sessions}
    deadline = time.time() + timeout_seconds
    previous = None
    try:
        while True:
            events = count_log_events(start, end)
            found = logged_traces(start, end, traces)
            print(
                f"  application log events: {events} (calls made: {expected_calls}),"
                f" tickets logged: {len(found)} of {len(traces)}"
            )
            settled = (
                events == previous
                and events >= EVENTS_PER_CALL * expected_calls
                and found == traces
            )
            if settled:
                return events
            if time.time() > deadline:
                sys.exit(
                    f"{len(traces - found)} of the week's {len(traces)} tickets never reached"
                    " the gateway's logs, so AWS Greenlight would learn from part of a week:"
                    " run ./demo.sh setup --week short to record it again"
                )
            previous = events
            time.sleep(30)
    except BaseException:
        os.rename(output_dir, f"{output_dir}-incomplete")
        raise


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--population", choices=["compliant", "violating"], default="compliant"
    )
    parser.add_argument("--seed", type=int, default=None)
    parser.add_argument(
        "--no-wait", action="store_true", help="skip waiting for the gateway logs"
    )
    parser.add_argument(
        "--keep-logs",
        action="store_true",
        help="don't clear the gateway logs before a compliant run",
    )
    parser.add_argument(
        "--tickets",
        type=int,
        metavar="N",
        help=f"a shorter recorded week of about N tickets, such as {tickets.SHORT_WEEK}, "
        f"each kind keeping its share, and enough of each to learn its habits "
        f"(default: all {tickets.PILOT_WEEK})",
    )
    arguments = parser.parse_args()
    if arguments.tickets is not None and (
        arguments.population != "compliant" or arguments.tickets < tickets.SHORTEST_WEEK
    ):
        parser.error(
            f"--tickets is for the recorded week, at least {tickets.SHORTEST_WEEK} tickets"
        )

    seed = arguments.seed if arguments.seed is not None else random.randrange(1_000_000)
    rng = random.Random(seed)
    rotations = tickets.rotations(rng)
    plan, think_seconds = tickets.plan(arguments.population, rng, arguments.tickets)
    if arguments.population == "compliant" and not arguments.keep_logs:
        wait_for_delivery()
        clear_logs()
    print(f"{arguments.population}: {len(plan)} tickets (seed {seed})")

    started_at = time.time()
    sessions = []
    for number, scenario in enumerate(plan, start=1):
        ticket = tickets.Ticket(
            random.Random(rng.random()), rotations, think_seconds, Gateway()
        )
        scenario(ticket)
        denied = [
            call["tool"] for call in ticket.calls if call["status"] == POLICY_DENIED
        ]
        sessions.append(
            {
                "session_id": ticket.transport.session_id,
                "trace_id": ticket.transport.trace_id,
                "scenario": scenario.__name__,
                "ticket": ticket.number,
                "calls": ticket.calls,
            }
        )
        if arguments.population == "violating":
            outcome = f"DENIED {', '.join(denied)}" if denied else "allowed"
            print(
                f"  {scenario.__name__:40s} {tickets.VIOLATING[scenario]:30s} {outcome}"
            )
        elif number % 15 == 0 or number == len(plan):
            print(f"  {number}/{len(plan)} tickets")
    ended_at = time.time()

    # traffic/ is shared by every copy of the sample (GREENLIGHT_DEMO_PREFIX), so a second copy's name
    # carries its prefix: two copies driving traffic at once never make the same folder.
    run_id = f"{datetime.now(UTC).strftime('%Y%m%dT%H%M%SZ')}{common.RUN_COPY}-{arguments.population}"
    output_dir = os.path.join(TRAFFIC_DIR, run_id)
    os.makedirs(output_dir)
    with open(os.path.join(output_dir, "sessions.jsonl"), "w") as handle:
        handle.writelines(json.dumps(session) + "\n" for session in sessions)
    calls = [call for session in sessions for call in session["calls"]]
    summary = {
        "population": arguments.population,
        "seed": seed,
        "window_utc": [
            datetime.fromtimestamp(moment, UTC).strftime("%Y-%m-%d %H:%M:%S")
            for moment in (started_at, ended_at)
        ],
        "tickets": len(sessions),
        "tool_calls": len(calls),
        "calls_by_status": dict(
            Counter(str(call["status"]) for call in calls).most_common()
        ),
    }
    with open(os.path.join(output_dir, "run.json"), "w") as handle:
        json.dump(summary, handle, indent=2)
    print(json.dumps(summary, indent=2))

    if not arguments.no_wait and arguments.population == "compliant":
        print("Waiting for the gateway logs")
        wait_for_logs(started_at, ended_at, sessions, len(calls), output_dir)
    print(f"Output: {os.path.normpath(output_dir)}")


if __name__ == "__main__":
    sys.exit(main())
