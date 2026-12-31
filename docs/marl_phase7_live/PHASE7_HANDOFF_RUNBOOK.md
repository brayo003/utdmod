# Phase 7 — Handoff Runbook

**Date:** 2026-12-31
**Branch:** `defect-correction-baseline`
**HEAD:** `e53085c67f42781486e11a26072510215a1b7fcd`
**Repository:** `/home/lenovo/Git/new_world`

This runbook describes how to reproduce and audit the Phase 7 evidence. It is not an
authorization to commit, push, modify frozen models or substrate math, or erase
historical evidence.

## 1. Current verified state (end of Phase 7)

- Build: `./gradlew build` passed **1782 tests, 0 failures, 0 errors, 0 skipped**
  (`simulation_lab/marl_phase7_live/results/unit_test_summary.txt`).
- Built artifact: `build/libs/utdmod-1.4.0-road-ecology.jar`
  SHA-256 `c3de53ad3d07e12a7e04fda95318e795c572cf32fcc0cf4a1c3af887a0d645db`.
- Disposable Task D server overlay JAR:
  `/tmp/utd-marl-phase7-server/mods/utdmod-1.4.0-road-ecology.jar`
  SHA-256 `ae6080433fadb650d545e1cd6f7c0a8e7254bfc071fb958bd98f2da9025b6189`.
- Frozen Task D model checkpoints: **20/20** matched the Phase 7 baseline manifest
  before and after the cohort; no model was retrained or edited. Hashes are in
  `results/frozen_model_hashes_before.txt` and `results/frozen_model_hashes_after.txt`
  (or the cohort final check log).
- No production source, mathematical substrate, frozen model, build file, or historical
  evidence was modified. Only new Phase 7 scripts, evidence and reports were added.
- Task D and skeleton controller conclusions and gates are in
  `PHASE7_DECISION_REPORT.md`. Do not restate a stronger claim than that report records.

## 2. Phase 7 evidence inventory

All new evidence is under `simulation_lab/marl_phase7_live/`:

- `results/raw_trials/`: 80 per-trial JSONL slices from the fresh-world cohort.
- `results/server_logs/`: 80 matching disposable server logs.
- `results/phase7_fabric_cohort_seed_level_<run_id>.csv`: 80 trial rows.
- `results/phase7_fabric_cohort_run_<run_id>.txt`: run summary.
- `results/phase7_headless_cohort_stdout.log`: cohort stdout.
- `results/phase7_master_events.jsonl`: master Task D telemetry ledger copied from the
  disposable server after cohort completion.
- `results/phase7_cohort_audit.json/.txt`: independent completeness/raw/Phase 6E
  comparison audit.
- `results/phase7_independent_statistics.json`: independent paired statistics.
- `results/phase7_skeleton_smoke.json`: Arm B smoke plus recovered/disabled profiles.
- `results/phase7_config_isolation_matrix.json`: 2×2 Task D × skeleton isolation matrix.
- `results/phase7_restart_telemetry.json/.jsonl`: restart, hard-kill, recovery and ID
  refusal evidence.
- `results/live/`: live dedicated-server/client logs, screenshots, command transcripts,
  live taskd/skeleton JSON records, ledger copies, and runtime deployment backup record.

Reports are under `docs/marl_phase7_live/` (all 18 required filenames).

## 3. Re-run auxiliary runtime checks

Auxiliary disposable server path: `/tmp/utd-marl-phase7-aux`, ports `25586`/`25596`,
RCON password `phase7-disposable-2026`. Ensure no JVM is listening on the aux ports
before starting; the helper scripts manage server start/stop.

```bash
bash simulation_lab/marl_phase7_live/prepare_aux_server.sh
python3 simulation_lab/marl_phase7_live/run_skeleton_smoke.py
python3 simulation_lab/marl_phase7_live/run_config_isolation.py
python3 simulation_lab/marl_phase7_live/run_restart_telemetry.py
```

Do not reuse the cohort server path for auxiliary checks. The auxiliary ledger is
cumulative across profiles; filter by trial ID when counting.

## 4. Reproduce the 80-trial headless Task D cohort

The disposable Task D server is `/tmp/utd-marl-phase7-server` (game port `25585`,
RCON `25595`, password `phase7-disposable-2026`, fixed disposable seed `6819006`).
Never run this against the live runtime server.

```bash
# 1. Rebuild only if needed; verify artifact hash matches baseline/report.
./gradlew build --offline --no-daemon
sha256sum build/libs/utdmod-1.4.0-road-ecology.jar

# 2. Prepare a fresh disposable server copy (refuses to overwrite a running config;
#    use a new path if preserving the existing /tmp evidence server is required).
bash simulation_lab/marl_phase7_live/prepare_disposable_server.sh true false

# 3. Plan first (no server launched), then execute explicitly if ready.
python3 simulation_lab/marl_phase7_live/run_taskd_cohort.py
python3 simulation_lab/marl_phase7_live/run_taskd_cohort.py --execute

# 4. After the runner finishes, run the independent audit and statistics with the
#    generated run-specific filenames:
python3 simulation_lab/marl_phase7_live/verify_phase7_cohort.py \
  --csv simulation_lab/marl_phase7_live/results/phase7_fabric_cohort_seed_level_<run_id>.csv
python3 simulation_lab/marl_phase7_live/analyze_cohort.py \
  simulation_lab/marl_phase7_live/results/phase7_fabric_cohort_seed_level_<run_id>.csv
python3 simulation_lab/marl_phase7_live/recalculate_stats.py \
  simulation_lab/marl_phase7_live/results/phase7_fabric_cohort_seed_level_<run_id>.csv \
  simulation_lab/marl_phase7_live/results/phase7_independent_statistics.json \
  simulation_lab/marl_phase7_live/results/raw_trials
```

