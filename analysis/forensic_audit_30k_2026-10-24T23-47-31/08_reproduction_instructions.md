# Reproduction Instructions
## Audit of Run 2026-10-24T23-47-31

---

## What Cannot Be Fully Reproduced

The original run cannot be exactly reproduced because:
1. `git_commit=unknown` in run metadata — source revision is unknown.
2. Working tree at time of analysis is DIRTY.
3. TTL pruning (`pruneInactive()`) uses `System.currentTimeMillis()` — nondeterministic.
4. Ecology block mutations use `world.random` — seed-dependent but tied to world state.

**The substrate field itself is declared deterministic** for fixed bot seed (0) and world seed (42069), meaning the A/M/D/B trajectories should reproduce given matching source and parameters.

---

## Reproducing the Audit Analysis (This Report)

```bash
# 1. Ensure the summary zip is extracted
mkdir -p /tmp/utd_audit_30k
cd /tmp/utd_audit_30k
unzip -n /home/lenovo/Git/new_world/utd_session_30k_summary.zip

# 2. Run the audit script (reads all input files, writes output)
cd /home/lenovo/Git/new_world
python3 analysis/forensic_audit_30k_2026-10-24T23-47-31/audit_phase1_to_10.py

# 3. Output is written to:
#    analysis/forensic_audit_30k_2026-10-24T23-47-31/
```

**Requirements:** Python 3.8+, standard library only (json, collections, statistics, math, pathlib, hashlib). No external packages needed.

**Expected outputs (deterministic):**
- `01_run_inventory.json`
- `03_equation_verification.json`
- `04_telemetry_reconstruction.json`
- `05_interpretation_actuator_audit.json`
- `06_telemetry_integrity.json`
- `07_claim_verdicts.json`
- `MANIFEST.json`

SHA-256 hashes of outputs will vary if the input files differ. See `MANIFEST.json` for hashes of the inputs used during this audit.

---

## Running the Test Suite

```bash
cd /home/lenovo/Git/new_world
./gradlew test
```

Expected: BUILD SUCCESSFUL, 197 tests, 0 failures, 0 errors.

Note: Tests run against current working tree. Ensure tree is at the same state as analysis if comparing results.

---

## Re-running the Experiment (Not Recommended for Audit)

To run a new experiment with identical configuration:

```bash
cd /home/lenovo/Git/new_world

# Ensure world is in the expected state (world_seed=42069)
# Review run/server.properties for seed

./gradlew runServer
```

Then connect as a bot with seed=0 and run for 30,414+ ticks with mixed mining/movement activity. The exact perturbation sequence will differ unless the bot path is deterministically reproduced.

**Required instrumentation changes before re-running (to fix known defects):**
1. Log actual mining impulse magnitude in `ResearchPerturbationBridge.applyMiningPerturbation()`.
2. Capture `git rev-parse HEAD` at experiment start and write to metadata.
3. Define consistent actuator success semantics (distinguish packet-sends from world-state changes).

---

## Input File Checksums (used in this audit)

See `MANIFEST.json` for SHA-256 hashes of all input files. The primary input is:

```
run/logs/utd_experiments/2026-10-24T23-47-31/experiment.jsonl
```

Do not modify this file. All analysis operates read-only on the original telemetry.
