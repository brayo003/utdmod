#!/usr/bin/env python3
"""Shared helpers for Phase 7 auxiliary disposable-server checks (port 25596)."""
import json
import shutil
import subprocess
import sys
import time
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "analysis/AWE_LIVE_VALIDATION/runtime"))
from rcon import Rcon

AUX = Path("/tmp/utd-marl-phase7-aux")
RESULTS = REPO / "simulation_lab/marl_phase7_live/results"
PASSWORD = "phase7-disposable-2026"


def prepare(world, taskd, skeleton, policy="phase2", xmx="768M"):
    reply = subprocess.run(
        ["bash", str(REPO / "simulation_lab/marl_phase7_live/prepare_aux_server.sh"),
         world, str(taskd).lower(), str(skeleton).lower(), policy, xmx],
        check=True, capture_output=True, text=True)
    return reply.stdout


def start_server(log_name):
    log = AUX / "logs" / f"{log_name}.log"
    process = subprocess.Popen(
        [str(AUX / "start_server.sh"), str(log)], cwd=AUX,
        stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        start_new_session=True)
    deadline = time.monotonic() + 180
    while time.monotonic() < deadline:
        if process.poll() is not None:
            tail = log.read_text(errors="replace")[-3000:] if log.exists() else ""
            raise RuntimeError(f"aux server exited {process.returncode}\n{tail}")
        if log.exists() and "Done (" in log.read_text(errors="replace"):
            try:
                rcon = Rcon("127.0.0.1", 25596, PASSWORD, timeout=30)
                return process, rcon
            except Exception:
                pass
        time.sleep(1)
    process.terminate()
    try:
        process.wait(timeout=15)
    except subprocess.TimeoutExpired:
        process.kill()
        process.wait(timeout=15)
    raise TimeoutError(f"aux server startup timed out; inspect {log}")


def stop_server(process, rcon, log_name, keep_log=True):
    try:
        rcon.cmd("stop")
    except Exception:
        pass
    try:
        process.wait(timeout=90)
    except subprocess.TimeoutExpired:
        process.terminate()
        process.wait(timeout=15)
    try:
        rcon.sock.close()
    except Exception:
        pass
    if keep_log:
        source = AUX / "logs" / f"{log_name}.log"
        if source.exists():
            dest = RESULTS / "aux_server_logs"
            dest.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source, dest / source.name)


def wait_ticks(rcon, count):
    def now():
        return int(rcon.cmd("time query gametime").strip().split()[-1])
    initial = now()
    deadline = time.monotonic() + max(30, count / 5)
    while time.monotonic() < deadline:
        if now() >= initial + count:
            return
        time.sleep(0.1)
    raise TimeoutError(f"server did not advance {count} ticks")


def save_json(name, data):
    RESULTS.mkdir(parents=True, exist_ok=True)
    path = RESULTS / name
    path.write_text(json.dumps(data, indent=2, sort_keys=True) + "\n")
    return path


def telemetry_events():
    path = AUX / "utd_logs/taskd/events.jsonl"
    if not path.exists():
        return []
    return [json.loads(line) for line in path.read_text().splitlines() if line.strip()]
