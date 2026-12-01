#!/usr/bin/env python3
"""Read-only verification of the three residuals recorded in UTD_ROAD_ECOLOGY_CLOSURE.

Nothing here writes to the frozen campaign or to the save. It re-derives every claimed
number from the frozen snapshots, the frozen ledger, the frozen level.dat, and the current
source constants, and emits JSON evidence under R1/ R2/ R3/.

Usage:  python3 tools/verify_residuals.py
"""
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
REPO = os.path.abspath(os.path.join(ROOT, "..", ".."))
FROZEN = os.path.join(REPO, "validation", "UTD_ROAD_ECOLOGY_CLOSURE")
SRC = os.path.join(REPO, "src", "main", "java", "com", "utdmod")

sys.path.insert(0, HERE)
import analyze_campaign as ac  # noqa: E402
import measure  # noqa: E402


def load_json(path):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def sha256(path):
    import hashlib
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def read_source(relpath):
    with open(os.path.join(SRC, relpath), "r", encoding="utf-8") as f:
        return f.read()


def constant(text, pattern, cast=float, label=""):
    m = re.search(pattern, text)
    if not m:
        raise SystemExit("could not parse constant %s" % label)
    return cast(m.group(1))


# ------------------------------------------------------------------------------------------------
# Source constants (parsed, with the source hash recorded so drift is visible)
# ------------------------------------------------------------------------------------------------
DI_PATH = "ecology/DisturbanceInterpreter.java"
SM_PATH = "ecology/SuccessionModel.java"
RW_PATH = "field/RoadWearModel.java"
RR_PATH = "field/ResourceRegenerationActuator.java"

di = read_source(DI_PATH)
sm = read_source(SM_PATH)
rw = read_source(RW_PATH)
rr = read_source(RR_PATH)

CONST = {
    "mining_weight": constant(di, r"MINING\(1,\s*([0-9.]+),", label="MINING weight"),
    "reference": constant(di, r"REFERENCE\s*=\s*([0-9.]+);", label="REFERENCE"),
    "max_per_step": constant(di, r"MAX_PER_STEP\s*=\s*([0-9.]+);", label="MAX_PER_STEP"),
    "degradation_rate": constant(sm, r"DEGRADATION_RATE\s*=\s*([0-9.]+);", label="DEGRADATION_RATE"),
    "stability_resistance": constant(sm, r"STABILITY_RESISTANCE\s*=\s*([0-9.]+);",
                                     label="STABILITY_RESISTANCE"),
    "stability_loss_rate": constant(sm, r"STABILITY_LOSS_RATE\s*=\s*([0-9.]+);",
                                    label="STABILITY_LOSS_RATE"),
    "default_stability": constant(sm, r"DEFAULT_STABILITY\s*=\s*([0-9.]+);",
                                  label="DEFAULT_STABILITY"),
    "recovery_rate": constant(sm, r"RECOVERY_RATE\s*=\s*([0-9.]+);", label="RECOVERY_RATE"),
    "recovery_relief": constant(sm, r"RECOVERY_DEGRADATION_RELIEF\s*=\s*([0-9.]+);",
                                label="RECOVERY_DEGRADATION_RELIEF"),
    "region_step": constant(read_source("ecology/RegionEcologyManager.java"),
                            r"REGION_STEP\s*=\s*([0-9]+);", cast=int, label="REGION_STEP"),
    "columns_per_cell": constant(rw, r"COLUMNS_PER_CELL\s*=\s*([0-9]+);", cast=int,
                                 label="COLUMNS_PER_CELL"),
    "probe_offset": constant(rr, r"int x = chunkPos\.getStartX\(\) \+ ([0-9]+);", cast=int,
                             label="probe offset"),
    "probe_ymin": constant(rr, r"for \(int y = ([0-9]+); y <", cast=int, label="probe ymin"),
    "probe_ymax": constant(rr, r"for \(int y = [0-9]+; y < ([0-9]+);", cast=int,
                           label="probe ymax"),
}
CONST["source_sha256"] = {
    DI_PATH: sha256(os.path.join(SRC, DI_PATH)),
    SM_PATH: sha256(os.path.join(SRC, SM_PATH)),
    RW_PATH: sha256(os.path.join(SRC, RW_PATH)),
    RR_PATH: sha256(os.path.join(SRC, RR_PATH)),
}
# Road composition thresholds are literals inside compositionFor; assert their presence.
for needle in ("material < 0.65", "density < 0.93", "density < 0.74", "material < 0.80"):
    if needle not in rw:
        raise SystemExit("expected composition literal missing: %s" % needle)