The cohort refuses to start if frozen model hashes drift, if the disposable config
does not enable Task D/telemetry and disable skeleton, or if a disposable server is
already listening. Every trial uses a unique `level-name`. Preserve failed trials as
failed evidence; never relabel them as complete or zeros.

If a first-pass trial fails before trial initialization (for example a server-startup
timeout under host load), the original failed row/log stays in place and the cell is
adjudicated with a fresh-world same-seed/same-condition replacement while the cohort
server is stopped:

```bash
python3 simulation_lab/marl_phase7_live/run_replacement_trial.py \
  --csv simulation_lab/marl_phase7_live/results/phase7_fabric_cohort_seed_level_<run_id>.csv \
  --condition <CONDITION> --seed <SEED> \
  --trial-id phase7_<run_id>_replacement_<seed>_<condition_lower>
```

The replacement adds its outcome to the `_adjudicated.csv` (for multiple failures,
pass the current adjudicated CSV to the next replacement) and writes a per-cell
`phase7_cohort_replacement_<run_id>_<seed>_<condition>.json` record. Run the audit,
analysis and statistics against the adjudicated CSV, and pass every replacement JSON
to `generate_phase7_report_sections.py` with repeated `--replacement-json` flags.

## 5. Reproduce live validation (gameplay protocol §10–§12)

Read `gameplay_protocol.md` §10–§12 before any live run. Use only the repo-local
runtime server and client:

- Server: `analysis/AWE_LIVE_VALIDATION/runtime/server`, started with
  `./start_server.sh <log>`; RCON `127.0.0.1:25575` password `awelive`.
- Client: `analysis/AWE_LIVE_VALIDATION/runtime/launch_client_local.py` with
  `DISPLAY=:0 UTD_SERVER=localhost:25565 UTD_USERNAME=Dev`, window `854x480`.
- Existing runtime JARs and `server.properties` were backed up with suffix
  `.bak-pre-phase7-20261231`; see `results/live/phase7_live_runtime_backup.json`.
  Restore them after live validation if the runtime must be left in its pre-Phase-7
  state (see §6 below).
- Live validation used fresh worlds named `world_phase7_live_*` at level seed
  `20261205` and did not modify existing worlds.

Commands used for the reduced live validation plan:

```bash
# Live Task D paired conditions (fresh world per condition; B_SHARED also runs the
# client-close/resume test when --resume-test is passed).
python3 simulation_lab/marl_phase7_live/run_live_taskd.py \
  --condition B_SHARED --seed 4105 \
  --world-name world_phase7_live_taskd_b_shared_20261231_r2 \
  --level-seed 20261205 --resume-test
python3 simulation_lab/marl_phase7_live/run_live_taskd.py \
  --condition D_RELAY_WRONG --seed 4105 \
  --world-name world_phase7_live_taskd_d_relay_wrong_20261231 \
  --level-seed 20261205

# Live Arm B skeleton probe with the joined player as target.
python3 simulation_lab/marl_phase7_live/run_live_skeleton.py \
  --world-name world_phase7_live_skeleton_20261231 --level-seed 20261205
```

Each runner starts its own server/client, records initial focus and spawn
screenshots, applies the mandatory setup, verifies spawn baseline, runs the live
commands, copies logs/ledgers/screenshots under `results/live/`, and stops its
server/client before exiting. Check `ps` for leftover `FabricServerLauncher`/`KnotClient`
and RCON responses before starting another live run.

**Important live-run caveat:** the first B_SHARED attempt
(`world_phase7_live_taskd_b_shared_20261231`) failed in the Phase 7 harness join-wait
check because the client log does not contain the server-side "Dev joined the game"
line even though the player joined. Its logs and failed JSON are preserved; it is not
counted as a live trial. The fixed wait check uses RCON `list` plus client connection
evidence and records the server join line. The replacement fresh-world run is the
`..._r2` world.

### Live runtime restoration

After all live validation finishes, restore the pre-Phase-7 runtime files if leaving
the historical runtime unchanged is desired:

```bash
R=analysis/AWE_LIVE_VALIDATION/runtime
cp -p "$R/server/mods/utdmod-1.4.0-road-ecology.jar.bak-pre-phase7-20261231" \
      "$R/server/mods/utdmod-1.4.0-road-ecology.jar"
cp -p "$R/client_utd/mods/utdmod-1.4.0-road-ecology.jar.bak-pre-phase7-20261231" \
      "$R/client_utd/mods/utdmod-1.4.0-road-ecology.jar"
cp -p "$R/server/server.properties.bak-pre-phase7-20261231" \
      "$R/server/server.properties"
```

Record the post-restore SHA-256 values and then verify they match the pre-run backup
hashes in `results/live/phase7_live_runtime_backup.json`. Do not delete existing or
newly created `world_phase7_live_*` worlds unless explicitly authorized; they are
evidence worlds.

## 6. Verification checklist

```bash
git status --short                 # expect only untracked Phase 7 dirs
git rev-parse HEAD                 # e53085c67f42781486e11a26072510215a1b7fcd
sha256sum build/libs/utdmod-1.4.0-road-ecology.jar
python3 simulation_lab/marl_phase7_live/verify_phase7_cohort.py --csv <csv>
python3 -m py_compile simulation_lab/marl_phase7_live/*.py
```

Confirm all 18 report filenames exist under `docs/marl_phase7_live/`, all live
processes are stopped, and `PHASE7_DECISION_REPORT.md` gates match the evidence.
Do not commit or push unless a later instruction explicitly authorizes it.
