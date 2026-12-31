# Telemetry and recovery

**Evidence level:** Fabric-server-tested and causally validated — 80 trials with durable JSONL.

---

## Verified behaviours

**Durable JSONL output.** Every trial produced 43–51 JSONL records written via `FileChannel`
with `force(true)` after each append. Standard trials produced 47 records; C_RELAY_DELAYED
produced 47; C_RELAY_IRRELEVANT produced 51 (extra relay pulse events). All sequence numbers
were unique within each trial.

**Static init fix.** The `TaskDTelemetry` singleton crashed on the first production restart
because the `Gson` static field was declared after the singleton field, causing the constructor's
ledger-scan to run before Gson was available. The fix moved the `Gson` declaration before the
singleton field. A regression check confirmed the server booted cleanly against an existing
ledger after the fix.

**Restart abort.** On `SERVER_STARTED`, the singleton scans the ledger for unfinished trial IDs
and marks them `abort_not_resume`. The pre-cohort smoke confirmed this produced one
`abort_not_resume` record for the interrupted trial and that the same trial ID was rejected on
re-use. This path was not triggered during the main cohort (each trial used a fresh world).

**Trial ID uniqueness.** `start` checks `hasTrialInitialization(trialId)` before accepting any
trial. No duplicate trial IDs were accepted.

**Telemetry event coverage per trial.** Each trial ledger contained:
`trial_initialized`, `a0_contribution` (×5), `substrate_published` (×multiple),
`a1_observation`, `a1_decision`, `relay_contribution`, `a2_observation`, `a2_decision`,
`objective_state`, `action_requested`, `action_executed`, `outcome`, `cleanup`.

**No silent loss.** The cohort CSV was produced from raw trial ledgers. The validator rejected
any trial with missing required events before writing its row.

---

## Not tested

- Disk-full condition during telemetry write
- Concurrent writers
- Shutdown write failure mid-episode (SERVER_STOPPING handler flushes synchronously; not
  stress-tested)

---

## Evidence classification

| Level | Status |
|-------|--------|
| Implemented | ✓ |
| Compiled | ✓ |
| Unit-tested | ✓ |
| Fabric-server-tested | ✓ 80 trials, durable JSONL confirmed |
| Causally validated | ✓ |
| Not tested | Disk-full; concurrent writers; shutdown write failure |

---

## Evidence locations

- `simulation_lab/marl_phase6e/results/raw_trials/` — per-trial JSONL ledgers
- `simulation_lab/marl_phase6e/results/server_restart_failure_before_fix.log`
- `simulation_lab/marl_phase6e/results/server_restart_failure_before_fix.txt`
- `simulation_lab/marl_phase6e/results/telemetry_disposable_fabric.jsonl`