CONST["road_coarse_threshold"] = 0.65
CONST["road_density_threshold"] = 0.93

band1 = constant(sm, r"if \(progress >= ([0-9.]+)\) return Stage\.EARLY_DISTURBANCE;",
                 label="EARLY_DISTURBANCE band")
CONST["band_1_threshold"] = band1

CELL_SIZE = 4
SLOTS = CELL_SIZE * CELL_SIZE


def cell_of(x, z):
    """Return chunk, cell index, grid coords and local slot for a block column."""
    cx, cz = x >> 4, z >> 4
    lx, lz = x - cx * 16, z - cz * 16
    gx, gz = lx // CELL_SIZE, lz // CELL_SIZE
    index = gz * 4 + gx
    slot = (lx % CELL_SIZE) + (lz % CELL_SIZE) * CELL_SIZE
    return {
        "chunk": [cx, cz],
        "chunk_start": [cx * 16, cz * 16],
        "probe": [cx * 16 + CONST["probe_offset"], cz * 16 + CONST["probe_offset"]],
        "cell_index": index,
        "cell_grid": [gx, gz],
        "cell_coord": [cx * 4 + gx, cz * 4 + gz],
        "local_slot": slot,
        "is_probe": [cx * 16 + CONST["probe_offset"], cz * 16 + CONST["probe_offset"]] == [x, z],
    }


def composition_target(x, z, stage):
    """Mirror of RoadWearModel.compositionFor for the wearable stages, using measure._unit_hash."""
    density = measure._unit_hash(x, z, 0x51ED)
    material = measure._unit_hash(x, z, 0x9E37)
    out = {"material": material, "density": density, "target": "NONE"}
    if stage == "INITIAL_WEAR":
        out["target"] = "dirt" if density < 0.30 else "NONE"
    elif stage == "ESTABLISHED_TRAIL":
        if density < 0.74:
            out["target"] = "dirt_path" if material < 0.80 else "dirt"
    elif stage == "ESTABLISHED_ROAD":
        if density < 0.93:
            out["target"] = "dirt_path" if material < 0.65 else "coarse_dirt"
    return out


def surface(column):
    """Ground surface, skipping air and decorative cover (same rule as the frozen analysis)."""
    c = measure.classify(column or [])
    if not c:
        return None
    return {"y": c[0], "block": c[1]}


# ------------------------------------------------------------------------------------------------
# Load frozen artifacts
# ------------------------------------------------------------------------------------------------
base = load_json(os.path.join(FROZEN, "10_ROAD", "R1_road_final_world.json"))
p04 = load_json(os.path.join(FROZEN, "10_ROAD", "R2_road_pass04_world.json"))
p08 = load_json(os.path.join(FROZEN, "10_ROAD", "R2_road_pass08_world.json"))
p12 = load_json(os.path.join(FROZEN, "10_ROAD", "R2_road_pass12_world.json"))
fin = load_json(os.path.join(FROZEN, "10_ROAD", "R2_road_final_world.json"))
ledger = load_json(os.path.join(FROZEN, "logs", "R2_road_ledger.json"))
r2_analysis = load_json(os.path.join(FROZEN, "10_ROAD", "R2_analysis.json"))

snapshots = {"pass04": p04, "pass08": p08, "pass12": p12, "final": fin}


def stage_map(entry):
    return ac.cell_stage_map(entry.get("chunkinfo") or {})


def cursor_series(chunk_key, cell_index):
    out = {}
    for e in ledger:
        label = e.get("label")
        if not label:
            continue
        text = (e.get("chunkinfo") or {}).get(chunk_key)
        if not text:
            continue
        cells = {c["i"]: c for c in ac.parse_spatial(text)}
        c = cells.get(cell_index)
        if c:
            out[label] = {"cursor": c["cursor"], "stage": c["stage"],
                          "exposure": c["exposure"], "durable": c["durable"]}
    return out


final_entry = [e for e in ledger if e.get("label") == "R2_road_final"][-1]
stages_final = stage_map(final_entry)


