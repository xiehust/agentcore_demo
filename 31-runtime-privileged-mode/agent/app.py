"""AgentCore Runtime agent that shows what privileged mode allows.

Payload {"action": ...}:
  probe        identity, capabilities, seccomp, devices of the agent container
  apt_install  install a system package (sqlite3) with apt-get
  docker_test  start dockerd, run Postgres + Redis containers, run pytest
               integration tests against them
  all          probe + apt_install + docker_test

Every step returns its real stdout/stderr and exit code, so the same image
can run in a STANDARD runtime and show where it fails.
"""

from __future__ import annotations

import os
import shutil
import subprocess
import time
from pathlib import Path

from bedrock_agentcore.runtime import BedrockAgentCoreApp

app = BedrockAgentCoreApp()

DATA_ROOT = Path(os.environ.get("DOCKER_DATA_ROOT", "/mnt/containers/docker"))
PG_IMAGE = os.environ.get("PG_IMAGE", "public.ecr.aws/docker/library/postgres:16-alpine")
REDIS_IMAGE = os.environ.get("REDIS_IMAGE", "public.ecr.aws/docker/library/redis:7-alpine")
TESTS_DIR = Path(__file__).resolve().parent / "tests"


def run(cmd: str, timeout: int = 300) -> dict:
    t0 = time.time()
    try:
        p = subprocess.run(
            cmd, shell=True, capture_output=True, text=True, timeout=timeout
        )
        out, rc = (p.stdout + p.stderr).strip(), p.returncode
    except subprocess.TimeoutExpired as exc:
        out, rc = f"timeout after {timeout}s: {exc}", -1
    return {"cmd": cmd, "rc": rc, "secs": round(time.time() - t0, 1), "out": out[-3000:]}


def probe() -> dict:
    status = Path("/proc/self/status").read_text()
    fields = {
        k: v.strip()
        for k, v in (line.split(":", 1) for line in status.splitlines() if ":" in line)
        if k in ("Uid", "CapEff", "CapBnd", "Seccomp", "NoNewPrivs")
    }
    return {
        "id": run("id")["out"],
        "uid_map": Path("/proc/self/uid_map").read_text().strip(),
        "proc_status": fields,
        "capsh": run("capsh --decode=" + fields.get("CapEff", "0"))["out"],
        "dev_count": len(os.listdir("/dev")),
        "kvm": os.path.exists("/dev/kvm"),
        "mnt_containers": run("df -h /mnt/containers")["out"],
    }


def apt_install() -> dict:
    return {
        "install": run(
            "apt-get update -qq && DEBIAN_FRONTEND=noninteractive "
            "apt-get install -y -qq --no-install-recommends sqlite3", timeout=600
        ),
        "verify": run("sqlite3 --version"),
    }


def start_dockerd() -> list[dict]:
    steps = []
    if run("docker info")["rc"] == 0:
        return [{"cmd": "dockerd", "rc": 0, "out": "already running"}]
    # shortcut: dockerd runs without its own bridge/iptables and test
    # containers use --network host (the agent's own network namespace);
    # switch to the default bridge if containers need network isolation.
    DATA_ROOT.mkdir(parents=True, exist_ok=True)
    subprocess.Popen(
        f"dockerd --data-root {DATA_ROOT} --iptables=false --bridge=none "
        "> /tmp/dockerd.log 2>&1",
        shell=True,
    )
    for _ in range(60):
        time.sleep(1)
        if run("docker info")["rc"] == 0:
            steps.append(run("docker version --format '{{.Server.Version}}'"))
            steps.append(run("docker info --format '{{.Driver}} {{.DockerRootDir}} cgroup={{.CgroupVersion}}'"))
            return steps
    steps.append({"cmd": "dockerd", "rc": 1, "out": run("tail -n 30 /tmp/dockerd.log")["out"]})
    return steps


def docker_test() -> dict:
    result: dict = {"dockerd": start_dockerd()}
    if result["dockerd"][-1]["rc"] != 0:
        return result
    result["containers"] = [
        run(f"docker pull -q {PG_IMAGE}", timeout=600),
        run(f"docker pull -q {REDIS_IMAGE}", timeout=600),
        run("docker rm -f it-postgres it-redis"),
        run(
            "docker run -d --name it-postgres --network host "
            f"-e POSTGRES_PASSWORD=test -e POSTGRES_DB=app {PG_IMAGE}"
        ),
        run(f"docker run -d --name it-redis --network host {REDIS_IMAGE}"),
    ]
    result["wait"] = [
        run("for i in $(seq 60); do docker exec it-postgres pg_isready -U postgres "
            "-h 127.0.0.1 && exit 0; sleep 1; done; exit 1", timeout=90),
        run("for i in $(seq 30); do docker exec it-redis redis-cli ping && exit 0; "
            "sleep 1; done; exit 1", timeout=60),
    ]
    result["ps"] = run("docker ps --format '{{.Names}}  {{.Image}}  {{.Status}}'")
    result["pytest"] = run(f"python -m pytest -v -p no:cacheprovider {TESTS_DIR}", timeout=300)
    return result


@app.entrypoint
def invoke(payload, context=None):
    action = (payload or {}).get("action", "probe")
    out: dict = {"action": action, "hostname": os.uname().nodename}
    if action in ("probe", "all"):
        out["probe"] = probe()
    if action in ("apt_install", "all"):
        out["apt_install"] = apt_install()
    if action in ("docker_test", "all"):
        out["docker_test"] = docker_test()
    if action == "cleanup":
        out["cleanup"] = run("docker rm -f it-postgres it-redis")
    out["dockerd_found"] = shutil.which("dockerd") is not None
    return out


if __name__ == "__main__":
    app.run()
