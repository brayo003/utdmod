#!/usr/bin/env python3
"""S3-G D1 corrected revalidation 5,000-tick live observation driver.

Drives genuine client walking input via xdotool along the naturally clear lane
z=-27.5 traversing the target chunk (-1,-2) evidence row (block z=-28), with
corridor lane drift corrections when needed. Read-only sampling every ~200 ticks,
control/wool checks every ~500 ticks, and the original quoted mineat batches
retained for harness-limitation evidence. Does not modify source, config, or
world state except the specified synthetic mining interventions.
"""
import datetime
import os
import re
import subprocess
import sys
import time

sys.path.insert(0, '/home/lenovo/Git/new_world/analysis/AWE_LIVE_VALIDATION/runtime')
from rcon import Rcon  # noqa: E402

EV = '/home/lenovo/Git/new_world/analysis/AWE_LIVE_VALIDATION/RC_S3G_D1_CORRECTED_REVALIDATION'
OUT = os.path.join(EV, 'scenarios', 's3g_d1_corrected_observation_window.txt')
RCON_OUT = os.path.join(EV, 'logs', 's3g_d1_corrected_window_rcon.txt')
CX, CZ = -1, -2
CTRLX, CTRLZ = -2, -1
TICKS = 5000
MINING_RELS = [500, 900, 1300, 1700]
STOP_MINING_REL = 2000
MINE_TARGET = 'minecraft:oak_log'
ZLANE = -27.5
EVID_X, EVID_Y, EVID_Z = -12, 66, -28
ENV = {**os.environ, 'DISPLAY': ':0'}

SURFACE = [(x, 90, z) for x in (-16, -15, -14) for z in (-32, -31, -30)]
DEPTH = [(x, -14, z) for x in (-16, -15, -14) for z in (-32, -31, -30)]
ALL_WOOL = SURFACE + DEPTH

logf = open(OUT, 'a')
rconf = open(RCON_OUT, 'a')
r = Rcon()


def log(s):
    ts = datetime.datetime.now().strftime('%H:%M:%S')
    line = f'[{ts}] {s}'
    print(line, flush=True)
    logf.write(line + '\n')
    logf.flush()


def cmd(c, drain=0.04):
    ts = datetime.datetime.now().strftime('%H:%M:%S')
    resp = r.cmd(c, drain=drain)
    rconf.write(f'[{ts}] > {c}\n{resp}\n')
    rconf.flush()
    return resp


def key(kind, k):
    subprocess.run(['xdotool', kind, k], env=ENV, check=False)


def release_all():
    for k in ('w', 's', 'space', 'ctrl'):
        key('keyup', k)


def find_game_window():
    ids = subprocess.check_output(['xdotool', 'search', '--name', 'Minecraft'],
                                  env=ENV, text=True).split()
    for wid in ids:
        g = geom(wid)
        if g.get('WIDTH') == 854 and g.get('HEIGHT') == 480:
            return wid, g
    if not ids:
        raise RuntimeError('no Minecraft window found')
    wid = ids[-1]
    return wid, geom(wid)


def geom(wid):
    out = subprocess.check_output(['xdotool', 'getwindowgeometry', '--shell', wid],
                                  env=ENV, text=True)
    return {k: int(v) for k, v in (line.split('=', 1) for line in out.splitlines() if '=' in line)}


def gt():
    resp = cmd('time query gametime', drain=0.02)
    m = re.search(r'The time is (\d+)', resp or '')
    return int(m.group(1)) if m else -1


def wpos():
    resp = cmd('data get entity Dev Pos', drain=0.02)
    m = re.search(r'\[([\-0-9.]+)d, ([\-0-9.]+)d, ([\-0-9.]+)d\]', resp or '')
    return (float(m.group(1)), float(m.group(2)), float(m.group(3))) if m else (None, None, None)


def wool_count():
    ok = 0
    bad = []
    for (x, y, z) in ALL_WOOL:
        resp = cmd(f'execute if block {x} {y} {z} minecraft:red_wool', drain=0.02)
        if 'Test passed' in resp:
            ok += 1
        else:
            bad.append((x, y, z))
    return ok, bad


