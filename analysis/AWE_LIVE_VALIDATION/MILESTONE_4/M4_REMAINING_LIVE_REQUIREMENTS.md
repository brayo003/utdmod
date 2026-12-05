# M4 — Remaining Live-Only Requirements

**Date**: 2026-12-05
**Scope**: Requirements that Milestone 4 could not close headlessly. These must be exercised in the live campaign (or resolved by owner decision) before the six-stage campaign can claim them.

## 1. Actuator world mutation (M4.1)

- Particle spawning (ParticleVisualActuator) under live semantic thresholds.
- Ore crystallisation block placement (ResourceRegenerationActuator) with real Blocks/registry bootstrap.
- Grass/path wear block mutation (GrassWearActuator) with a real traversal ledger.
- Village villager navigation/breeding effects (VillageActuator).
- Settlement/frontier marker placement (SettlementStructureActuator).
- Vegetation establishment block placement (EcologicalVegetationActuator).

## 2. Companion live behaviour (M4.2)

- JustQuests: live objective completion with the companion loaded; completion idempotency in-game; completion-triggered UTD actuation in-world.
- Scriptor: live word registration timing and casting through the real Scriptor API; source attribution and rate limiting under actual spell use.
- Jade: client tooltip rendering; plain-terrain (no block entity) limitation remains RUNTIME_ONLY (Jade 13.3.1).

## 3. Public API live application (M4.3)

- `UTDStateProvider` snapshot population from a live dimension (unloaded vs initialized vs NO_REGION in-game).
- `UTDEventProvider` delivery through the real server lifecycle, incl. SERVER_STOPPING cleanup.
- `UTDActuationProvider` accepted submission applying a substrate event in-world.

## 4. Mob conditioning live verification (M4.4)

- Enabled-configuration entity attribute application and reversal (S5-E).
- AI goal/behaviour modification evidence (S5-F), distinct from attribute evidence.
- Entity unload/reload persistence of conditioning state.

## 5. Scheduler lifecycle under Fabric (M4.5)

- `ProductionEpochScheduler` end-to-end: boundary capture → bounded slices → commit → publication with a real ServerWorld; shutdown with pending work; restart restoration; dimension isolation; removed-dimension cleanup.
- Live diagnostics separating loaded chunks / ticking chunks / loaded regions / active regions / work-unit counts (OD-01 deliberately unresolved — no invented MSPT threshold).

## 6. Research harness live execution (M4.6)

- Actual Baritone execution with a live client; server-side independent block-change measurement remains authoritative.
- Late/duplicate/missing client responses under real network timing.
- Run-1 zero-block root cause confirmation in a live run.

## 7. Weather (carried from M3)

- Live validation runs A (onset/cessation cycle, `doWeatherCycle=false`) and B (restart persistence).
- AC-8 spatial-ownership sentence and AC-9 thunder scope declaration in the live report.

## 8. Owner decisions blocking M4 closure (headless-discoverable)

1. **AWE-7 re-baseline** — the working-tree corrections (S3-B addenda, M2 ecology, M3 substrate work) changed the deterministic digest (`84204c36…` vs baseline `a0163ec5…`) and the reference harness's actuator-decision-path check now fails against its constructor-bypassed world (village/particle/resource actuation reaches unbootstrapped Minecraft internals). Options: re-baseline AWE-7 against the corrected dynamics, or extend the harness's fake world (players, profiler, registry bootstrap). See DEFECT_REPORT M4 addendum and `MILESTONE_4/AWE7_RERUN_2026-12-05/`.
2. **G-13** (S2-D artificial rectangular edges) — live observation or owner interpretation.
3. **G-14** (S5-D missing configurations) — four separate server starts.
4. **Modal decay units / S-channel default** (S5-E/F) — owner ruling.
5. **OD-01** MSPT threshold — owner ruling (not invented here).

## 9. Live campaign authority

The original six-stage live campaign (`TEMPORAL_PERSISTENCE_AUDIT/live_campaign`, v2 + amendments A–L) remains the final experimental authority. Nothing in M4 modifies its acceptance criteria.
