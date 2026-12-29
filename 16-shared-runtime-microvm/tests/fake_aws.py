"""A fake `aws` command for testing shell scripts; nothing here talks to AWS.

FakeAws puts two small bash stubs, `aws` and `sleep`, first on PATH. They pass
their arguments to this process, where `handle()` of a subclass answers from an
in-memory model. `sleep` only moves the model's clock, so a script that waits 30
minutes finishes in seconds. Needs `jmespath` (installed with boto3) for --query.
"""

import json
import os
from pathlib import Path
import re
import socketserver
import subprocess
import tempfile
import threading
import unittest
from concurrent.futures import ThreadPoolExecutor

import jmespath

STUB = r"""#!/usr/bin/env bash
exec 3<>"/dev/tcp/127.0.0.1/$FAKE_AWS_PORT"
printf '%s\0' "${0##*/}" "$#" "$@" >&3
IFS= read -r -d '' rc <&3; IFS= read -r -d '' out <&3; IFS= read -r -d '' err <&3
printf '%s' "$out"; printf '%s' "$err" >&2
exit "$rc"
"""


class AwsError(Exception):
    def __init__(self, code, message="simulated"):
        super().__init__(code)
        self.code, self.message = code, message


class ParallelSuite(unittest.TestSuite):
    """Runs its tests in eight threads; each one mostly waits for its own script."""

    def run(self, result, debug=False):
        tests = list(self)
        with ThreadPoolExecutor(8) as pool:
            list(pool.map(lambda t: t.run(result), tests))
        return result


def as_text(value):
    """What the AWS CLI prints for --output text (scalars, lists, lists of lists)."""
    if isinstance(value, list):
        if any(isinstance(v, list) for v in value):
            return "".join(as_text(v) for v in value)
        return (
            "\t".join("None" if v is None else str(v) for v in value) + "\n"
            if value
            else ""
        )
    return f"{value}\n"


class FakeAws:
    account = "111122223333"

    def __init__(self):
        self.now = 0  # simulated seconds
        self.calls = []  # ["ec2 delete-vpc --vpc-id ...", ...]
        self.faults = []  # [regex on the call, error code, how many times or None for always]
        self.problems = []  # calls the model does not know: a bug in the script or in the model
        self.lock = threading.Lock()

    # ---- to be implemented by the model
    def handle(self, op, opt):
        """op is "service operation"; opt maps --options to a value or list ("_": other words). Returns the response."""
        raise NotImplementedError

    # ---- plumbing
    def fail(self, pattern, code, times=None):
        self.faults.append([pattern, code, times])

    def run_aws(self, argv):
        call = " ".join(argv)
        self.calls.append(call)
        op, opt, key = " ".join(argv[:2]), {}, None
        for word in argv[2:]:
            if word.startswith("--"):
                key = word
                opt[key] = True
            elif key is not None:
                old = opt[key]
                opt[key] = (
                    word
                    if old is True
                    else ([old] if isinstance(old, str) else old) + [word]
                )
            elif op.endswith(" wait"):
                op += " " + word
            else:
                opt.setdefault("_", []).append(word)
        try:
            for fault in self.faults:
                if re.search(fault[0], call) and fault[2] != 0:
                    if fault[2]:
                        fault[2] -= 1
                    raise AwsError(fault[1])
            body = self.handle(op, opt)
        except AwsError as e:
            name = "".join(w.capitalize() for w in argv[1].split("-"))
            return (
                254,
                "",
                f"\nAn error occurred ({e.code}) when calling the {name} operation: {e.message}\n",
            )
        except Exception as e:  # noqa: BLE001 - reported by the test through self.problems
            self.problems.append(f"{call}: {type(e).__name__} {e}")
            return 252, "", f"fake aws cannot answer: {call}\n"
        if body is None:
            return 0, "", ""
        if "--query" in opt:
            body = jmespath.search(opt["--query"], body)
        return (
            0,
            as_text(body)
            if opt.get("--output") == "text"
            else json.dumps(body, indent=1) + "\n",
            "",
        )

    def answer(self, name, argv):
        with self.lock:
            if name == "sleep":
                self.now += float(argv[0])
                return 0, "", ""
            return self.run_aws(argv)

    def run(self, script, *, env=None, cwd=None, timeout=60):
        """Run a script against the model; returns (exit code, stdout + stderr)."""
        fake = self

        class Handler(socketserver.StreamRequestHandler):
            def word(self):
                data = bytearray()
                while (c := self.rfile.read(1)) not in (b"\0", b""):
                    data += c
                return data.decode()

            def handle(self):
                name = self.word()
                argv = [self.word() for _ in range(int(self.word()))]
                rc, out, err = fake.answer(name, argv)
                self.wfile.write(f"{rc}\0{out}\0{err}\0".encode())

        server = socketserver.ThreadingTCPServer(("127.0.0.1", 0), Handler)
        server.daemon_threads = True
        with tempfile.TemporaryDirectory() as tmp, server:
            for name in ("aws", "sleep"):
                stub = Path(tmp, name)
                stub.write_text(STUB)
                stub.chmod(0o755)
            threading.Thread(
                target=server.serve_forever, kwargs={"poll_interval": 0.02}, daemon=True
            ).start()
            try:
                done = subprocess.run(
                    ["bash", str(script)],
                    cwd=cwd,
                    timeout=timeout,
                    text=True,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.STDOUT,
                    env={
                        "PATH": f"{tmp}:{os.environ['PATH']}",
                        "HOME": tmp,
                        "FAKE_AWS_PORT": str(server.server_address[1]),
                        **(env or {}),
                    },
                )
            finally:
                server.shutdown()
        return done.returncode, done.stdout

    def deletes(self):
        """The calls that change something."""
        return [
            c
            for c in self.calls
            if re.match(
                r"\S+ (delete|release|detach|deregister|remove|revoke|batch-delete|update|put|create)|s3 rb",
                c,
            )
        ]
