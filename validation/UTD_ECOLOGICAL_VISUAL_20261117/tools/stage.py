#!/usr/bin/env python3
"""Safe player staging: ground-level teleports, liveness check, position verification.

The road/ecology drivers move a real survival player. Teleporting that player to a fixed
high Y makes them fall when the protection effect has expired; the death screen then
respawns them at the world spawn (144,64,192), hundreds of blocks from the site, and
Baritone walks the whole way. That is an operational error, not a gameplay result.

This module stages the player at the *actual* ground surface of the destination column
(read from the saved world), verifies the player is alive, and confirms the teleport
landed within tolerance before a pass is allowed to start.
"""
import os, sys, time

sys.path.insert(0, os.path.dirname(__file__))
import anvil
import site_scan

WORLD = "/tmp/opencode/utd_visual/server/world_fixed"
PLAYER = "brayo003"


def _chunk_root(x, z):
    cx, cz = x >> 4, z >> 4
    path = anvil.region_path(WORLD, cx, cz)
    if not os.path.exists(path):
        return None
    return anvil.read_chunk_raw(path, cx, cz)


def ground_y(x, z, ymin=40, ymax=140):
    """Top non-air, non-decorative-cover block Y for a column (the walkable ground)."""
    root = _chunk_root(x, z)
    if root is None:
        return None
    st = site_scan.column_stack(root, x, z, ymin, ymax, 6)
    if not st:
        return None
    for y, b in st:
        if b not in site_scan.COVER:
            return y
    return None


def stances(x, z):
    """Candidate standing positions around a column, closest first, ground-verified."""
    out = []
    for dx, dz in ((0, 0), (0, 1), (1, 0), (0, -1), (-1, 0)):
        gy = ground_y(x + dx, z + dz)
        if gy is not None:
            out.append((x + dx + 0.5, gy + 1.0, z + dz + 0.5))
    return out


def health(c):
    out = c.cmd("data get entity %s Health" % PLAYER)
    try:
        return float(out.split("data:")[1].strip().split("f")[0])
    except (IndexError, ValueError):
        return None


def wait_alive(c, timeout=30):
    t0 = time.time()
    while time.time() - t0 < timeout:
        h = health(c)
        if h is not None and h > 0:
            return True
        time.sleep(2)
    return False


def safe_tp(c, x, z, timeout=45):
    """Teleport to the ground surface at (x,z). Returns the verified position or raises."""
    if not wait_alive(c, timeout=20):
        raise RuntimeError("player is not alive; cannot stage")
    candidates = stances(x, z)
    if not candidates:
        raise RuntimeError("no ground found at %d,%d" % (x, z))
    last = None
    for attempt in range(3):
        px, py, pz = candidates[min(attempt, len(candidates) - 1)]
        # Protect against the short fall from the teleport itself, never a high drop.
        c.cmd("effect give %s minecraft:resistance 15 4 true" % PLAYER)
        c.cmd("tp %s %.1f %.1f %.1f" % (PLAYER, px, py, pz))
        time.sleep(2.0)
        c.cmd("effect give %s minecraft:instant_health 1 10 true" % PLAYER)
        p = c.pos()
        if p is None:
            continue
        last = p
        if (abs(p[0] - px) <= 2.5 and abs(p[2] - pz) <= 2.5
                and py - 6.0 <= p[1] <= py + 3.0):
            return p
        time.sleep(1.0)
    raise RuntimeError("staging failed at %d,%d; last pos %s" % (x, z, last))


def ensure_at(c, x, z, tol=3.0):
    """Stage only if the player is not already standing at (x,z) at ground level."""
    p = c.pos()
    if p is not None and abs(p[0] - x) <= tol and abs(p[2] - z) <= tol:
        gy = ground_y(int(round(p[0])), int(round(p[2])))
        if gy is not None and abs(p[1] - (gy + 1)) <= 3.0:
            return p
    return safe_tp(c, x, z)
