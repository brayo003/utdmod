# Evidence index

Campaign: `UTD_ECOLOGICAL_VISUAL_20261117`

This directory contains evidence from **two different candidate builds**. They must not be
conflated. Everything whose name begins with `phase0_` or `phase1_` belongs to the **rejected
pre-fix candidate**; everything whose name begins with `phaseA` belongs to the **final
candidate**. `raw/PRE_FIX_FLOWERS_r.-1.-1.mca` is also pre-fix.

| Candidate | SHA-256 | Run world | Result |
|---|---|---|---|
| Pre-fix (rejected) | `941382951eb1409df0683e9d0a906841ab89d74cc91ad89f8586d937898dce20` | `/tmp/opencode/utd_visual/server/world` | spatial behaviour good, flower preservation **FAIL** |
| Final | `899a62e7d97e2208d9a48405a97003b55f66233cc089d63922be0c2781c45d76` | `/tmp/opencode/utd_visual/server/world_fixed` | full run, all delivered criteria PASS |

All integrity hashes are in `EVIDENCE_MANIFEST.sha256` (generated over every file in this
directory except the manifest itself).

---

## 1. Documents

| File | Purpose |
|---|---|
| `IMPLEMENTATION_REPORT.md` | what was built, what changed, limitations |
| `ECOLOGICAL_VISUAL_ARCHITECTURE.md` | architecture, fields, causality, palette, scheduling |
| `ECOLOGICAL_VISUAL_STATE_MAPPING.md` | every transformation with the eight required facts |
| `VISUAL_GAMEPLAY_EXPERIMENTS.md` | gameplay method, phases, measured results, confounds |
| `PERFORMANCE_REPORT.md` | measured runtime cost and 20 TPS evidence |
| `ACCEPTANCE_MATRIX.md` | engineering vs gameplay verdicts, not-exercised items |
| `PRE_FIX_FLOWER_DEFECT.md` | the defect found in the predecessor build and its repair |
| `EVIDENCE_INDEX.md` | this file |
| `EVIDENCE_MANIFEST.sha256` | SHA-256 of every other file here |

`logs/ENGINEERING_EVIDENCE.txt` holds the pre-change record addenda, candidate/source hashes,
suite totals and the pinned-reference result.

---

## 2. Pre-fix candidate `94138295…` (do not use for final verdicts)

| File(s) | Content |
|---|---|
| `measurements/phase0_baseline.json` | untouched-world snapshot, 80×80 box |
| `measurements/phase0_baseline_summary.json` | composition/patch/refuge analysis of the baseline |
| `measurements/phase0_baseline_map.png` | rendered top-down map of the baseline |
| `measurements/phase1_disturbance.json` | snapshot after one genuine mining burst |
| `measurements/phase1_disturbance_summary.json` | analysis showing 2 flower columns lost |
| `measurements/phase1_disturbance_map.png` | rendered map after the burst |
| `measurements/phase1_disturbance_telemetry.json` | ecology + perf + player telemetry at capture |
| `screenshots/phase0_baseline_center_north.png` | baseline view, centre facing north |
| `screenshots/phase0_baseline_center_east.png` | baseline view, centre facing east |
| `screenshots/phase1_disturbance_south_rim_north.png` | after burst, south rim facing north |
| `screenshots/phase1_disturbance_west_rim_east.png` | after burst, west rim facing east |
| `screenshots/phase1_disturbance_centre_north.png` | after burst, centre facing north |
| `raw/PRE_FIX_FLOWERS_r.-1.-1.mca` | region file containing both destroyed flower columns |

The pre-fix world itself is preserved at `/tmp/opencode/utd_visual/server/world` and was not
modified after the defect was found.

---

## 3. Final candidate `899a62e7…` (authoritative)

### 3.1 Measurements (per phase)

Each phase has four files: `<label>.json` (raw column stacks), `<label>_summary.json`
(composition/patch/refuge analysis), `<label>_map.png` (rendered map) and
`<label>_telemetry.json` (ecology/perf/player telemetry).

| Label | Meaning |
|---|---|
| `phaseA0_baseline` | untouched fresh world, no regions |
| `phaseA1_light` | after first mining burst |
| `phaseA2_heavy` | after second burst (peak degradation) |
| `phaseA3_recovery_early` | shortly after mining stopped |
| `phaseA3_recovery_late` | after ~3 further minutes of recovery |
| `phaseA4_renewed` | after third burst on the recovered area (loaded run, 911 s) |
| `phaseA5_reload1` | after server restart 1, no region active |
| `phaseA6_reload2` | after server restart 2, no region active |

### 3.2 Screenshots (per phase, three fixed viewpoints)

`phaseA{0,1,2,3_recovery_early,3_recovery_late,4_renewed}_{south_rim_north,west_rim_east,centre_north}.png`

All at real ground height read from the saved world; camera teleport only.

### 3.3 Tools (read-only measurement and control)

| File | Purpose |
|---|---|
| `tools/rcon.py` | RCON client |
| `tools/control.py` | window focus, chat/Baritone input, F2 screenshots, RCON helpers |
| `tools/stage.py` | ground-height reader and staging helpers |
| `tools/measure.py` | saved-world column snapshot and diff |
| `tools/plot_analysis.py` | composition, patch and refuge analysis + map render |
| `tools/phase_capture.py` | one-phase telemetry + snapshot + screenshots + analysis |
| `tools/site_scan.py`, `tools/anvil.py`, `tools/nbtread.py` | Anvil/NBT readers |
| `tools/launch_client.py` | client launcher |
| `tools/run_ecology.py`, `tools/run_road.py`, `tools/run_road2.py`, `tools/analyze_*.py`, `tools/probe_*.py`, `tools/preflight.py` | earlier campaign helpers retained for provenance |

### 3.4 Client logs

`tools/logs/` contains rolling client logs captured by the launcher (`latest.log` and dated
gzip archives). The final run's server-side console logs live outside this directory:
`/tmp/opencode/utd_visual/logs/server_console_fixed{1,2,3}.log` and
`client_console_fixed1.log`. They are referenced but **not copied here**, because they are large
and remain available at their original paths; the manifest covers only files inside this
campaign directory.

---

## 4. What is deliberately absent

| Absent item | Why |
|---|---|
| `source/` and `worldsnapshots/` contents | placeholder directories; the authoritative source is the repository, and world snapshots are the `phaseA*.json` files |
| Full server console logs | kept at `/tmp/opencode/utd_visual/logs/`, referenced above |
| Any pre-fix result in the final verdicts | pre-fix is FAIL and is kept separate on purpose |
| Any value for canopy deterioration | canopy is NOT IMPLEMENTED; no file claims otherwise |

No file in this directory was produced by modifying the frozen prior campaign
`validation/UTD_ROAD_ECOLOGY_CLOSURE/`, whose manifest remains
`37f02b257669cfc52138bb06837721cc54fe53772591f97585ad00a58cba703f`.