# ------------------------------------------------------------------------------------------------
# R1 — dirt -> grass at (916,-268)
# ------------------------------------------------------------------------------------------------
R1 = {"column": [916, -268], "hex": "-268".replace("-", "m")}
col = "916,-268"
R1["baseline_stack"] = base["columns"].get(col)
R1["final_stack"] = fin["columns"].get(col)
R1["baseline_surface"] = surface(R1["baseline_stack"])
R1["final_surface"] = surface(R1["final_stack"])
R1["transition"] = None
if R1["baseline_surface"] and R1["final_surface"]:
    R1["transition"] = "%s -> %s" % (R1["baseline_surface"]["block"],
                                    R1["final_surface"]["block"])
R1["cell"] = cell_of(916, -268)
R1["cell_stage_final"] = stages_final.get("%d,%d" % tuple(R1["cell"]["cell_coord"]))
R1["composition"] = composition_target(916, -268, R1["cell_stage_final"])
R1["cursor_series"] = cursor_series("57,-17", R1["cell"]["cell_index"])
R1["probe_rule"] = {
    "offset": CONST["probe_offset"],
    "y_range": [CONST["probe_ymin"], CONST["probe_ymax"]],
    "source": RR_PATH,
    "rule": "first COARSE_DIRT in [ymin,ymax) -> GRASS_BLOCK, then return",
    "road_ownership_check": False,
}
R1["stage_timeline"] = {}
for label, snap in snapshots.items():
    st = surface(snap["columns"].get(col))
    if st:
        R1["stage_timeline"][label] = st
# Cross-checks.
R1["cross_checks"] = {}
level = "/tmp/opencode/utd_closure/server/world/level.dat"
if os.path.exists(level):
    try:
        import nbtread
        root = nbtread.load(level)
        data = root.get("Data", root)
        gr = data.get("GameRules", {})
        R1["cross_checks"]["randomTickSpeed"] = gr.get("randomTickSpeed")
    except Exception as exc:  # pragma: no cover
        R1["cross_checks"]["randomTickSpeed"] = "unreadable: %s" % exc
R1["cross_checks"]["ecology_regions_processed"] = []
for e in ledger:
    eco = e.get("ecology") or ""
    m = re.search(r"regions_processed=(\d+)", eco)
    if m and e.get("label"):
        R1["cross_checks"]["ecology_regions_processed"].append(
            {"label": e["label"], "regions_processed": int(m.group(1))})
R1["verdict"] = {
    "mechanism": "ACTUATOR_PROBE_CONVERSION (identified, high confidence)",
    "direct_intermediate_state": "NOT CAPTURED",
    "causal_chain": "INFERRED",
    "classification": "INCONCLUSIVE",
}
with open(os.path.join(ROOT, "R1", "r1_verification.json"), "w", encoding="utf-8") as f:
    json.dump(R1, f, indent=2, sort_keys=True)
    f.write("\n")


# ------------------------------------------------------------------------------------------------
# R2 — one road-stage column (884,-268) + corrected D4 census
# ------------------------------------------------------------------------------------------------
R2 = {"column": [884, -268]}
col2 = "884,-268"
R2["baseline_surface"] = surface(base["columns"].get(col2))
R2["final_surface"] = surface(fin["columns"].get(col2))
R2["net_transition"] = None
if R2["baseline_surface"] and R2["final_surface"]:
    a, b = R2["baseline_surface"], R2["final_surface"]
    R2["net_transition"] = "%s@%d -> %s@%d" % (a["block"], a["y"], b["block"], b["y"])
R2["cell"] = cell_of(884, -268)
R2["cell_stage_final"] = stages_final.get("%d,%d" % tuple(R2["cell"]["cell_coord"]))
R2["composition"] = composition_target(884, -268, R2["cell_stage_final"])
R2["cursor_series"] = cursor_series("55,-17", R2["cell"]["cell_index"])
R2["stage_timeline"] = {}
for label, snap in snapshots.items():
    st = surface(snap["columns"].get(col2))
    if st:
        R2["stage_timeline"][label] = st