def evidence_block():
    for b in ('coarse_dirt', 'grass_block', 'dirt_path', 'dirt', 'air'):
        resp = cmd(f'execute if block {EVID_X} {EVID_Y} {EVID_Z} minecraft:{b}', drain=0.02)
        if 'Test passed' in resp:
            return b
    return 'other'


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


def main():
    log('===== S3-G D1 CORRECTED OBSERVATION DRIVER START =====')
    log(f'chunk={CX},{CZ} control={CTRLX},{CTRLZ} ticks={TICKS} mining_rels={MINING_RELS} stop_mining_rel={STOP_MINING_REL} mine_target={MINE_TARGET} (quoted RCON arg) lane_z={ZLANE} evidence_pos=({EVID_X},{EVID_Y},{EVID_Z})')
    wid, g = find_game_window()
    log(f'window id={wid} geometry={g}')
    subprocess.run(['xdotool', 'windowactivate', '--sync', wid], env=ENV, check=False)
    subprocess.run(['xdotool', 'windowraise', wid], env=ENV, check=False)
    subprocess.run(['xdotool', 'mousemove', str(g['X'] + g['WIDTH'] // 2),
                    str(g['Y'] + g['HEIGHT'] // 2), 'click', '1'], env=ENV, check=False)
    time.sleep(0.5)
    release_all()
    log(f'pre-window pos={wpos()}')
    ci0 = cmd(f'utdserver chunkinfo {CX} {CZ}', drain=0.05).strip()
    log('pre-window target chunkinfo: ' + ci0)
    log('pre-window control chunkinfo: ' + cmd(f'utdserver chunkinfo {CTRLX} {CTRLZ}', drain=0.05).strip())
    log('pre-window regions: ' + cmd('utdserver regions', drain=0.03).strip())
    log('pre-window regioninfo: ' + cmd('utdserver regioninfo', drain=0.03).strip())
    log('pre-window ecology: ' + cmd('utdserver ecology', drain=0.03).strip())
    wc, bad = wool_count()
    log(f'pre-window wool={wc}/18 bad={bad}')
    if wc != 18:
        raise RuntimeError(f'wool structure not 18/18 before window: {wc} bad={bad}')
    log(f'pre-window evidence_block={evidence_block()}')

    # Ensure starting position inside corridor and in target chunk on clear lane.
    cmd(f'tp Dev -13.3 68.2 {ZLANE} -90 0', drain=0.05)
    time.sleep(0.8)
    log(f'pre-window after tp pos={wpos()}')

    # Begin continuous sprint movement east-west inside target chunk.
    key('keydown', 'ctrl')
    key('keydown', 'w')
    direction = 'w'
    t0 = gt()
    t_end = t0 + TICKS
    start_wall = time.time()
    log(f'WINDOW START t0={t0} t_end={t_end} pos={wpos()}')

    last_pos_poll = 0.0
    last_jump = 0.0
    next_sample = 0
    next_ctrl = 0
    next_wool = 0
    next_mine_idx = 0
    degradation = -1.0
    mining_stopped = False
    mine_events = []
    max_T = 0.0
    passes = 0
    corrections = 0
    evidence_states = []

    try:
        while True:
            now = gt()
            if now < 0:
                raise RuntimeError('gametime query failed')
            rel = now - t0
            if rel >= TICKS:
                break

            # Drive corridor movement along clear lane z=-27.5 with drift correction.
            wall = time.time()
            if wall - last_pos_poll >= 0.15:
                last_pos_poll = wall
                x, y, z = wpos()
                if x is not None:
                    if abs(z - ZLANE) > 0.35 or x < -13.6 or x > -2.4 or y < 62.0:
                        corrections += 1
                        cx = max(-13.3, min(-3.0, x))
                        key('keyup', 'w'); key('keyup', 's')
                        cmd(f'tp Dev {cx:.3f} 68.2 {ZLANE} -90 0', drain=0.03)
                        log(f'CORRECTION #{corrections} rel={rel} g={now} from=({x:.3f},{y:.3f},{z:.3f}) to=({cx:.3f},68.2,{ZLANE})')
                        time.sleep(0.06)
                        key('keydown', 'w'); direction = 'w'
                    elif direction == 'w' and x >= -3.0:
                        key('keyup', 'w')
                        key('keydown', 's')
                        direction = 's'; passes += 1
                    elif direction == 's' and x <= -13.2:
                        key('keyup', 's')
                        key('keydown', 'w')
                        direction = 'w'; passes += 1
            if wall - last_jump >= 0.5:
                last_jump = wall
                key('keydown', 'space')
                time.sleep(0.05)
                key('keyup', 'space')

            # Scheduled read-only sampling.
            if rel >= next_sample:
                ci = cmd(f'utdserver chunkinfo {CX} {CZ}', drain=0.04).strip()
                seg, cells = parse_spatial(ci)
                degradation = parse_deg(ci)
                road = parse_road(ci)
                eb = evidence_block()
                evidence_states.append((now, eb))
                mT = re.search(r' T=([0-9.]+)', ci)
                if mT:
                    max_T = max(max_T, float(mT.group(1)))
                log(f'SAMPLE rel={rel} g={now} pos={wpos()} road={road:.6f} degradation={degradation:.4f} maxT={max_T:.6f} evidence_block={eb} passes={passes} corrections={corrections} spatial={seg}')
                log(f'  chunkinfo={ci}')
                log(f'  regions={cmd("utdserver regions", drain=0.03).strip()}')
                next_sample += 200
                while next_sample <= rel:
                    next_sample += 200

            if rel >= next_ctrl:
                cci = cmd(f'utdserver chunkinfo {CTRLX} {CTRLZ}', drain=0.04).strip()
                log(f'CONTROL rel={rel} g={now} chunkinfo={cci}')
                next_ctrl += 500
                while next_ctrl <= rel:
                    next_ctrl += 500

            if rel >= next_wool:
                wc, bad = wool_count()
                log(f'WOOL_CHECK rel={rel} g={now} intact={wc}/18 bad={bad}')
                next_wool += 500
                while next_wool <= rel:
                    next_wool += 500

            # Mining schedule (quoted block id, retained original protocol).
            if rel >= STOP_MINING_REL and not mining_stopped and next_mine_idx >= len(MINING_RELS):
                mining_stopped = True
                log(f'MINING_STOP rel={rel} g={now} reason=scheduled_stop_at_{STOP_MINING_REL} final_degradation={degradation:.4f}')

            if not mining_stopped and next_mine_idx < len(MINING_RELS) and rel >= MINING_RELS[next_mine_idx]:
                sched = MINING_RELS[next_mine_idx]
                ci = cmd(f'utdserver chunkinfo {CX} {CZ}', drain=0.04).strip()
                degradation = parse_deg(ci)
                if degradation >= 1.5:
                    mining_stopped = True
                    log(f'MINING_STOP rel={rel} g={now} reason=degradation>={degradation:.4f} (scheduled {sched})')
                else:
                    resp = cmd(f'utdserver mineat {CX} {CZ} "{MINE_TARGET}" 50', drain=0.12).strip()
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

            time.sleep(0.03)
    finally:
        release_all()
        release_all()

    now = gt()
    log(f'WINDOW END g={now} rel={now - t0} wall_elapsed={time.time() - start_wall:.1f}s pos={wpos()} maxT={max_T:.6f} passes={passes} corrections={corrections} evidence_final={evidence_block()}')
    ci_end = cmd(f'utdserver chunkinfo {CX} {CZ}', drain=0.05).strip()
    log('POST-WINDOW target chunkinfo: ' + ci_end)
    log('POST-WINDOW control chunkinfo: ' + cmd(f'utdserver chunkinfo {CTRLX} {CTRLZ}', drain=0.05).strip())
    log('POST-WINDOW regions: ' + cmd('utdserver regions', drain=0.03).strip())
    log('POST-WINDOW regioninfo: ' + cmd('utdserver regioninfo', drain=0.03).strip())
    log('POST-WINDOW ecology: ' + cmd('utdserver ecology', drain=0.03).strip())
    wc, bad = wool_count()
    log(f'POST-WINDOW wool={wc}/18 bad={bad}')
    log(f'evidence_states={evidence_states}')
    log(f'mine_events={mine_events}')
    log(f't0={t0} requested_end={t_end} final_gametime={now}')
    log('===== S3-G D1 CORRECTED OBSERVATION DRIVER END =====')


if __name__ == '__main__':
    main()
