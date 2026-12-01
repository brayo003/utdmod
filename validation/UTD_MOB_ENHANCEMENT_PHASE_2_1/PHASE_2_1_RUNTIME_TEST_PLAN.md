# Phase 2.1 Runtime Test Plan (Future Campaign)

**Status: PLANNED — NOT EXECUTED.** No test was run in this phase. This is the staged plan for a subsequent authorized runtime campaign.

---

## 1. Scope and staging

| Stage | What runs | Purpose |
|---|---|---|
| **L0** | UTD conditioning enabled, MAT absent | Establish the reference behaviour |
| **L1** | UTD + restricted MAT (L1 profile) | Coexistence comparison vs L0 |
| **L2** | UTD + one MAT feature group at a time (L2a–L2e) | Attribute any interaction to a specific feature |
| **L3** | Adoption decision | Apply objective criteria |

Profiles are defined in `RESTRICTED_TEST_PROFILE_PROPOSAL.md`. Prerequisites P1–P6 must be met first.

---

## 2. Common test harness (per stage)

- **Environment:** dedicated instance (P1); pinned UTD modal state (P4); `crazyMobs=false` (P6).
- **Areas:** use fixed test cells; move between them with `/tp` only (never walk) to avoid baseline interference.
- **Neighbourhood snapshots:** each area must include `/utdexp diag add` and `/utdexp anchor`.
- **Cadence:** 1 min idle → 1–2 min burst → 3 min sustained activity → 3 min recovery.
- **Repetition:** each scenario runs ≥ 3 times for reproducibility.
- **Request cadence:** ≥ 5 ticks between samples where a per-tick quantity is not needed.

---

## 3. L0 — UTD-only baseline

| Scenario | Stimulus | Metrics | Pass criteria |
|---|---|---|---|
| S0.1 Idle conditioning | 1 min idle in a loaded cell with cows/sheep/pigs/zombies/skeletons | conditioning transitions, modifier add/remove, navigation writes | modifiers only appear on shift; add/remove counts balanced on recovery; no writes while a path is active |
| S0.2 Passive flee | induce high ecological stress | passive navigation writes (BAND_AVOID), flee target | UTD flee fires; writes edge/idle-only |
| S0.3 Hostile conditioning | raise stress/territorial pressure | BAND_STRESS modifier values, band changes | modifiers bounded (≤ caps) and removed on recovery |
| S0.4 Unload cleanup | unload entities (chunk reload) | latch size, modifier presence | latch size returns to baseline; no stale conditioning |
| S0.5 Villager ownership | villagers present | General-Mobs skip behaviour; `VillageActuator` activity | General-Mobs layer never conditions VILLAGER |
| S0.6 Tick cost | sustained | `MobConditioningMetrics` duration (total/max), server MSPT | conditioning cost attributable and bounded (recorded, not thresholded pre-hoc) |

**Required evidence:** `MobConditioningMetrics` snapshots (JSON/console), server MSPT samples, experiment logs, screenshots of passive-flee state.

---

## 4. L1 — Restricted MAT coexistence

Repeat S0.1–S0.6 with the L1 profile (**MAT present, villager/flee/LOS keys off**). Compare each metric against L0.

**Additional checks:**
- Villager behaviour shows **no** MAT goal additions (`villagers_*=false` effective).
- Passive flee behaviour matches L0 for non-sneaking stimuli.
- Navigation-write counts do not increase relative to L0 beyond noise.
- No attribute-modifier leakage (add/remove accounting still balanced).

**Required evidence:** L0 vs L1 diff tables for every metric; MAT config file snapshot (the exact `general_config.txt` used); MAT presence confirmed by log line.

---

## 5. L2 — Feature isolation

For each of L2a–L2e: repeat S0.1–S0.6 with only the target group enabled.

**Decision source for each observed difference:**
- **Goal injection?** → look for new MAT goals on the target species (L2a, L2e).
- **Navigation / movement-control modification?** → compare navigation-write *effects* (L2c; note ungated).
- **Follow-range / LOS change?** → target-acquisition timing + follow-range modifier interaction (L2b).
- **Passive animal behaviour?** → passive flee response (L2d).
- **Villager goal ownership?** → duplicate/competing villager conditioning (L2e).

**Constraint:** a group that **cannot be isolated by configuration** (L2c movement control) must not be "tested" as though it were isolated; it is evaluated only via the L0 vs L1 A/B and reported as a residual risk.

---

## 6. L3 — Adoption decision criteria

A MAT feature may be adopted only if it satisfies **all** of:

| # | Criterion | Measurement |
|---|---|---|
| C1 | No UTD lifecycle regression | invariant checks A–F hold under the profile |
| C2 | No duplicate/competing villager conditioning | villager observation (L2e); General-Mobs VILLAGER skip intact |
| C3 | No uncontrolled navigation-write increase | L-profile nav-write count ≤ L0 + noise |
| C4 | No persistent attribute-modifier leakage | add/remove accounting balanced after recovery/unload |
| C5 | No unacceptable passive-animal behaviour regression | passive flee matches L0 |
| C6 | No unexplained AI oscillation | absence of rapid repeated band flips / goal ping-pong |
| C7 | No unacceptable server tick cost | conditioning cost within a pre-agreed bound vs L0 |
| C8 | Reproducible across repeated runs | ≥ 3 runs agree |

> **Governance rule:** a MAT feature that **cannot pass independently must not be approved** merely because the combined modpack appears to function.

**Required evidence for L3:** a consolidated matrix of C1–C8 per feature group, with raw metric snapshots and the exact configs used, plus a provenance manifest.

---

## 7. Metrics catalogue (to be captured)

| Metric | Definition | Source |
|---|---|---|
| entitiesEvaluated | mobs considered per pass | `MobConditioningMetrics` |
| entitiesConditioned | mobs actually changed | `MobConditioningMetrics` |
| stateTransitions / profileUpdates | band changes | `MobConditioningMetrics` |
| modifierApplications / modifierRemovals | attribute writes/removals | `MobConditioningMetrics` |
| navigationWrites | UTD navigation writes | `MobConditioningMetrics` |
| interpretationLookups | interpretation reads | `MobConditioningMetrics` |
| chunksEvaluated / totalDurationNanos / maxDurationNanos | per-pass cost | `MobConditioningMetrics` |
| server MSPT | tick cost | server logs (future instrumentation) |
| per-species conditioning counts | conditioning by species | **gap** — see `INSTRUMENTATION_GAP_REPORT.md` |
| MAT goal presence / movement change | MAT-induced change | **manual / reduced-repro** — gap |

---

## 8. Evidence package layout (future)

```
UTD_MOB_ENHANCEMENT_PHASE_2_2/            (or the authorized follow-up dir)
  PROFILES/          exact config files used per stage
  TELEMETRY/         MobConditioningMetrics snapshots, MSPT samples
  TEST_EVIDENCE/     per-scenario raw + summarized results
  PROVENANCE/        JAR SHA-256s, instance identity, dependency list
  DECISION/          C1–C8 matrix and the adoption verdict
  EVIDENCE_MANIFEST.sha256
```

---

## 9. Explicit non-execution notice

No scenario above was run. No instance was launched, no mod installed, no configuration changed. All content is planned only.
