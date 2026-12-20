#!/usr/bin/env python3
"""S3-G 5,000-tick live observation driver (RC S3-G campaign).

Reads server state through RCON, drives genuine client walking input through xdotool,
and issues scheduled mining batches per INTEGRATED_LIVE_CAMPAIGN_PLAN.md sec 3.4.
Does not modify source, config, or server state except the specified interventions.
"""
import datetime
import os
import re
import subprocess
import sys
import threading
import time

sys.path.insert(0, '/home/lenovo/Git/new_world/analysis/AWE_LIVE_VALIDATION/runtime')
from rcon import Rcon  # noqa: E402

EV = '/home/lenovo/Git/new_world/analysis/AWE_LIVE_VALIDATION/RC_S3G_LIVE_VALIDATION'
OUT = os.path.join(EV, 'scenarios', 's3g_observation_window.txt')
RCON_OUT = os.path.join(EV, 'logs', 's3g_window_rcon.txt')
CX, CZ = -1, -2
CTRLX, CTRLZ = -2, -1
TICKS = 5000
MINING_RELS = [500, 900, 1300, 1700]
STOP_MINING_REL = 2000
WIN_ID = '41943051'
ENV = {**os.environ, 'DISPLAY': ':0'}

SURFACE = [(x, 90, z) for x in (-16, -15, -14) for z in (-32, -31, -30)]
DEPTH = [(x, -14, z) for x in (-16, -15, -14) for z in (-32, -31, -30)]
ALL_WOOL = SURFACE + DEPTH

logf = open(OUT, 'a')
rconf = open(RCON_OUT, 'a')
r = Rcon()
r.drain_default = None


def log(s):
    ts = datetime.datetime.now().strftime('%H:%M:%S')
    line = f'[{ts}] {s}'
    print(line, flush=True)
    logf.write(line + '\n')
    logf.flush()


def cmd(c, drain=0.03):
    ts = datetime.datetime.now().strftime('%H:%M:%S')
    resp = r.cmd(c, drain=drain)
    rconf.write(f'[{ts}] > {c}\n{resp}\n')
    rconf.flush()
    return resp


def gt():
    resp = cmd('time query gametime')
    m = re.search(r'The time is (\d+)', resp or '')
    return int(m.group(1)) if m else -1


def pos():
    return cmd('data get entity Dev Pos').strip()


def wool_count():
    ok = 0
    bad = []
    for (x, y, z) in ALL_WOOL:
        resp = cmd(f'execute if block {x} {y} {z} minecraft:red_wool')
        if 'Test passed' in resp:
            ok += 1
        else:
            bad.append((x, y, z))
    return ok, bad


def parse_deg(ci):
    m = re.search(r'degradation=([0-9.]+)', ci)
    return float(m.group(1)) if m else -1.0


def parse_road(ci):
    m = re.search(r'road=([0-9.]+)', ci)
    return float(m.group(1)) if m else -1.0


def parse_spatial(ci):
    seg = ci.split('[UTD-CHUNK-SPATIAL]')[-1].split('[UTD')[0].strip()
    cells = [(int(m.group(1)), m.group(2), float(m.group(3)), float(m.group(4)))
             for m in re.finditer(r'(\d+)=(\w+):([0-9.]+)/([0-9.]+):\d+', seg)]
    return seg, cells


stop_evt = threading.Event()


def key(kind, key):
    subprocess.run(['xdotool', kind, key], env=ENV, check=False)


def movement_loop():
    # Start at current corridor position (x ~ -11.7, z=-26.5, on grass y=67).
    while not stop_evt.is_set():
        key('keydown', 'w')
        if stop_evt.wait(1.9):
            key('keyup', 'w')
            break
        key('keyup', 'w')
        if stop_evt.wait(0.15):
            break
        key('keydown', 's')
        if stop_evt.wait(2.1):
            key('keyup', 's')
            break
        key('keyup', 's')
        if stop_evt.wait(0.15):
            break


