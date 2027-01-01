#!/usr/bin/env python3
"""Repeatable real Minecraft dedicated-server + repo-local client harness for Phase 8 E5/E6."""
import os, sys, time, json, shutil, subprocess, signal, glob
from pathlib import Path

ROOT = Path('/home/lenovo/Git/new_world')
RUNTIME = ROOT / 'analysis/AWE_LIVE_VALIDATION/runtime'
SERVER_DIR = RUNTIME / 'server'
CLIENT_DIR = RUNTIME / 'client_utd'
RESULTS = ROOT / 'simulation_lab/marl_phase8_skeleton_live/results'
SESSIONS = RESULTS / 'sessions'
sys.path.insert(0, str(RUNTIME))
from rcon import Rcon

def rcon(cmd, timeout=30):
    for attempt in range(3):
        try:
            return Rcon(timeout=timeout).cmd(cmd)
        except Exception as e:
            if attempt == 2:
                raise
            time.sleep(1.0)

def write_overlay(name, props):
    overlay = SERVER_DIR / 'config' / 'utd-mod-config.properties'
    overlay.parent.mkdir(parents=True, exist_ok=True)
    lines = [f'# Phase 8 disposable overlay: {name}', f'# generated {time.strftime("%Y-%m-%dT%H:%M:%S%z")}']
    for k, v in props.items():
        lines.append(f'{k}={v}')
    overlay.write_text('\n'.join(lines) + '\n')
    (SESSIONS / f'{name}_overlay.properties').write_text('\n'.join(lines) + '\n')
    return overlay

def start_server(name, boot_timeout=180):
    log_rel = f'logs/{name}_server.log'
    log_path = SERVER_DIR / log_rel
    if log_path.exists():
        log_path.unlink()
    proc = subprocess.Popen(['./start_server.sh', log_rel], cwd=str(SERVER_DIR),
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                            preexec_fn=os.setsid)
    start = time.time()
    while time.time() - start < boot_timeout:
        if proc.poll() is not None:
            tail = log_path.read_text(errors='replace')[-3000:] if log_path.exists() else ''
            raise RuntimeError(f'server exited early rc={proc.returncode}\n{tail}')
        if log_path.exists() and 'Done (' in log_path.read_text(errors='replace'):
            try:
                r = rcon('list', timeout=5)
                if 'players' in r or 'player' in r or r.strip() == '' or 'There are' in r:
                    # RCON is definitely alive if command succeeded
                    return proc, log_path
            except Exception:
                pass
        time.sleep(1.0)
    raise TimeoutError('server did not become ready')

def start_client(name, join_timeout=150):
    env = os.environ.copy()
    env['DISPLAY'] = ':0'
    env['UTD_USERNAME'] = 'Dev'
    env['UTD_SERVER'] = 'localhost:25565'
    out_path = SESSIONS / f'{name}_client_stdout.log'
    out = open(out_path, 'w')
    proc = subprocess.Popen([sys.executable, str(RUNTIME / 'launch_client_local.py')],
                            cwd=str(RUNTIME), env=env, stdout=out, stderr=subprocess.STDOUT,
                            preexec_fn=os.setsid)
    start = time.time()
    while time.time() - start < join_timeout:
        if proc.poll() is not None:
            raise RuntimeError(f'client exited early rc={proc.returncode}; see {out_path}')
        try:
            r = rcon('list', timeout=5)
            if 'Dev' in r:
                return proc, out_path
        except Exception:
            pass
        time.sleep(2.0)
    raise TimeoutError('client did not join')

def run_cmds(name, cmds, delay=0.15):
    log = SESSIONS / f'{name}_rcon_commands.txt'
    with open(log, 'a') as f:
        for c in cmds:
            f.write(f'>>> {c}\n')
            try:
                out = rcon(c)
                f.write(out + '\n')
            except Exception as e:
                f.write(f'ERROR: {e}\n')
            time.sleep(delay)
    return log