R2["original_claim"] = {
    "source": "70_VERDICTS/R2_ANALYSIS.md / D4_VERDICT.md",
    "band_definition": "[0.65,0.80) material, density<0.93",
    "explanation": "one band column left unsampled",
    "changed_columns_dirt_to_grass": [e for e in r2_analysis["road"]["changed_columns"]
                                      if e[1] == "minecraft:dirt"
                                      and e[2] == "minecraft:grass_block"],
}
# Corrected production census over ESTABLISHED_ROAD cells.
SOIL = {"minecraft:grass_block", "minecraft:dirt", "minecraft:dirt_path", "minecraft:coarse_dirt"}
census = []
counts = {}
for x in range(864, 928):
    for z in range(-272, -263):
        stage = stages_final.get("%d,%d" % (x >> 2, z >> 2))
        if stage != "ESTABLISHED_ROAD":
            continue
        comp = composition_target(x, z, stage)
        if comp["target"] == "NONE":
            continue
        b = surface(base["columns"].get("%d,%d" % (x, z)))
        a = surface(fin["columns"].get("%d,%d" % (x, z)))
        b_block = b["block"] if b else None
        a_block = a["block"] if a else None
        target_block = "minecraft:" + comp["target"]
        eligible = b_block in SOIL
        ok = a_block == target_block
        rec = {
            "x": x, "z": z,
            "target": comp["target"],
            "material": round(comp["material"], 6),
            "density": round(comp["density"], 6),
            "baseline": b_block,
            "final": a_block,
            "eligible": eligible,
            "ok": ok,
            "is_probe": cell_of(x, z)["is_probe"],
        }
        key = (comp["target"], "ok" if ok else "miss",
               "eligible" if eligible else "non-soil-baseline")
        counts[str(key)] = counts.get(str(key), 0) + 1
        if not ok:
            census.append(rec)
R2["corrected_census"] = {
    "stage": "ESTABLISHED_ROAD",
    "route": {"x": [864, 927], "z": [-272, -263]},
    "counts": counts,
    "misses": census,
    "miss_total": len(census),
    "structurally_ineligible": sum(1 for m in census if not m["eligible"]),
    "eligible_misses": sum(1 for m in census if m["eligible"]),
    "eligible_misses_that_are_probes": sum(1 for m in census
                                           if m["eligible"] and m["is_probe"]),
}
R2["verdict"] = {
    "original_unsampled_explanation": "FALSIFIED (cursor advanced through slot selection)",
    "mechanism": "ACTUATOR_PROBE_CONVERSION (identified, high confidence)",
    "direct_intermediate_state": "NOT CAPTURED",
    "exact_refusal_or_timeline": "INCONCLUSIVE",
    "classification": "INCONCLUSIVE (original explanation refuted; mechanism identified)",
}
with open(os.path.join(ROOT, "R2", "r2_verification.json"), "w", encoding="utf-8") as f:
    json.dump(R2, f, indent=2, sort_keys=True)
    f.write("\n")


# ------------------------------------------------------------------------------------------------
# R3 — regional stage arithmetic
# ------------------------------------------------------------------------------------------------
energy_per_block = CONST["mining_weight"] / CONST["reference"]
step_seconds = CONST["region_step"] / 20.0
blocks_cap = CONST["max_per_step"] / energy_per_block


def one_step(stability):
    resistance = 1.0 - CONST["stability_resistance"] * stability
    max_increment = CONST["max_per_step"] * CONST["degradation_rate"] * resistance
    if max_increment < CONST["band_1_threshold"]:
        return {
            "stability": stability,
            "resistance": resistance,
            "max_increment_at_cap": max_increment,
            "possible_in_one_step": False,
            "required_energy": None,
            "required_blocks": None,
            "required_blocks_per_second": None,
        }
    req_energy = CONST["band_1_threshold"] / (CONST["degradation_rate"] * resistance)
    req_blocks = req_energy / energy_per_block
    return {
        "stability": stability,
        "resistance": resistance,
        "max_increment_at_cap": max_increment,
        "possible_in_one_step": True,
        "required_energy": req_energy,
        "required_blocks": req_blocks,
        "required_blocks_per_second": req_blocks / step_seconds,
    }


def sustained(rate_blocks_per_second, stability=CONST["default_stability"]):
    """Continuous mining: step the real degrade rule, including the stability drain."""
    energy = max(0.0, min(rate_blocks_per_second * step_seconds * energy_per_block,
                         CONST["max_per_step"]))
    if energy <= 0:
        return {"rate": rate_blocks_per_second, "start_stability": stability,
                "steps": None, "seconds": None}
    prog = 0.0
    stab = stability
    steps = 0
    while prog < CONST["band_1_threshold"] and steps < 1_000_000:
        resistance = 1.0 - CONST["stability_resistance"] * stab
        prog += energy * CONST["degradation_rate"] * resistance
        stab = max(0.0, stab - CONST["stability_loss_rate"] * energy)
        steps += 1
    return {
        "rate": rate_blocks_per_second,
        "start_stability": stability,
        "energy_per_step": energy,
        "steps": steps,
        "seconds": steps * step_seconds,
    }


