# S3-B Live Observation Addendum — Forestry Degradation Surface Not Reached

**Date:** 2026-12-05
**Nature:** additive observation. No source change, no model change, no tuning.
**Related:** `CAMPAIGN_EVIDENCE/S3-B/S3-B_REPORT.md`

## Observation

In a fresh disposable world (seed `20261205`), a genuine forestry disturbance was delivered and
independently measured:

- `utd-1-mining`: 104 in-chunk `minecraft:dark_oak_log` removals, `verified=true`, harness COMPLETED.
- 104 `FORESTRY` semantic perturbation events (`mature_tree` 0.025, `felled_log` 0.015).

Despite that, the ecological surface treatment required by S3-B (COARSE_DIRT exposure, DEAD_BUSH at
STRAINED+) **did not occur**:

- post-run region: `state=DORMANT`, `succession=HEALTHY`, `degradation=0.0000`, `maturity=0.0511`, `age=500`.
- counters: `visual_exposed=0`, `visual_thinned=0`, `visual_dead_bush=0`; only `visual_restored`/`visual_regrown` increment.
- surface census: 0 coarse_dirt, 0 gravel, 0 dead_bush.

## Mechanism (read from source, not assumed)

- `TensionThresholds.CHUNK_STRAINED_THRESHOLD = 0.35`, `CHUNK_FRACTURED_THRESHOLD = 0.60`.
- After 100 logs the treatment chunk reached `T≈0.071` and regional `meanT≈0.039`, an order of magnitude below STRAINED.
- `RegionEcologyManager.selectPolicyInternal` for a `DORMANT` region selects `RECOVERY` when
  `history.mined ≥ 80` (or `trees ≥ 16`) with sustained low tension (`lowTensionTicks ≥ 40`,
  `meanTension < CHUNK_STRAINED_THRESHOLD`). The region therefore enters recovery, and
  `applyRecoveryStage` restores ground/cover instead of applying `EXPOSE_DIRT`.

A second cut (`utd-2-mining`) could not add evidence: the target chunk was exhausted, so Baritone's
extra logs fell outside the chunk, the ledger correctly credited `blocks_removed=0`, and the run
ended FAILED (timeout). It was not treated as a success.

## Classification

This is a **live acceptance FAIL for S3-B surface treatment**, not a harness, telemetry, or
provenance failure. It is **not yet asserted to be a simulation-semantic defect**: "a healthy fresh
region recovers after a single forestry cut" may be intended. It requires an owner decision before
any change.

## Hard constraints honoured

- No substrate/ecological equation, coefficient, threshold, rate, coupling term, actuator trigger or
  default was changed.
- The AWE-7 numerical reference is untouched.
- No acceptance criterion was weakened to turn this into a pass.
- Prior S3-B evidence remains visible and unmodified.

## Owner decision required

Choose one:

1. Accept this as correct behaviour and amend the S3-B acceptance to scope degradation to regions
   already at/above STRAINED before the cut (documentation change only).
2. Treat it as a semantic defect and authorise a separately scoped investigation/fix (which would
   require an AWE-7 re-verification).
3. Provide an explicit pre-degraded baseline world and re-run the degradation-surface gate there.

Until an owner decision is recorded, S3-B remains **FAIL** for surface treatment.
