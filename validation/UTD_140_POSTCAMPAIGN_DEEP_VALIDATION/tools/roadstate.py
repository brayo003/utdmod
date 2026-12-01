#!/usr/bin/env python3
"""Read-only authoritative state reconstruction for the UTD 1.4.0 campaign.

Reads the saved world (Anvil + persistent-state NBT) and reconstructs, without
touching the running game:

  * per-4x4-cell spatial traffic ledger (exposure / durable wear)
  * RoadWearModel effective wear, stage and deterministic composition
  * actual surface block per column, and whether the column was mutable at all
  * region/succession/local ecology records

The Kotlin/Java hashing and smoothing rules are re-implemented exactly.
"""
import os, sys, math
sys.path.insert(0, os.path.dirname(__file__))
import anvil
import nbtlib

WD = "/tmp/opencode/utd140pc/server/world"
TENSION = os.path.join(WD, "data", "chunk_tension_data.dat")
REGIONS = os.path.join(WD, "data", "utd_region_state.dat")

# RoadWearModel constants
GRID = 4
CELLS = 16
STAGE1, STAGE2, STAGE3 = 20.0, 40.0, 72.0
SMOOTH_WEIGHT = 0.35
SMOOTH_FLOOR = 0.5

MASK = (1 << 64) - 1


def _u64(v):
    return v & MASK


def _shr(v, n):
    return (v & MASK) >> n


def unit_hash(x, z, salt):
    h = 1125899906842597
    h = _u64(h * 31 + x)
    h = _u64(h * 31 + z)
    h = _u64(h * 31 + salt)
    h ^= _shr(h, 33)
    h = _u64(h * 0xFF51AFD7ED558CCD)
    h ^= _shr(h, 33)
    h = _u64(h * 0xC4CEB9FE1A85EC53)
    h ^= _shr(h, 33)
    return (h >> 11) * (2.0 ** -53)


def stage_for(value):
    if value >= STAGE3:
        return "ESTABLISHED_ROAD"
    if value >= STAGE2:
        return "ESTABLISHED_TRAIL"
    if value >= STAGE1:
        return "INITIAL_WEAR"
    return "NATURAL"


def composition_for(x, z, stage):
    if stage == "NATURAL":
        return None
    density = unit_hash(x, z, 0x51ED)
    material = unit_hash(x, z, 0x9E37)
    if stage == "INITIAL_WEAR":
        return "minecraft:dirt" if density < 0.30 else None
    if stage == "ESTABLISHED_TRAIL":
        if density < 0.74:
            return "minecraft:dirt_path" if material < 0.80 else "minecraft:dirt"
        return None
    if stage == "ESTABLISHED_ROAD":
        if density < 0.93:
            return "minecraft:dirt_path" if material < 0.65 else "minecraft:coarse_dirt"
        return None
    return None


class Ledger:
    def __init__(self):
        self.cells = {}  # index -> dict(e,x,z,w)
        self.cursor = 0

    def value(self, i):
        c = self.cells.get(i)
        if not c:
            return 0.0
        return max(c["e"], c["w"])

    def effective(self, i):
        self_v = self.value(i)
        if self_v <= 0:
            return 0.0
        gx, gz = i % GRID, i // GRID
        vals = []
        if gx > 0:
            vals.append(self.value(i - 1))
        if gx < GRID - 1:
            vals.append(self.value(i + 1))
        if gz > 0:
            vals.append(self.value(i - GRID))
        if gz < GRID - 1:
            vals.append(self.value(i + GRID))
        if not vals:
            return self_v
        avg = sum(vals) / len(vals)
        if avg < self_v * SMOOTH_FLOOR:
            return self_v
        return self_v + SMOOTH_WEIGHT * avg

    def stage(self, i):
        return stage_for(self.effective(i))