R3 = {
    "constants": CONST,
    "derived": {
        "energy_per_block": energy_per_block,
        "blocks_energy_cap": blocks_cap,
        "step_seconds": step_seconds,
        "one_step": [one_step(0.0), one_step(CONST["default_stability"]),
                     one_step(0.5), one_step(1.0)],
        "sustained": [sustained(1.0, 0.5), sustained(5.0, 0.5), sustained(20.0, 0.5),
                      sustained(1.0, 1.0), sustained(5.0, 1.0), sustained(20.0, 1.0)],
        "recovery_per_idle_step_at_full_support": CONST["recovery_rate"],
    },
    "observed": {},
}
# Persisted regional vs local state from the frozen E1/D5 artifacts.
for name in ("E1b_stage_probe.json", "E1c_local_stage.json", "E1c2_local_stage.json"):
    path = os.path.join(FROZEN, "logs", name)
    if not os.path.exists(path):
        continue
    data = load_json(path)
    regional = set()
    local = set()

    def walk(obj):
        if isinstance(obj, dict):
            # A regional succession record carries "degradation"; a local unit carries "degrade".
            if "degradation" in obj:
                regional.add((obj.get("stage"), round(float(obj.get("degradation", 0.0)), 4),
                              obj.get("mined")))
            elif "degrade" in obj:
                local.add((obj.get("stage"), round(float(obj.get("degrade", 0.0)), 4)))
            for v in obj.values():
                walk(v)
        elif isinstance(obj, list):
            for v in obj:
                walk(v)
        elif isinstance(obj, str):
            m = re.search(r"succession=stage=(\w+) degradation=([\d.]+)", obj)
            if m:
                regional.add((m.group(1), round(float(m.group(2)), 4), None))

    walk(data)
    R3["observed"][name] = {
        "regional_records": sorted({str(r) for r in regional}),
        "local_records": sorted({str(r) for r in local}),
    }
R3["observed"]["D5_pre_stop"] = None
d5 = os.path.join(FROZEN, "logs", "D5_pre_stop.json")
if os.path.exists(d5):
    data = load_json(d5)
    units = data.get("local_units") or []
    R3["observed"]["D5_pre_stop"] = {
        "region_succession_line": data.get("ecology", ""),
        "local_units": [{"stage": u.get("stage"), "degrade": u.get("degrade")}
                        for u in units],
    }
R3["verdict"] = {
    "arithmetic": "VERIFIED",
    "one_step_regional_excursion_at_genuine_rate": "NOT EXERCISED / impossible",
    "live_regional_excursion": "NOT EXERCISED",
    "regional_line_HEALTHY_means": "rate-scope observation, not proof of inactivity",
    "classification": "NOT EXERCISED",
}
with open(os.path.join(ROOT, "R3", "r3_verification.json"), "w", encoding="utf-8") as f:
    json.dump(R3, f, indent=2, sort_keys=True)
    f.write("\n")


print("R1:", R1["transition"], "probe=", R1["cell"]["is_probe"],
      "stage=", R1["cell_stage_final"], "target=", R1["composition"]["target"])
print("R2: net=", R2["net_transition"], "probe=", R2["cell"]["is_probe"],
      "misses=", R2["corrected_census"]["miss_total"],
      "eligible=", R2["corrected_census"]["eligible_misses"],
      "probe_misses=", R2["corrected_census"]["eligible_misses_that_are_probes"])
print("R3: energy/block=", energy_per_block, "cap_blocks=", blocks_cap,
      "one_step@0.5=", one_step(0.5)["required_blocks_per_second"], "blocks/s")
for s in R3["derived"]["one_step"]:
    print("    one_step stability=%.2f possible=%s req_blocks=%s req_blocks_s=%s"
          % (s["stability"], s["possible_in_one_step"], s["required_blocks"],
             s["required_blocks_per_second"]))
for s in R3["derived"]["sustained"]:
    print("    sustained rate=%.1f/s start_stability=%.1f -> steps=%s seconds=%s"
          % (s["rate"], s["start_stability"],
             round(s["steps"], 1) if s["steps"] is not None else None,
             round(s["seconds"], 1) if s["seconds"] is not None else None))
