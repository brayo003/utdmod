#!/usr/bin/env python3
"""Shared helpers for Phase 7 live dedicated-server/client validation."""
import hashlib
import json
import os
import shutil
import signal
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from zipfile import ZipFile

REPO = Path(__file__).resolve().parents[2]
RUNTIME = REPO / "analysis/AWE_LIVE_VALIDATION/runtime"
SERVER = RUNTIME / "server"
CLIENT_DIR = RUNTIME / "client_utd"
RESULTS = REPO / "simulation_lab/marl_phase7_live/results"
LIVE = RESULTS / "live"
LIVE.mkdir(parents=True, exist_ok=True)
ARTIFACT = REPO / "build/libs/utdmod-1.4.0-road-ecology.jar"
sys.path.insert(0, str(RUNTIME))
from rcon import Rcon  # noqa: E402

RCON_HOST = "127.0.0.1"
RCON_PORT = 25575
RCON_PASSWORD = "awelive"
SERVER_JAR_NAME = "utdmod-1.4.0-road-ecology.jar"
BACKUP_SUFFIX = ".bak-pre-phase7-20261231"


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as stream:
        for chunk in iter(lambda: stream.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def backup_runtime():
    record = {"timestamp_utc": datetime.now(timezone.utc).isoformat(), "files": []}
    for path in [SERVER / "mods" / SERVER_JAR_NAME,
                 CLIENT_DIR / "mods" / SERVER_JAR_NAME,
                 SERVER / "server.properties"]:
        bak = path.with_name(path.name + BACKUP_SUFFIX)
        entry = {"path": str(path), "sha256_before": sha256(path)}
        if not bak.exists():
            shutil.copy2(path, bak)
            entry["backup_created"] = str(bak)
            entry["backup_sha256"] = sha256(bak)
        else:
            entry["backup_existing"] = str(bak)
            entry["backup_sha256"] = sha256(bak)
        record["files"].append(entry)
    # Preserve existing worlds/players listing for the record.
    record["world_dirs_before"] = sorted(
        p.name for p in SERVER.glob("world*") if p.is_dir())
    (LIVE / "phase7_live_runtime_backup.json").write_text(
        json.dumps(record, indent=2, sort_keys=True) + "\n")
    return record


def deploy_client_artifact():
    dest = CLIENT_DIR / "mods" / SERVER_JAR_NAME
    shutil.copy2(ARTIFACT, dest)
    return sha256(dest)


def prepare_server_mod(taskd, skeleton, policy="phase2", experiment="phase7-live",
                       seed="4105", placement="correct"):
    """Copy artifact to runtime server mods and overlay only the explicit MARL keys."""
    dest = SERVER / "mods" / SERVER_JAR_NAME
    tmp_dir = Path("/tmp/utd-phase7-live-config")
    tmp_dir.mkdir(parents=True, exist_ok=True)
    cfg = tmp_dir / "utd-mod-config.properties"
    settings = {
        "marl_taskd_enabled": str(taskd).lower(),
        "marl_taskd_experiment_id": experiment,
        "marl_taskd_producer_role": "PRODUCER",
        "marl_taskd_receiver_role": "DECIDER",
        "marl_taskd_relay_placement": placement,
        "marl_taskd_policy_seed": seed,
        "marl_taskd_telemetry_enabled": "true",
        "marl_taskd_task_activation_enabled": str(taskd).lower(),
        "marl_skeleton_controller_enabled": str(skeleton).lower(),
        "marl_skeleton_policy_mode": policy,
        "marl_skeleton_decision_cooldown_ticks": "5",
        "marl_skeleton_max_entities_per_chunk": "8",
    }
    with ZipFile(ARTIFACT) as archive:
        lines = archive.read("utd-mod-config.properties").decode("utf-8").splitlines()
    for key, value in settings.items():
        matching = [i for i, line in enumerate(lines) if line.startswith(key + "=")]
        if matching:
            lines[matching[-1]] = f"{key}={value}"
            for index in reversed(matching[:-1]):
                del lines[index]
        else:
            lines.append(f"{key}={value}")
    cfg.write_text("\n".join(lines) + "\n")
    shutil.copy2(ARTIFACT, dest)
    subprocess.run(["jar", "--update", "--file", str(dest), "-C", str(tmp_dir),
                    "utd-mod-config.properties"], check=True, capture_output=True, text=True)
    deployed = sha256(dest)
    info = {
        "base_artifact": str(ARTIFACT), "base_artifact_sha256": sha256(ARTIFACT),
        "deployed_server_jar": str(dest), "deployed_server_jar_sha256": deployed,
        "overlay_config": settings,
        "overlay_config_file_sha256": sha256(cfg),
    }
    (LIVE / "phase7_live_deployed_server_mod.json").write_text(
        json.dumps(info, indent=2, sort_keys=True) + "\n")
    return info


def set_world(level_name, seed="20261205", client_keep=False):
    props = SERVER / "server.properties"
    lines = props.read_text().splitlines()
    changed = {"level-name": level_name, "level-seed": seed}
    for i, line in enumerate(lines):
        for key, value in changed.items():
            if line.startswith(key + "="):
                lines[i] = f"{key}={value}"
    props.write_text("\n".join(lines) + "\n")
    return {k: v for k, v in changed.items()}


def start_live_server(log_name, timeout=240):
    log = LIVE / f"{log_name}.log"
    env = os.environ.copy()
    env["UTD_XMX"] = "1G"
    process = subprocess.Popen(
        [str(SERVER / "start_server.sh"), str(log)], cwd=SERVER, env=env,
        stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL, start_new_session=True)
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if process.poll() is not None:
            tail = log.read_text(errors="replace")[-4000:] if log.exists() else ""
            raise RuntimeError(f"live server exited {process.returncode}\n{tail}")
        if log.exists() and "Done (" in log.read_text(errors="replace"):
            try:
                rcon = Rcon(RCON_HOST, RCON_PORT, RCON_PASSWORD, timeout=30)
                return process, rcon, log
            except Exception:
                pass
        time.sleep(1)
    terminate_process_tree(process)
    raise TimeoutError(f"live server startup timed out; inspect {log}")


def terminate_process_tree(process, sig=signal.SIGTERM, timeout=20):
    try:
        os.killpg(os.getpgid(process.pid), sig)
    except ProcessLookupError:
        return
    try:
        process.wait(timeout=timeout)
    except subprocess.TimeoutExpired:
        try:
            os.killpg(os.getpgid(process.pid), signal.SIGKILL)
        except ProcessLookupError:
            pass
        process.wait(timeout=timeout)


def stop_live_server(process, rcon, log):
    try:
        rcon.cmd("save-all flush")
    except Exception:
        pass
    try:
        rcon.cmd("stop")
    except Exception:
        pass
    try:
        process.wait(timeout=120)
    except subprocess.TimeoutExpired:
        terminate_process_tree(process, signal.SIGTERM, timeout=30)
    try:
        rcon.sock.close()
    except Exception:
        pass
    return log


def launch_client(log_name, timeout=240):
    log = LIVE / f"{log_name}.log"
    env = os.environ.copy()
    env.update({"DISPLAY": ":0", "UTD_SERVER": "localhost:25565", "UTD_USERNAME": "Dev"})
    stream = open(log, "w")
    process = subprocess.Popen(
        ["python3", str(RUNTIME / "launch_client_local.py")], cwd=RUNTIME,
        env=env, stdin=subprocess.DEVNULL, stdout=stream, stderr=subprocess.STDOUT,
        start_new_session=True)
    process._phase7_stream = stream  # keep fd referenced
    return process, log


def wait_client_join(process, log, rcon, timeout=240):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if process.poll() is not None:
            tail = log.read_text(errors="replace")[-3000:] if log.exists() else ""
            raise RuntimeError(f"client exited {process.returncode}\n{tail}")
        try:
            reply = rcon.cmd("list")
        except Exception:
            reply = ""
        text = log.read_text(errors="replace") if log.exists() else ""
        # The client log records "Connecting to localhost"; the server-side
        # "Dev joined the game" line is not mirrored into the client log. RCON
        # list is authoritative for an online player, so require both the
        # client connection line and Dev present in RCON list.
        connected = ("joined the game" in text or
                     ("Connecting to localhost" in text and
                      "Received config from the server" in text))
        if "Dev" in reply and connected:
            return {"list": reply, "log": str(log),
                    "client_connected_evidence": "Connecting to localhost",
                    "server_join_line": _server_join_line(log.name)}
        time.sleep(2)
    raise TimeoutError(f"client did not join; list={rcon.cmd('list')}; inspect {log}")


def close_client(process, log):
    terminate_process_tree(process, signal.SIGTERM, timeout=30)
    getattr(process, "_phase7_stream", None) and process._phase7_stream.close()


def _server_join_line(client_log_name):
    """Return the matching live server log's 'Dev joined the game' evidence."""
    prefix = client_log_name.split("_client")[0]
    server_log = LIVE / f"{prefix}_server.log"
    if not server_log.exists():
        return None
    matches = [line for line in server_log.read_text(errors="replace").splitlines()
               if "Dev joined the game" in line]
    return matches[-1] if matches else None


def focus_window_and_screenshot(screenshot_name):
    env = os.environ.copy()
    env["DISPLAY"] = ":0"
    ids = subprocess.run(["xdotool", "search", "--name", "Minecraft"], env=env,
                         capture_output=True, text=True).stdout.split()
    chosen = None
    geometry = []
    for wid in ids:
        out = subprocess.run(["xdotool", "getwindowgeometry", "--shell", wid],
                             env=env, capture_output=True, text=True).stdout
        vals = dict(line.split("=", 1) for line in out.strip().splitlines() if "=" in line)
        geometry.append({"id": wid, **vals})
        if vals.get("WIDTH") == "854" and vals.get("HEIGHT") == "480":
            chosen = vals
    if chosen is None:
        raise RuntimeError(f"no 854x480 Minecraft window found: {geometry}")
    wid = chosen["ID"] if "ID" in chosen else None
    # id key is lowercase id in geometry list
    wid = next(item["id"] for item in geometry
               if item.get("WIDTH") == "854" and item.get("HEIGHT") == "480")
    subprocess.run(["xdotool", "windowactivate", wid], env=env, check=False)
    subprocess.run(["xdotool", "windowraise", wid], env=env, check=False)
    x = int(chosen["X"]) + int(chosen["WIDTH"]) // 2
    y = int(chosen["Y"]) + int(chosen["HEIGHT"]) // 2
    subprocess.run(["xdotool", "mousemove", str(x), str(y), "click", "1"], env=env, check=False)
    time.sleep(0.5)
    path = LIVE / screenshot_name
    subprocess.run(["import", "-window", "root", str(path)], env=env, check=True)
    return {"window": wid, "geometry": chosen, "screenshot": str(path),
            "windows_seen": geometry}


MANDATORY_SETUP = [
    "time set day",
    "gamerule doDaylightCycle false",
    "effect give Dev minecraft:haste 999999 4 true",
    "effect give Dev minecraft:resistance 999999 2 true",
    "effect give Dev minecraft:regeneration 999999 1 true",
    "effect give Dev minecraft:saturation 999999 1 true",
    "give Dev minecraft:netherite_axe 1",
    "give Dev minecraft:netherite_pickaxe 1",
    "give Dev minecraft:netherite_shovel 1",
    "give Dev minecraft:netherite_sword 1",
    "give Dev minecraft:cooked_beef 16",
    "give Dev minecraft:torch 64",
]


def apply_setup(rcon):
    replies = []
    for command in MANDATORY_SETUP:
        replies.append({"command": command, "reply": rcon.cmd(command)})
    return replies


def wait_ticks(rcon, count):
    def gametime():
        text = rcon.cmd("time query gametime")
        for token in text.split():
            if token.isdigit():
                return int(token)
        return None
    initial = gametime()
    deadline = time.monotonic() + max(20, count / 5 + 10)
    while time.monotonic() < deadline:
        current = gametime()
        if initial is not None and current is not None and current >= initial + count:
            return current
        time.sleep(0.1)
    raise TimeoutError("live server did not advance ticks")


def write_json(name, data):
    path = LIVE / name
    path.write_text(json.dumps(data, indent=2, sort_keys=True) + "\n")
    return path


def query_spawn_baseline(rcon, screenshot_name):
    data = {
        "position_reply": rcon.cmd("data get entity Dev Pos"),
        "dimension_reply": rcon.cmd("data get entity Dev Dimension"),
        "locate_plains": rcon.cmd("execute at Dev run locate biome minecraft:plains"),
        "locate_forest": rcon.cmd("execute at Dev run locate biome minecraft:forest"),
        "locate_savanna": rcon.cmd("execute at Dev run locate biome minecraft:savanna"),
        "locate_taiga": rcon.cmd("execute at Dev run locate biome minecraft:taiga"),
        "locate_meadow": rcon.cmd("execute at Dev run locate biome minecraft:meadow"),
        "locate_swamp": rcon.cmd("execute at Dev run locate biome minecraft:swamp"),
        "locate_desert": rcon.cmd("execute at Dev run locate biome minecraft:desert"),
        "daylight_cycle": rcon.cmd("gamerule doDaylightCycle"),
        "weather_cycle": rcon.cmd("gamerule doWeatherCycle"),
        "time_query": rcon.cmd("time query daytime"),
        "effects_reply": rcon.cmd("data get entity Dev active_effects"),
        "inventory_reply": rcon.cmd("data get entity Dev Inventory"),
        "screenshot": (focus_window_and_screenshot(screenshot_name)
                       if screenshot_name else None),
    }
    return data
