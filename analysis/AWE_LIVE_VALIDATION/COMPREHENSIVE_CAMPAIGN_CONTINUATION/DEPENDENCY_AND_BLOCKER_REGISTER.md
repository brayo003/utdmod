# DEPENDENCY_AND_BLOCKER_REGISTER — COMPREHENSIVE_CAMPAIGN_CONTINUATION

Failure classes (check.txt §10): A PASS · B IMPLEMENTATION DEFECT · C LIVE-RUNTIME
DEFECT · D REACHABILITY FAILURE · E OBSERVABILITY FAILURE · F DESIGN/SEMANTIC
QUESTION · G ENVIRONMENT/HARNESS FAILURE · H INSUFFICIENT EVIDENCE.

## B-1 — S3-B forestry full recovery gate
- Subsystem: ecology succession / forestry surface treatment.
- Evidence: `CAMPAIGN_EVIDENCE/S3-B/`, `S3B_RERUN3/`, `S3B_RERUN4/`,
  `OFFLINE_COMPLETION/REMAINING_LIVE_CAMPAIGN_WORK.md`.
- Status: **FAIL preserved.** Uniform-degradation fix confirmed live
  (2,162 verified `coarse_dirt→grass_block`); gate still not PASS (first-ground
  tick 2,168 vs 2,000 bound; control not independent; ancient not observed).
- Class: **F (design/semantic)** + partial **D (reachability)** — forestry-only
  severity cannot reach `SEVERELY_DEGRADED` within the bound.
- Architectural decision required (owner): accept FAIL or authorize model change.
  Do **not** tune thresholds unilaterally.

## Blocked-by S3-B (do not run as if independent)
- S3-C…S3-L: depend on a severity-reaching treatment world.
- Any experiment needing a `SEVERELY_DEGRADED`/`ANCIENT` region (incl. the
  R3/R4 arms of S4-B).

## Independent of S3-B (eligible to run now)
- Stage 1 revalidation, Stage 2 (S2-*), **Stage 4 lifecycle** (S4-B/C run;
  S4-A/D/E/F/G runnable with Baritone + logs), Stage 5 companions, Stage 6 endurance.

## G-11 — `Regions=0` + mining timeouts
- Subsystem: research harness / server integration.
- Status: RUNTIME_ONLY; must be diagnosed with requested-vs-removed counts and
  client-connection state. Not diagnosable by source inspection.
- Class: **G (environment/harness)** or **C (live-runtime)** — TBD.
- Related observed: `NullPointerException` in `BlockOptionalMeta.getManager`
  during Experiment 002 Baritone-mine initialization (see EXP002_* folders).

## OBS-1 — No explicit epoch-level telemetry
- Subsystem: production scheduler / interpretation.
- Evidence: `EXPERIMENTS/S4-D-F-G_lifecycle_dimension.md`, `RAW/S4F_telemetry_samples.txt`.
- Status: scheduler cadence (`[FIELD]`, `[ECOLOGY-RUNTIME]`) and the `[RESEARCH_OBSERVER]`
  interpretation layer *are* emitted; **no** epoch id / backlog / abort / commit lines exist.
- Class: **E (observability)**. Blocks S4-F items 3/10 and the "restart during pending work"
  confirmation in S4-D. May require instrumentation (separate approval — telemetry addition).

## OBS-2 — UTD command surface is not dimension-scoped
- Subsystem: command / world layer.
- Evidence: `RAW/S4G_live_census_20261205.txt` — `execute in the_nether/the_end run utdserver regions`
  reports the overworld region.
- Class: **E / design question**. Blocks S4-G per-dimension isolation evidence until a
  per-dimension view exists or a second-dimension region is created.

## OBS-3 — Dormant processing performs block writes
- Subsystem: resource regeneration vs. dormancy contract.
- Evidence: `EXPERIMENTS/S4-A_dormant_evolution.md`, `RAW/S3E_ore_census_20261205.txt`.
- Status: an unloaded region continues substrate evolution **and** ore placement. S4-A acceptance
  says "no unexpected block writes during dormancy".