def main():
    log('===== S3-G OBSERVATION DRIVER START =====')
    log(f'chunk={CX},{CZ} control={CTRLX},{CTRLZ} ticks={TICKS} mining_rels={MINING_RELS} stop_mining_rel={STOP_MINING_REL}')
    # Focus game window
    subprocess.run(['xdotool', 'windowactivate', WIN_ID], env=ENV, check=False)
    subprocess.run(['xdotool', 'windowraise', WIN_ID], env=ENV, check=False)
    subprocess.run(['xdotool', 'mousemove', '970', '585', 'click', '1'], env=ENV, check=False)
    time.sleep(0.5)
    log(f'pre-window pos={pos()}')
    ci0 = cmd(f'utdserver chunkinfo {CX} {CZ}', drain=0.05)
    log('pre-window target chunkinfo: ' + ci0.strip())
    log('pre-window regions: ' + cmd('utdserver regions').strip())
    log('pre-window ecology: ' + cmd('utdserver ecology').strip())
    wc, bad = wool_count()
    log(f'pre-window wool={wc}/18 bad={bad}')
    if wc != 18:
        raise RuntimeError(f'wool structure not 18/18 before window: {wc} bad={bad}')

    # Start movement and define T0.
    th = threading.Thread(target=movement_loop, daemon=True)
    th.start()
    time.sleep(0.2)
    t0 = gt()
    t_end = t0 + TICKS
    start_wall = time.time()
    log(f'WINDOW START t0={t0} t_end={t_end} pos={pos()}')

    next_sample = 0
    next_ctrl = 0
    next_wool = 0
    next_mine_idx = 0
    degradation = -1.0
    mining_stopped = False
    mine_events = []

    try:
        while True:
            now = gt()
            if now < 0:
                raise RuntimeError('gametime query failed')
            rel = now - t0
            if rel >= TICKS:
                break

            # Sampling (read-only)
            if rel >= next_sample:
                ci = cmd(f'utdserver chunkinfo {CX} {CZ}', drain=0.04).strip()
                seg, cells = parse_spatial(ci)
                degradation = parse_deg(ci)
                road = parse_road(ci)
                log(f'SAMPLE rel={rel} g={now} pos={pos()} road={road:.6f} degradation={degradation:.4f} spatial={seg}')
                next_sample = ((rel // 200) + 1) * 200
            if rel >= next_ctrl:
                cci = cmd(f'utdserver chunkinfo {CTRLX} {CTRLZ}', drain=0.04).strip()
                log(f'CONTROL rel={rel} g={now} chunkinfo={cci}')
                next_ctrl = ((rel // 500) + 1) * 500
            if rel >= next_wool:
                wc, bad = wool_count()
                log(f'WOOL_CHECK rel={rel} g={now} intact={wc}/18 bad={bad}')
                next_wool = ((rel // 500) + 1) * 500

            # Mining schedule
            if not mining_stopped and next_mine_idx < len(MINING_RELS) and rel >= MINING_RELS[next_mine_idx]:
                sched = MINING_RELS[next_mine_idx]
                # Check current degradation before issuing a new batch.
                ci = cmd(f'utdserver chunkinfo {CX} {CZ}', drain=0.04).strip()
                degradation = parse_deg(ci)
                if degradation >= 1.5:
                    mining_stopped = True
                    log(f'MINING_STOP rel={rel} g={now} reason=degradation>={degradation:.4f} (scheduled {sched})')
                else:
                    resp = cmd(f'utdserver mineat {CX} {CZ} minecraft:oak_log 50', drain=0.1).strip()
                    now2 = gt()
                    rel2 = now2 - t0
                    ci2 = cmd(f'utdserver chunkinfo {CX} {CZ}', drain=0.04).strip()
                    deg2 = parse_deg(ci2)
                    ev = {'sched_rel': sched, 'issue_rel': rel2, 'gametime': now2, 'resp': resp,
                          'degradation_after': deg2, 'chunkinfo_after': ci2}
                    mine_events.append(ev)
                    log(f'MINING_BATCH sched_rel={sched} issue_rel={rel2} g={now2} resp={resp} degradation_after={deg2:.4f}')
                    log(f'  chunkinfo_after={ci2}')
                    degradation = deg2
                    if degradation >= 1.5:
                        mining_stopped = True
                        log(f'MINING_STOP rel={rel2} g={now2} reason=degradation>={degradation:.4f}')
                next_mine_idx += 1
            if not mining_stopped and rel >= STOP_MINING_REL and next_mine_idx >= len(MINING_RELS):
                mining_stopped = True
                log(f'MINING_STOP rel={rel} g={now} reason=scheduled_stop_at_{STOP_MINING_REL} final_degradation={degradation:.4f}')

            time.sleep(0.12)
    finally:
        stop_evt.set()
        key('keyup', 'w')
        key('keyup', 's')
        th.join(timeout=5)
        # undo key states defensively
        key('keyup', 'w')
        key('keyup', 's')

    now = gt()
    log(f'WINDOW END g={now} rel={now - t0} wall_elapsed={time.time() - start_wall:.1f}s pos={pos()} meltdown=none')
    ci_end = cmd(f'utdserver chunkinfo {CX} {CZ}', drain=0.05).strip()
    log('POST-WINDOW target chunkinfo: ' + ci_end)
    log('POST-WINDOW regions: ' + cmd('utdserver regions').strip())
    log('POST-WINDOW ecology: ' + cmd('utdserver ecology').strip())
    wc, bad = wool_count()
    log(f'POST-WINDOW wool={wc}/18 bad={bad}')
    log(f'mine_events={mine_events}')
    log(f't0={t0} requested_end={t_end} final_gametime={now}')
    log('===== S3-G OBSERVATION DRIVER END =====')


if __name__ == '__main__':
    main()
