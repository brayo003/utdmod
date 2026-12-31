# Phase 7 — Telemetry and Recovery Report

**Date:** 2026-12-31
**Evidence:** `simulation_lab/marl_phase7_live/results/phase7_restart_telemetry.json`,
`results/phase7_restart_telemetry.jsonl`, `results/raw_trials/`,
`results/phase7_cohort_audit.json/.txt`, `results/live/`.

## 1. Telemetry design verified in source

- Task D telemetry is synchronous JSONL at `utd_logs/taskd/events.jsonl`. Each record is an
  envelope with `event_sequence`, `timestamp_utc`, and `experiment_id`, written under an
  exclusive file lock with `FileChannel.force(true)`. A failed write remains in `pending`/
  `failedRecords` and raises an explicit error rather than silently dropping data.
- Sequence allocation recovers the last complete line on startup; an incomplete trailing
  line is truncated (tail recovery) before appending, and sequence numbers are continued
  across restarts rather than reset.
- `TaskDTelemetry.markUnfinishedTrialsInterrupted` scans `trial_initialized` records not
  followed by `outcome` or `trial_interrupted` on `SERVER_STARTED`, and writes
  `trial_interrupted` with `recovery_policy=abort_not_resume`. No episode is resumed.
- Trial IDs with a durable `trial_initialized` record cannot be started again; retirement is
  allowed only after a durable `outcome` exists.
- Per-trial contract validation in the cohort runner checks: exactly one
  `trial_initialized`/`outcome`; two observations (A1/A2) and two decisions
  (RELAY/DECIDER); 10-D observation equality between logged observation and inference input;
  no `hidden_bit` in observations; valid normalized 3-action probabilities; effective action
  equals outcome action; A0 publication ordering; condition-specific relay ordering/counts;
  exactly one `action_executed` matching outcome objective/world state; unique sequence
  numbers.

## 2. Restart and kill recovery evidence

From `phase7_restart_telemetry.json` (auxiliary server, Task D enabled, skeleton disabled):

- **Graceful restart:** Trial A's outcome was present exactly once after restart; ledger
  events persisted; `inspect A` showed all three entity roles with persisted model identity
  and operation counts (`PRODUCER operations=5`, `RELAY operations=4`, `DECIDER operations=1`).
- **Trial ID refusal:** Reusing completed trial A or interrupted trial C as a start ID was
  refused with `trial id already appears in durable telemetry and cannot be reused`.
- **Mid-episode hard kill:** Trial C had durable `trial_initialized` and no outcome before
  `kill -9` of the server JVM. On the next boot, exactly one `trial_interrupted` was recorded
  with `recovery_policy=abort_not_resume` and `reason=server_restart_detected_abort_not_resume`;
  C's outcome count remained 0.
- **Post-recovery new trial:** Trial D executed and produced one durable outcome; final
  ledger had 191 events with 191 unique sequence numbers, and outcome counts A=1, B=1, C=0,
  D=1.
- **Validation correction:** An initial test-script attempt failed because trial B's
  completed entities were still present when the script tried to spawn trial C; the script
  was fixed to retire B first (and to fail fast if `spawn` is refused). No product code was
  changed. The clean run is the recorded evidence.

## 3. Cohort telemetry audit

The independent verifier `verify_phase7_cohort.py` checks every raw trial JSONL against its
CSV row and the Phase 6E baseline; results are in `results/phase7_cohort_audit.json/.txt`
(and summarized in `PHASE7_HEADLESS_INTEGRATION_REPORT.md`). The server's master ledger is
copied from `/tmp/utd-marl-phase7-server/utd_logs/taskd/events.jsonl` into
`results/phase7_master_events.jsonl` for Phase 7 evidence.

## 4. Live telemetry

Live Task D runs copy both the per-trial ledger slice and full server ledger into
`results/live/` alongside server/client logs, command transcripts, and screenshots. Live
skeleton-controller telemetry is in-memory and is captured through command replies
(`/utdmarl probe` and `/utdmarl status`); it is not persisted to a separate JSONL file in the
phase2 implementation, which is recorded as a limitation rather than converted to zero.

## 5. Limitations

- The auxiliary ledger is shared across auxiliary profiles; counts are per-file and must be
  filtered by trial ID / event type.
- The skeleton controller telemetry is bounded in-memory (`MarlTelemetry`, 512 events
  default) and has no durable JSONL/persistence path; live evidence relies on captured probe
  snapshots.
- Cross-version persistence of Task D entity NBT has no datafixer and was not tested.