def load_ledgers(path=TENSION):
    out = {}
    if not os.path.exists(path):
        return out
    root = nbtlib.load(path)
    data = root.get("data") or root
    for ch in data.get("substrateChunks") or []:
        cx, cz = int(ch["x"]), int(ch["z"])
        sp = ch.get("spatialTraffic")
        if not sp:
            continue
        led = Ledger()
        led.cursor = int(sp.get("cursor", 0))
        for c in sp.get("cells") or []:
            led.cells[int(c["i"])] = {
                "e": float(c["e"]), "x": float(c["x"]),
                "z": float(c["z"]), "w": float(c["w"]),
            }
        out[(cx, cz)] = led
    return out


def ledger_for(ledgers, wx, wz):
    return ledgers.get((wx >> 4, wz >> 4))


def cell_for(wx, wz):
    lx = wx % 16
    lz = wz % 16
    return (lz // 4) * GRID + (lx // 4)


CAN_WEAR = {"minecraft:grass_block", "minecraft:dirt"}


def read_surface(x0, z0, x1, z1, ymin=40, ymax=160):
    """Return (exact_top, solid_top) dicts. exact includes decoration; solid skips it."""
    solid = anvil.box_surface(WD, x0, z0, x1, z1, ymin=ymin, ymax=ymax)
    exact = {}
    for cx in range(x0 >> 4, (x1 >> 4) + 1):
        for cz in range(z0 >> 4, (z1 >> 4) + 1):
            p = anvil.region_path(WD, cx, cz)
            if not os.path.exists(p):
                continue
            try:
                root = anvil.read_chunk_raw(p, cx, cz)
            except Exception:
                continue
            if root is None:
                continue
            exact.update(anvil.chunk_columns(root, cx * 16, cz * 16, cx * 16 + 15,
                                             cz * 16 + 15, ymin, ymax, skip=set(anvil.AIR)))
    return exact, solid


def analyze_box(x0, z0, x1, z1, ledgers=None, ymin=40, ymax=160):
    """Per-column and per-cell road-wear reconstruction for a box."""
    ledgers = ledgers if ledgers is not None else load_ledgers()
    exact, solid = read_surface(x0, z0, x1, z1, ymin, ymax)
    cols = []
    cells = {}
    for x in range(x0, x1 + 1):
        for z in range(z0, z1 + 1):
            e = exact.get((x, z))
            s = solid.get((x, z))
            if not e or not s:
                continue
            led = ledger_for(ledgers, x, z)
            ci = cell_for(x, z)
            stage = led.stage(ci) if led else "NATURAL"
            eff = led.effective(ci) if led else 0.0
            exp = composition_for(x, z, stage)
            exact_name = e[1]
            solid_name = s[1]
            eligible = exact_name in CAN_WEAR
            actual_worn = solid_name in ("minecraft:dirt_path", "minecraft:coarse_dirt")
            # status: applied / pending / mismatch / blocked / no_expectation.
            # Order matters: an already-worn column is not "eligible" for wear, but that must not
            # hide the fact that its composition matches (or mismatches) the expected material.
            if exp is None:
                status = "no_expectation"
            elif solid_name == exp:
                status = "applied"
            elif solid_name in CAN_WEAR:
                status = "pending"
            elif actual_worn:
                status = "mismatch"
            else:
                status = "blocked:" + exact_name
            rec = dict(x=x, z=z, y=e[0], solid=solid_name, exact=exact_name,
                       cell=ci, stage=stage, eff=round(eff, 3),
                       expected=exp, eligible=eligible, status=status)
            cols.append(rec)
            key = (x >> 4, z >> 4, ci)
            c = cells.setdefault(key, dict(cx=x >> 4, cz=z >> 4, cell=ci,
                                           stage=stage, eff=round(eff, 3),
                                           expected_cols=0, applied=0, pending=0,
                                           blocked=0, mismatch=0))
            if exp:
                c["expected_cols"] += 1
                if status == "applied":
                    c["applied"] += 1
                elif status == "pending":
                    c["pending"] += 1
                elif status.startswith("blocked"):
                    c["blocked"] += 1
                elif status == "mismatch":
                    c["mismatch"] += 1
    return dict(cols=cols, cells=list(cells.values()))


def summarize(analysis):
    from collections import Counter
    cols = analysis["cols"]
    c = Counter(x["status"] for x in cols)
    worn = [x for x in cols if x["solid"] in ("minecraft:dirt_path", "minecraft:coarse_dirt")]
    stages = Counter(x["stage"] for x in cols)
    return dict(columns=len(cols), worn=len(worn),
                dirt_path=sum(1 for x in cols if x["solid"] == "minecraft:dirt_path"),
                coarse_dirt=sum(1 for x in cols if x["solid"] == "minecraft:coarse_dirt"),
                dirt=sum(1 for x in cols if x["solid"] == "minecraft:dirt"),
                stages=dict(stages), status=dict(c))


def load_regions(path=REGIONS):
    if not os.path.exists(path):
        return dict(regions=[], localUnits=[])
    root = nbtlib.load(path)
    data = root.get("data") or root
    out = dict(regions=[], localUnits=[])
    for r in data.get("regions") or []:
        succ = r.get("succession") or {}
        hist = r.get("history") or {}
        out["regions"].append(dict(
            identity=int(r["identityId"]), world=str(r["world"]),
            age=int(r["age"]), maturity=round(float(r["maturity"]), 5),
            state=str(r["state"]), stress=int(r["stress"]),
            lowTensionTicks=int(r["lowTensionTicks"]),
            chunks=[[int(c["x"]), int(c["z"])] for c in (r.get("chunks") or [])],
            history={k: int(hist.get(k, 0)) for k in
                     ("treesCut", "blocksMined", "firesStarted", "structuresBuilt",
                      "animalsKilled", "cropsHarvested")},
            succession=dict(
                stage=str(succ.get("stage", "HEALTHY")),
                degrade=round(float(succ.get("degrade", 0.0)), 4),
                recover=round(float(succ.get("recover", 0.0)), 4),
                ground=round(float(succ.get("ground", 0.0)), 4),
                veg=round(float(succ.get("veg", 0.0)), 4),
                regen=round(float(succ.get("regen", 0.0)), 4),
                stability=round(float(succ.get("stability", 0.0)), 4)),
        ))
    for u in data.get("localUnits") or []:
        eco = u.get("eco") or {}
        s = eco.get("s") or {}
        out["localUnits"].append(dict(
            world=str(u["world"]), x=int(u["x"]), z=int(u["z"]),
            disturbance=round(float(eco.get("dist", 0.0)), 4),
            type=str(eco.get("type", "")),
            stage=str(s.get("stage", "HEALTHY")),
            degrade=round(float(s.get("degrade", 0.0)), 4),
            recover=round(float(s.get("recover", 0.0)), 4),
            ground=round(float(s.get("ground", 0.0)), 4),
            veg=round(float(s.get("veg", 0.0)), 4),
            regen=round(float(s.get("regen", 0.0)), 4),
            stability=round(float(s.get("stability", 0.0)), 4)))
    return out


def polyline_distance(px, pz, pts):
    best = 1e9
    for (ax, az), (bx, bz) in zip(pts, pts[1:]):
        dx, dz = bx - ax, bz - az
        L2 = dx * dx + dz * dz
        if L2 == 0:
            d = math.hypot(px - ax, pz - az)
        else:
            t = max(0.0, min(1.0, ((px - ax) * dx + (pz - az) * dz) / L2))
            d = math.hypot(px - (ax + t * dx), pz - (az + t * dz))
        best = min(best, d)
    return best


if __name__ == "__main__":
    import json
    if len(sys.argv) > 1 and sys.argv[1] == "regions":
        print(json.dumps(load_regions(), indent=1)[:4000])
    elif len(sys.argv) > 1 and sys.argv[1] == "box":
        x0, z0, x1, z1 = map(int, sys.argv[2:6])
        a = analyze_box(x0, z0, x1, z1)
        print(json.dumps(summarize(a), indent=1))
    else:
        print("usage: roadstate.py regions | box x0 z0 x1 z1")
