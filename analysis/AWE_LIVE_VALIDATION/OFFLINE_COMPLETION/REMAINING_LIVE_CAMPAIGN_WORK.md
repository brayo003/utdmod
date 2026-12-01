# Remaining Live Campaign Work

**Date:** 2026-11-30 (UTC)
**Purpose:** state exactly what still requires Minecraft, what is already closed offline, and the
single next live action.
**Status:** no live session was performed in this phase. Everything below is **not** evidence of a
live pass.

## 1. Current campaign position

| Item | State |
|---|---|
| Governing specification | `demo/slim/live_campaign` (v2 + amendments A–L) |
| Last completed live stage | S3-A |
| Current live blocker | **S3-B full gate is OUTSTANDING** |
| S3-B rerun 4 | Uniform-degradation fix confirmed live; gate still not PASS |
| Full gate defects | item 5 first ground tick 2,168 vs 2,000 bound; control not independent; ancient not observed |
| Stages S3-C…S6 | not exercised |
| Offline closure | WP1–WP7 complete; see `MASTER_REPORT.md` and `WP1_CLOSURE.md` |
| Campaign completion | **not complete**; amendment L forbids claiming completion after one stage |

The `CRITERION_INVENTORY.csv` baseline classifies 30 of 53 criteria as `RUNTIME_REQUIRED`. Offline
work has closed several implementation/tooling gaps, but it cannot convert a runtime criterion into
a live pass.

## 2. The single next live action

**Run the S3-B full gate in a fresh disposable world, with an independent control region.**

Do this before S3-C..S3-L, S4, S5 or S6. The gate is the campaign's stop condition.

Required shape of the run:

1. Fresh world; record seed and the initial surface census for both treatment and control.
2. Cut the dominant log type with the research harness until the treatment area reaches
   `SEVERELY_DEGRADED` **from forestry alone**. Record harness id, block count, coordinates and tick.
   Do not use `/setblock`, `/fill` or direct state injection to manufacture severity.
3. Record the surface state: `GRASS_BLOCK -> COARSE_DIRT` (not gravel), cover thinning, `DEAD_BUSH`
   only at `STRAINED+`, irregular pattern.
4. Stop cutting, leave the area, and sample at T0, +500, +1000, +1500, +2000 and +5000 ticks:
   ground blocks, cover, dead bushes, region identity/state/severity, and whether ground restoration
   precedes cover re-establishment.
5. Use an adjacent same-biome control with a **distinct region identity** and no cutting. A control
   inside the same region is not independent.
6. Save and reload; verify the recovered state persisted rather than re-initialising.
7. Record the exact first-ground-restoration tick and compare it to the 2,000-tick bound without
   rounding.
8. Deposit the bundle under `analysis/AWE_LIVE_VALIDATION/CAMPAIGN_EVIDENCE/S3-B/`.

**Stop conditions:** treatment cannot reach `SEVERELY_DEGRADED` from forestry alone; `Regions=0`
persists; the harness mining task times out or removes fewer blocks than requested; the control is
not independent; recovery would require a threshold/equation change. Do not proceed to later stages
on a failed gate.

## 3. Runtime-only work by stage

### S3-B — full recovery gate (current blocker)

- Fresh-world forestry cut to severity.
- Independent control region with its own identity.
- Exact census schedule and first-ground tick.
- Save/reload persistence check.
- The prior `S3B_FINAL_GATE_CLEARANCE/` remains **invalid evidence** (`Regions=0`, mining timeouts,
  no censuses, export failures). Do not cite or edit it.

### S3-C … S3-G — mechanics not yet exercised

- S3-C: region lifecycle transitions and thresholds.
- S3-D: Baritone-driven operations and their effect on the substrate.
- S3-E: actuator behaviour under a controlled disturbance.
- S3-F: recovery and cooling transitions.
- S3-G: simultaneous actuator operation without cross-contamination.
- S3-H … S3-L: per-actuator criteria that depend on the same live worlds.

### S4-A … S4-G — scheduler and lifecycle