- Class: **F (design/semantic)** — owner must decide whether actuator writes during dormancy are expected.

## OBS-4 — Ore deposits below recorded potential gate
- Subsystem: resource crystallization.
- Evidence: `RAW/S3E_ore_census_20261205.txt` (potential 0.2469–0.3192).
- Status: recorded project rule is `miningPotential > 0.45`; deposits occur below this. Either the
  logged field ≠ gate input, or the build changed. Source confirmation needed. Class **H** until checked.
- Also: deposits logged only in the first ~1.5 h; none thereafter (host exhaustion or log throttle undetermined).

## OBS-5 — Weather has no live observability surface + effect not isolable
- Subsystem: weather authority / telemetry.
- Evidence: `EXPERIMENTS/S3-K_weather.md`, `RAW/s3k_weather.txt`.
- Status: the per-chunk `weather` actuator is hard-skipped in dispatch (A14, **class F/E**); the
  world-level `RegionalWeatherCoordinator` runs live and decides `RAIN` ~every tick, but the world is
  **already raining** (`level.dat raining=1`) so `applyDecision` logs **0** transitions (documented
  AC-7) → the effect is **not isolable** (A15, **class E/F**). No command exposes weather state
  (`execute if predicate minecraft:{clear_weather,raining,thundering}` is inert).
- Blocks: `weather` individual-coverage evidence (check.txt §5 / Appendix A).

## BLOCK-1 — `mob_behavior` conditioning off in the shipped artifact
- Subsystem: General Mobs conditioning.
- Evidence: `EXPERIMENTS/S3-H_mob_behavior.md`, `RAW/s3h_mob_behavior.txt`.
- Status: dispatch + safe default PASS live; the conditioning **output** is unreachable because
  `mob_conditioning_enabled=false` (classpath config, no live toggle) — **class G (A13)**.
- Blocks: S5-E items 5–13 and all of S5-F.

## Open owner decisions (not implemented)
1. S3-B interpretation (accept FAIL vs. sanctioned model change).
2. G-13 S2-D rectangular region edges (demonstrate irregular field or accept chunk-granular).
3. G-11 diagnose before next gate; no threshold changes to force mining success.
4. WP3-B modal decay units (λ per 0.25 s step, no `dt` factor).
5. WP5 S-channel default (keep off pending owner decision).
6. OD-01 MSPT acceptance threshold (unset → S6-B cannot be judged).

## Non-authorization
This register does not authorize Minecraft launch or simulation-semantic changes.

---

## ADDENDUM — 2026-12-06 — PASS FREEZE / RECONCILIATION (additive; no entry above changed)

After the campaign-evidence freeze, the outstanding work is split into two categories (detail in
`analysis/AWE_LIVE_VALIDATION/PASS_FREEZE/RECONCILED_MASTER_MATRIX.md`):

**Category A — outstanding independent experiments (eligible without changing semantics):**
- Runnable now: **S4-A** (complete unload-event + 3 durations + independent control, >400 blocks
  from spawn), **S4-E**, **S6-A**, **S6-C**; **S3-J** rendered-visual capture.
- Runnable only with a separate approval / owner decision: **S4-D/S4-F/S6-D** (OBS-1 epoch
  telemetry), **S4-G** (OBS-2 dimension scope), **S6-B** (OD-01), **S3-K** (A14/A15).

**Category B — known FAILs (preserve; do not repeat):** **S3-B** (B-1), **S3-C**, **S3-G** (A12).
Their evidence is retained; they move to the deferred consolidated defect-resolution programme
(§ `DEFERRED DEFECT RESOLUTION` of the live_campaign amendment), not to the next execution phase.

Open owner decisions below are unchanged (1–6); the freeze does not implement any of them.
