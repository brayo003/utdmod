#!/usr/bin/env python3
"""Phase 9F live mobile-skeleton validation harness (new disposable flat world).

Server/client runtime is repo-local Fabric 1.20.4. This script:
- records git/JAR/config inventories,
- deploys the same built JAR to server and client (preserving pre-Phase-9 backups),
- switches server.properties to a NEW Phase 9 world (preserving all Phase 8 worlds),
- runs a flat controlled-terrain arena with mobile skeletons,
- writes Phase 9 JSONL telemetry, logs, RCON transcript, screenshots and metadata.

It never deletes or modifies any Phase 8 world or evidence directory.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
import signal
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path("/home/lenovo/Git/new_world")
RUNTIME = ROOT / "analysis/AWE_LIVE_VALIDATION/runtime"
SERVER = RUNTIME / "server"
CLIENT_DIR = RUNTIME / "client_utd"
JAR_NAME = "utdmod-1.4.0-road-ecology.jar"
ARTIFACT = ROOT / "build/libs" / JAR_NAME
PHASE = ROOT / "simulation_lab/marl_phase9_emergent_substrate"
LIVE = PHASE / "live"
SESSIONS = LIVE / "sessions"
LOGS = PHASE / "logs"
RAW = PHASE / "raw_telemetry"
SCREENSHOTS = PHASE / "screenshots"
CONFIGS = PHASE / "configs"
ARTIFACTS = PHASE / "artifacts"
for d in (SESSIONS, LOGS, RAW, SCREENSHOTS, CONFIGS, ARTIFACTS):
    d.mkdir(parents=True, exist_ok=True)

sys.path.insert(0, str(RUNTIME))
from rcon import Rcon  # noqa: E402

DEFAULT_WORLD_NAME = "world_phase9_emergent_20270101"
DEFAULT_WORLD_SEED = "20270109"
WORLD_NAME = DEFAULT_WORLD_NAME
WORLD_SEED = DEFAULT_WORLD_SEED


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as stream:
        for chunk in iter(lambda: stream.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def now_utc() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def run(cmd, cwd=None, env=None, check=True):
    return subprocess.run(cmd, cwd=cwd, env=env, check=check,
                          capture_output=True, text=True)


def rcon_call(cmd: str, timeout: int = 30) -> str:
    last = None
    for _ in range(3):
        try:
            r = Rcon(timeout=timeout)
            try:
                return r.cmd(cmd)
            finally:
                try:
                    r.sock.close()
                except Exception:
                    pass
        except Exception as exc:
            last = exc
            time.sleep(1.0)
    raise RuntimeError(f"rcon failed for {cmd}: {last}")


def record_inventories() -> dict:
    inv = {
        "recorded_utc": now_utc(),
        "git_head": run(["git", "rev-parse", "HEAD"], cwd=ROOT).stdout.strip(),
        "git_branch": run(["git", "branch", "--show-current"], cwd=ROOT).stdout.strip(),
        "git_status_short": run(["git", "status", "--short"], cwd=ROOT).stdout,
        "built_jar": str(ARTIFACT),
        "built_jar_sha256": sha256(ARTIFACT),
        "server_jar_sha256_before": sha256(SERVER / "mods" / JAR_NAME),
        "client_jar_sha256_before": sha256(CLIENT_DIR / "mods" / JAR_NAME),
        "world_dirs_before": sorted(p.name for p in SERVER.glob("world*") if p.is_dir()),
        "server_properties_before": (SERVER / "server.properties").read_text(encoding="utf-8"),
        "server_properties_sha256_before": sha256(SERVER / "server.properties"),
    }
    (ARTIFACTS / "phase9_live_runtime_inventory.json").write_text(
        json.dumps(inv, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return inv


def deploy_jar():
    backup_records = []
    stamp = time.strftime("%Y%m%d_%H%M%S")
    for label, path in [
        ("server", SERVER / "mods" / JAR_NAME),
        ("client", CLIENT_DIR / "mods" / JAR_NAME),
    ]:
        bak = path.with_name(path.name + f".bak-pre-phase9-live-{stamp}")
        if not bak.exists():
            shutil.copy2(path, bak)
        backup_records.append({"side": label, "backup": str(bak),
                               "backup_sha256": sha256(bak)})
    server_hash = None
    client_hash = None
    shutil.copy2(ARTIFACT, SERVER / "mods" / JAR_NAME)
    server_hash = sha256(SERVER / "mods" / JAR_NAME)
    shutil.copy2(ARTIFACT, CLIENT_DIR / "mods" / JAR_NAME)
    client_hash = sha256(CLIENT_DIR / "mods" / JAR_NAME)
    if not (server_hash == client_hash == sha256(ARTIFACT)):
        raise RuntimeError("server/client/built jar hash mismatch")
    return {
        "built_jar_sha256": sha256(ARTIFACT),
        "server_jar_sha256": server_hash,
        "client_jar_sha256": client_hash,
        "all_equal": True,
        "backups": backup_records,
    }


def set_server_properties_for_phase9():
    props = SERVER / "server.properties"
    bak = props.with_name(props.name + ".bak-pre-phase9-" + time.strftime("%Y%m%d_%H%M%S"))
    if not bak.exists():
        shutil.copy2(props, bak)
    text = props.read_text(encoding="utf-8")
    replacements = {
        "level-name": WORLD_NAME,
        "level-seed": WORLD_SEED,
        "level-type": r"minecraft\:flat",
        "generator-settings": "{}",
        "spawn-monsters": "false",
        "difficulty": "easy",
    }
    lines = text.splitlines()
    for key, value in replacements.items():
        found = False
        for i, line in enumerate(lines):
            if line.startswith(key + "="):
                lines[i] = f"{key}={value}"
                found = True
        if not found:
            lines.append(f"{key}={value}")
    props.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return {"backup": str(bak), "backup_sha256": sha256(bak),
            "world": WORLD_NAME, "seed": WORLD_SEED,
            "level_type": r"minecraft\:flat",
            "sha256_after": sha256(props)}


def write_overlay(session: str, substrate_enabled: bool) -> tuple[Path, dict]:
    cfg_dir = SERVER / "config"
    cfg_dir.mkdir(parents=True, exist_ok=True)
    overlay = cfg_dir / "utd-mod-config.properties"
    telemetry_rel = f"logs/phase9_{session}_telemetry.jsonl"
    phase8_rel = f"logs/phase9_{session}_phase8_telemetry.jsonl"
    props = {
        "marl_skeleton_controller_enabled": "true",
        "marl_skeleton_policy_mode": "phase9",
        "marl_skeleton_decision_cooldown_ticks": "5",
        "marl_skeleton_max_entities_per_chunk": "8",
        "marl_skeleton_contribution_enabled": str(substrate_enabled).lower(),
        "marl_skeleton_contribution_ttl_ticks": "100",
        "marl_skeleton_contribution_decay_factor": "0.85",
        "marl_skeleton_contribution_impulse_scale": "0.5",
        "marl_skeleton_contribution_cooldown_ticks": "5",
        "marl_skeleton_contribution_propagation_enabled": "true",
        "marl_skeleton_contribution_propagation_hops": "1",
        "marl_skeleton_contribution_propagation_decay": "0.5",
        "marl_skeleton_coordination_enabled": "false",
        "marl_skeleton_coordination_salience_threshold": "0.2",
        "marl_phase9_ordinary_channels_enabled": "true",
        "marl_phase9_substrate_channels_enabled": "true",
        "marl_phase9_ledger_channels_enabled": "true",
        "marl_phase9_model_path": "",
        "marl_phase9_telemetry_enabled": "true",
        "marl_phase9_telemetry_file": telemetry_rel,
        "marl_phase9_execution_interval_ticks": "10",
        "marl_phase9_execution_grace_ticks": "20",
        "marl_phase9_task_enabled": "true",
        "marl_phase9_task_id": "phase9_collective_arena",
        "marl_phase9_task_zone_x": "24.0",
        "marl_phase9_task_zone_y": "64.0",
        "marl_phase9_task_zone_z": "24.0",
        "marl_phase9_task_zone_radius": "8.0",
        "marl_phase8_telemetry_enabled": "true",
        "marl_phase8_telemetry_file": phase8_rel,
        "mob_conditioning_enabled": "false",
        "causal_telemetry_enabled": "false",
        "semantic_telemetry_enabled": "false",
        "semantic_telemetry_persist": "false",
    }
    lines = [f"# Phase 9F disposable live overlay: {session}",
             f"# generated {now_utc()}"]
    lines += [f"{k}={v}" for k, v in props.items()]
    overlay.write_text("\n".join(lines) + "\n", encoding="utf-8")
    saved = SESSIONS / f"{session}_overlay.properties"
    saved.write_text(overlay.read_text(encoding="utf-8"), encoding="utf-8")
    meta = {
        "overlay_file": str(overlay), "saved_overlay": str(saved),
        "overlay_sha256": sha256(saved),
        "phase9_telemetry_rel": telemetry_rel,
        "phase8_telemetry_rel": phase8_rel,
        "properties": props,
    }
    (SESSIONS / f"{session}_config_metadata.json").write_text(
        json.dumps(meta, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return overlay, meta


def start_server(session: str, timeout: int = 300):
    server_log_rel = f"logs/phase9_{session}_server.log"
    server_log = SERVER / server_log_rel
    if server_log.exists():
        # Preserve old log by unique name if ever reusing a session name.
        server_log.rename(server_log.with_suffix(".prev.log"))
    env = os.environ.copy()
    env["UTD_XMX"] = "2G"
    proc = subprocess.Popen(["./start_server.sh", server_log_rel], cwd=str(SERVER),
                            env=env, stdin=subprocess.DEVNULL,
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                            preexec_fn=os.setsid)
    deadline = time.time() + timeout
    while time.time() < deadline:
        if proc.poll() is not None:
            tail = server_log.read_text(errors="replace")[-4000:] if server_log.exists() else ""
            raise RuntimeError(f"server exited early rc={proc.returncode}\n{tail}")
        if server_log.exists():
            text = server_log.read_text(errors="replace")
            if "Done (" in text:
                try:
                    rcon_call("list", timeout=5)
                    return proc, server_log
                except Exception:
                    pass
        time.sleep(1.0)
    raise TimeoutError("server did not become ready")


def stop_server(proc, server_log: Path):
    try:
        rcon_call("save-all flush", timeout=15)
    except Exception:
        pass
    try:
        rcon_call("stop", timeout=15)
    except Exception:
        pass
    try:
        proc.wait(timeout=120)
    except Exception:
        try:
            os.killpg(os.getpgid(proc.pid), signal.SIGTERM)
        except Exception:
            pass
        try:
            proc.wait(timeout=20)
        except Exception:
            try:
                os.killpg(os.getpgid(proc.pid), signal.SIGKILL)
            except Exception:
                pass


def launch_client(session: str, timeout: int = 240):
    out_path = SESSIONS / f"{session}_client_stdout.log"
    out = open(out_path, "w")
    env = os.environ.copy()
    env.update({"DISPLAY": ":0", "UTD_SERVER": "localhost:25565", "UTD_USERNAME": "Dev"})
    proc = subprocess.Popen([sys.executable, str(RUNTIME / "launch_client_local.py")],
                            cwd=str(RUNTIME), env=env, stdin=subprocess.DEVNULL,
                            stdout=out, stderr=subprocess.STDOUT,
                            preexec_fn=os.setsid)
    deadline = time.time() + timeout
    while time.time() < deadline:
        if proc.poll() is not None:
            raise RuntimeError(f"client exited early rc={proc.returncode}")
        try:
            reply = rcon_call("list", timeout=5)
        except Exception:
            reply = ""
        if "Dev" in reply:
            return proc, out, out_path
        time.sleep(2.0)
    raise TimeoutError("client did not join")


def stop_client(proc, out):
    try:
        if proc.poll() is None:
            os.killpg(os.getpgid(proc.pid), signal.SIGTERM)
            proc.wait(timeout=30)
    except Exception:
        try:
            os.killpg(os.getpgid(proc.pid), signal.SIGKILL)
        except Exception:
            pass
    try:
        out.close()
    except Exception:
        pass
    # Safety net against orphaned client processes from previous sessions.
    subprocess.run(["pkill", "-f", "net.fabricmc.loader.impl.launch.knot.KnotClient"],
                   check=False)


def run_cmds(session: str, commands: list[str], delay: float = 0.12):
    log_path = SESSIONS / f"{session}_rcon_commands.txt"
    with log_path.open("a", encoding="utf-8") as f:
        for cmd in commands:
            f.write(f">>> {cmd}\n")
            try:
                reply = rcon_call(cmd)
            except Exception as exc:
                reply = f"ERROR: {exc}"
            f.write(reply + "\n")
            time.sleep(delay)
    return log_path


def screenshot(session: str, label: str):
    try:
        env = os.environ.copy()
        env["DISPLAY"] = ":0"
        ids = subprocess.run(["xdotool", "search", "--name", "Minecraft"], env=env,
                             capture_output=True, text=True).stdout.split()
        chosen = None
        for wid in ids:
            geom = subprocess.run(["xdotool", "getwindowgeometry", "--shell", wid],
                                  env=env, capture_output=True, text=True).stdout
            vals = dict(line.split("=", 1) for line in geom.strip().splitlines()
                        if "=" in line)
            if vals.get("WIDTH") == "854" and vals.get("HEIGHT") == "480":
                chosen = wid
                break
        if chosen:
            subprocess.run(["xdotool", "windowactivate", chosen], env=env, check=False)
            subprocess.run(["xdotool", "windowraise", chosen], env=env, check=False)
        time.sleep(0.5)
        dest = SCREENSHOTS / f"{session}_{label}.png"
        subprocess.run(["import", "-window", "root", str(dest)], env=env, check=True)
        return str(dest)
    except Exception as exc:
        return f"SCREENSHOT_FAILED: {exc}"


def arena_setup_commands(noai: bool = True) -> list[str]:
    tag = "phase9-exp"
    cmds = [
        "gamerule doDaylightCycle false",
        "gamerule doMobSpawning false",
        "gamerule doWeatherCycle false",
        "gamerule doFireTick false",
        "gamerule keepInventory true",
        "gamerule doMobLoot false",
        "gamerule mobGriefing false",
        "time set noon",
        "weather clear",
        "difficulty easy",
        "gamemode survival Dev",
        "effect clear Dev",
        "attribute Dev minecraft:generic.max_health base set 100.0",
        "effect give Dev minecraft:resistance 999999 4 true",
        "effect give Dev minecraft:regeneration 999999 2 true",
        "effect give Dev minecraft:instant_health 999999 4 true",
        # Controlled flat stone arena with open air above.
        "fill -64 63 -64 31 63 127 minecraft:stone",
        "fill 32 63 -64 127 63 127 minecraft:stone",
        f"kill @e[tag={tag}]",
        "tp Dev 24.5 64 24.5 0 0",
        "effect give Dev minecraft:resistance 999999 4 true",
        "effect give Dev minecraft:regeneration 999999 2 true",
    ]
    # All four mobile skeletons and Dev are kept in chunk (1,1) so the
    # interpreted-chunk actuator processes every tagged entity.
    positions = [
        ("a", 20.5, 64.0, 24.5),
        ("b", 28.5, 64.0, 24.5),
        ("c", 24.5, 64.0, 20.5),
        ("d", 24.5, 64.0, 28.5),
    ]
    for label, x, y, z in positions:
        nbt = (f'{{Tags:["{tag}","{tag}-{label}"],PersistenceRequired:1b'
               + (",NoAI:1b}" if noai else "}"))
        cmds.append(f"summon minecraft:skeleton {x} {y} {z} {nbt}")
        cmds.append(
            f"item replace entity @e[tag={tag}-{label},limit=1] weapon.mainhand "
            "with minecraft:bow")
    return cmds


def query_entities(tag: str = "phase9-exp") -> str:
    return rcon_call(f"execute as @e[tag={tag}] run data get entity @s Pos")


def query_entity_uuids(tag: str = "phase9-exp") -> str:
    return rcon_call(f"execute as @e[tag={tag}] run data get entity @s UUID")


def parse_entity_uuid_list(raw: str) -> list[str]:
    """Parse Minecraft data-get UUID int-array output into canonical UUID strings."""
    uuids: list[str] = []
    for match in re.finditer(r"\[I;\s*([^\]]+)\]", raw):
        vals = []
        for token in match.group(1).split(","):
            token = token.strip()
            if token:
                vals.append(int(token) & 0xFFFFFFFF)
        if len(vals) == 4:
            hexstr = "".join(f"{v:08x}" for v in vals)
            uuids.append(f"{hexstr[0:8]}-{hexstr[8:12]}-{hexstr[12:16]}-"
                         f"{hexstr[16:20]}-{hexstr[20:32]}")
    return uuids


def setup_complete_marker(session: str) -> dict:
    wall_ms = int(time.time() * 1000)
    gametime = rcon_call("time query gametime")
    uuids_raw = query_entity_uuids()
    positions_raw = query_entities()
    marker = {
        "session": session,
        "world": WORLD_NAME,
        "world_seed": WORLD_SEED,
        "setup_complete_utc": now_utc(),
        "setup_complete_wall_time_ms": wall_ms,
        "gametime_reply": gametime,
        "entity_uuids_reply": uuids_raw,
        "entity_uuids_parsed": parse_entity_uuid_list(uuids_raw),
        "entity_positions_reply": positions_raw,
    }
    (SESSIONS / f"{session}_setup_marker.json").write_text(
        json.dumps(marker, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return marker


def collect_session(session: str, server_log: Path, client_out_path: Path,
                    meta: dict, extra: dict):
    copied = {}
    for label, src in [
        ("phase9_telemetry", SERVER / meta["phase9_telemetry_rel"]),
        ("phase8_telemetry", SERVER / meta["phase8_telemetry_rel"]),
        ("server_log", server_log),
        ("client_stdout", client_out_path),
        ("client_latest_log", CLIENT_DIR / "logs" / "latest.log"),
    ]:
        if src.exists():
            suffix = ".jsonl" if src.suffix == ".jsonl" else src.suffix
            dst = RAW / f"{session}_{label}{suffix}" if label.endswith("telemetry") \
                else LOGS / f"{session}_{label}{suffix}"
            shutil.copy2(src, dst)
            copied[label] = {"source": str(src), "copied": str(dst),
                             "sha256": sha256(dst)}
    result = {
        "session": session,
        "session_type": extra.get("session_type", "live_9f"),
        "started_utc": extra.get("started_utc"),
        "ended_utc": now_utc(),
        "experiment_id": extra.get("experiment_id", f"phase9-live-{session}"),
        "substrate_enabled": extra.get("substrate_enabled"),
        "coordination_mode": "disabled_phase9_override_disabled",
        "noai": extra.get("noai"),
        "world": WORLD_NAME,
        "world_seed": WORLD_SEED,
        "artifact": extra.get("artifact"),
        "setup_marker": extra.get("setup_marker"),
        "overlay": meta,
        "rcon_commands": extra.get("rcon_commands"),
        "screenshots": extra.get("screenshots", []),
        "artifacts": copied,
        "notes": extra.get("notes", ""),
    }
    (SESSIONS / f"{session}_metadata.json").write_text(
        json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return result


def run_session(session: str, substrate_enabled: bool, seconds: int = 8,
                noai: bool = True, experiment_id: str | None = None):
    started = now_utc()
    overlay, meta = write_overlay(session, substrate_enabled)
    proc, server_log = start_server(session)
    client_proc = None
    client_out = None
    client_out_path = SESSIONS / f"{session}_client_stdout.log"
    extra = {}
    try:
        client_proc, client_out, client_out_path = launch_client(session)
        setup = arena_setup_commands(noai=noai)
        rcon_log = run_cmds(session, setup)
        setup_marker = setup_complete_marker(session)
        ticks = max(20, int(seconds * 20))
        # Wait the requested wall time (shadow server ticks via gametime polling).
        time.sleep(seconds)
        mid_entities = query_entities()
        shots = [screenshot(session, "active")]
        # Record a second entity query after another short interval.
        time.sleep(max(1.0, seconds / 2))
        end_entities = query_entities()
        shots.append(screenshot(session, "end"))
        extra = {
            "session_type": "live_9f",
            "started_utc": started,
            "experiment_id": experiment_id or f"phase9-live-{session}",
            "substrate_enabled": substrate_enabled,
            "noai": noai,
            "rcon_commands": str(rcon_log),
            "setup_marker": setup_marker,
            "screenshots": shots,
            "artifact": {
                "git_head": run(["git", "rev-parse", "HEAD"], cwd=ROOT).stdout.strip(),
                "git_branch": run(["git", "branch", "--show-current"], cwd=ROOT).stdout.strip(),
                "built_jar_sha256": sha256(ARTIFACT),
            },
            "notes": f"mid_entities={mid_entities}; end_entities={end_entities}; "
                     f"requested_wait_ticks={ticks}",
        }
        (SESSIONS / f"{session}_entity_positions.txt").write_text(
            f"MID\n{mid_entities}\nEND\n{end_entities}\n", encoding="utf-8")
    finally:
        if client_proc is not None:
            stop_client(client_proc, client_out)
        stop_server(proc, server_log)
    # Collect AFTER server stop so shutdown ACTION_TIMEOUT events are preserved.
    metadata = collect_session(session, server_log, client_out_path, meta, extra)
    return metadata


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--mode", choices=["deploy", "session", "probe"], default="session")
    parser.add_argument("--session", default="FULL_substrate_enabled")
    parser.add_argument("--substrate", choices=["enabled", "disabled"], default="enabled")
    parser.add_argument("--seconds", type=int, default=8)
    parser.add_argument("--noai", choices=["true", "false"], default="true")
    parser.add_argument("--deploy-only", action="store_true")
    parser.add_argument("--world", default=DEFAULT_WORLD_NAME)
    parser.add_argument("--seed", default=DEFAULT_WORLD_SEED)
    args = parser.parse_args()
    global WORLD_NAME, WORLD_SEED
    WORLD_NAME = args.world
    WORLD_SEED = args.seed

    if args.mode == "deploy":
        inv = record_inventories()
        deploy = deploy_jar()
        props = set_server_properties_for_phase9()
        info = {"inventory": inv, "deploy": deploy, "properties": props,
                "timestamp_utc": now_utc()}
        (ARTIFACTS / "phase9_live_deploy_record.json").write_text(
            json.dumps(info, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        print(json.dumps({"deploy": deploy, "properties": props}, indent=2))
        return
    if args.mode in ("probe", "session"):
        props_path = SERVER / "server.properties"
        if f"level-name={WORLD_NAME}" not in props_path.read_text(encoding="utf-8") or \
           f"level-seed={WORLD_SEED}" not in props_path.read_text(encoding="utf-8"):
            prop_record = set_server_properties_for_phase9()
            (SESSIONS / f"phase9_world_properties_{WORLD_NAME}.json").write_text(
                json.dumps(prop_record, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    if args.mode == "probe":
        overlay, meta = write_overlay(args.session, args.substrate == "enabled")
        proc, server_log = start_server(args.session)
        client_proc = None
        client_out = None
        try:
            client_proc, client_out, _ = launch_client(args.session)
            run_cmds(args.session, arena_setup_commands(noai=args.noai == "true"))
            time.sleep(args.seconds)
            mid = query_entities()
            shot = screenshot(args.session, "probe")
            time.sleep(2.0)
            end = query_entities()
            print(json.dumps({"mid": mid, "end": end, "screenshot": shot,
                              "meta": meta}, indent=2))
        finally:
            if client_proc is not None:
                stop_client(client_proc, client_out)
            stop_server(proc, server_log)
        return
    metadata = run_session(args.session, args.substrate == "enabled",
                           seconds=args.seconds, noai=args.noai == "true")
    print(json.dumps(metadata, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