- Epoch commit cadence, backlog, staleness and abort counts under a live server.
- Save/restart with an epoch in flight; no partially committed epoch visible.
- Chunk unload/load during an epoch; no duplicate or lost evolution.
- Dimension isolation and per-dimension scheduler state.
- G-11 (`Regions=0`, mining timeouts) must be diagnosed here with requested-vs-removed counts and
  client-connection state. It is `RUNTIME_ONLY` and cannot be closed by source inspection.

### S5-A … S5-H — companions, APIs and mobs

| Experiment | Remaining live action |
|---|---|
| S5-A JustQuests | Install quests; stand in/out of qualifying regions; verify advance/no-advance and reward-once. |
| S5-B Scriptor | Cast all four words; verify magnitude/scaling, region state and graceful failure. |
| S5-C Jade | Compare every field with server truth; test chunk-unloaded/uninitialised and dedicated-server-without-client. |
| S5-D optional matrix | Start UTD alone, UTD+Jade, UTD+JustQuests and UTD+Scriptor. Existing S1-B covers the all-present, no-Jade, no-JustQuests and no-Scriptor cases; the remaining four starts are still missing (G-14). |
| S5-E mob attributes | Observe all seven bands appear/remove without duplicate modifiers. |
| S5-F mob causal chain | Disturb and recover; observe modifier direction, band hysteresis and reversal. |
| S5-G events | Register a listener; trigger each of the seven event types; verify payload/tick and that restart clears subscriptions. |
| S5-H source enforcement | Submit an unregistered source and a double cast inside the rate window; verify typed rejection. |

**Jade limitation:** Jade 13.3.1 invokes a block data provider only for a target with a block entity.
A plain terrain block has no server-authoritative UTD data channel. The block-entity path and codec
are implemented and tested offline; plain-terrain rendering remains **RUNTIME_ONLY** and must not be
claimed as implemented.

### S6-A … S6-D — endurance and performance

- S6-A: at least 20,000 ticks with 1,000-tick sampling, heap/TPS/region/mutation stability.
- S6-B: five load configurations and 500-tick windows; the owner must set the MSPT acceptance
  threshold (OD-01).
- S6-C: one integrated demonstration session with screenshots and companion interactions.
- S6-D: live confirmation that `field_summary` now carries the scheduler/workload block added for
  G-04. Offline emission compiles; only a real sample proves it.

## 4. Owner decisions still outstanding

These are **not** implemented and must not be changed unilaterally:

1. **S3-B interpretation:** if the 2,000-tick bound cannot be met without a model change, record a
   FAIL or seek an explicit owner decision. Do not tune the model.
2. **G-13 (S2-D rectangular edges):** either demonstrate the irregular ecological field live or
   accept chunk-granular region boundaries in writing.
3. **G-11:** diagnose before the next gate, but do not change thresholds to make mining succeed.
4. **Modal decay units (WP3-B):** λ is applied per 0.25 s step with no `dt` factor. Either document λ
   as per-step or schedule a sanctioned future correction. No change was made here.
5. **S-channel default (WP5):** S forcing is off by default; WP5 shows independent contribution at
   low/developing structure but high structure is `INSUFFICIENT_EVIDENCE` because the matched-total
   control saturates. Do not enable by default without an owner decision.
6. **OD-01 MSPT threshold:** still unset; S6-B cannot be judged without it.

## 5. Evidence rules for the next session

- Record `git rev-parse HEAD`, `git status --short`, UTD JAR path/hash, Minecraft/Fabric/Java
  versions, every companion hash and the Baritone hash.
- Use campaign context properties:
  `-Dutd.campaign.id=... -Dutd.campaign.stage=S3 -Dutd.campaign.criterion=S3-B-final-gate`.
- Do not overwrite `S3B_FINAL_GATE_CLEARANCE/` or any historical evidence.
- Rebuild if a permitted source change occurs, rerun the full suite, and record the new build identity.
- A structural `PASS` from `runCampaignEvidenceAudit` is not a scientific pass.

## 6. Preflight before any live launch

```bash
./gradlew test
./gradlew build -x test
./gradlew runCampaignEvidenceAudit
```

Expected: all JUnit tests pass; the JAR builds; the audit reports `NOT_RUN` for live bundles that do
not yet exist. None of these commands authorizes a Minecraft launch.

## 7. Explicit non-authorization

This document does **not** authorize launching Minecraft. The campaign owner must explicitly
authorize the next live session after reviewing this package.