def wait_ticks(seconds):
    time.sleep(seconds)

def screenshot(name, label):
    # Use Minecraft F2 screenshot via xdotool when window is present.
    try:
        wid = subprocess.check_output(['bash', '-lc', "DISPLAY=:0 xdotool search --name Minecraft | head -1"]).decode().strip()
        if wid:
            subprocess.run(['bash', '-lc', f"DISPLAY=:0 xdotool windowactivate {wid} key --clearmodifiers F2"], timeout=10)
            time.sleep(1.5)
    except Exception:
        pass
    shots = sorted(glob.glob(str(CLIENT_DIR / 'screenshots' / '*.png')), key=os.path.getmtime)
    if shots:
        latest = shots[-1]
        dest = SESSIONS / f'{name}_{label}.png'
        shutil.copy2(latest, dest)
        return dest
    return None

def stop_client():
    subprocess.run(['bash', '-lc', "pkill -f 'net.fabricmc.loader.impl.launch.knot.KnotClient' || true"])
    time.sleep(2)

def stop_server(proc, name):
    try:
        rcon('stop', timeout=10)
    except Exception:
        pass
    try:
        proc.wait(timeout=90)
    except Exception:
        try: os.killpg(os.getpgid(proc.pid), signal.SIGTERM)
        except Exception: pass
        try: proc.wait(timeout=20)
        except Exception:
            try: os.killpg(os.getpgid(proc.pid), signal.SIGKILL)
            except Exception: pass

def collect(name):
    out = {}
    mappings = {
        'server_log': SERVER_DIR / f'logs/{name}_server.log',
        'telemetry': SERVER_DIR / f'logs/{name}_telemetry.jsonl',
        'client_stdout': SESSIONS / f'{name}_client_stdout.log',
        'client_latest_log': CLIENT_DIR / 'logs' / 'latest.log',
        'rcon_commands': SESSIONS / f'{name}_rcon_commands.txt',
    }
    for key, src in mappings.items():
        dst = SESSIONS / f'{name}_{key}{src.suffix if src.suffix else ".txt"}'
        if src.exists():
            try:
                if src.resolve() != dst.resolve():
                    shutil.copy2(src, dst)
            except Exception:
                pass
            out[key] = str(dst)
    return out

def setup_world(name, world_name='world_phase8_live_skeleton_20270101'):
    # Ensure disposable server.properties points to the fresh world.
    sp = SERVER_DIR / 'server.properties'
    text = sp.read_text()
    import re
    text = re.sub(r'^level-name=.*$', f'level-name={world_name}', text, flags=re.M)
    sp.write_text(text)

def base_setup_cmds():
    return [
        'gamerule doDaylightCycle false',
        'gamerule doMobSpawning false',
        'gamerule doWeatherCycle false',
        'gamerule doFireTick false',
        'gamerule keepInventory true',
        'time set midnight',
        'weather clear',
        'difficulty easy',
        'spreadplayers 8 8 0 1 false Dev',
    ]

def prepare_player():
    return [
        'gamemode survival Dev',
        'effect clear Dev',
        'effect give Dev minecraft:resistance infinite 255 true',
        'effect give Dev minecraft:regeneration infinite 255 true',
        'attribute Dev minecraft:generic.knockback_resistance base set 1.0',
        'attribute Dev minecraft:generic.max_health base set 100.0',
        'effect give Dev minecraft:instant_health infinite 255 true',
    ]

def spawn_skeletons(name, positions, tag_prefix='phase8-exp'):
    # positions: list of (label, x, y, z)
    cmds = [f'kill @e[tag={tag_prefix}]']
    for label, x, y, z in positions:
        cmds.append(f'summon minecraft:skeleton {x} {y} {z} {{Tags:["{tag_prefix}","{tag_prefix}-{label}"],PersistenceRequired:1b}}')
        cmds.append(f'item replace entity @e[tag={tag_prefix}-{label},limit=1] weapon.mainhand with minecraft:bow')
    return cmds
