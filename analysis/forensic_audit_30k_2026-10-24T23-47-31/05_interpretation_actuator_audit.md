# Phase 5 — Interpretation & Actuator Audit
## Run 2026-10-24T23-47-31

---

## Interpretation Scores

Computed by `SubstrateInterpretationEngine` per chunk per integration step. Sampled snapshots: 15,879 records.

| Score | Min | Mean | Max | Notes |
|---|---:|---:|---:|---|
| `ecological_stress` | ~0.550 | ~0.550 | ~0.580 | Ranges around the default baseline |
| `environmental_stability` | ~0.549 | ~0.549 | ~0.550 | Nearly constant |
| `migration_pressure` | ~0.200 | ~0.200 | ~0.200 | Near-constant |
| `corridor_strength` | 0.000 | 0.000 | 0.000 | **Always zero** — no corridors formed |
| `prosperity_potential` | ~0.301 | ~0.301 | ~0.303 | Near-constant |
| `recovery_state` | ~0.999 | ~0.999 | ~1.000 | Always high (high readiness) |
| `collapse_tendency` | ~0.300 | ~0.300 | ~0.300 | Near-constant |

**Observation:** Most interpretation scores cluster tightly near their resting values. The field evolved significantly (A peaked at 1.0, M at 1.73) but the interpretation scores hardly moved. This indicates that the mapping from raw substrate state to interpretation scores compresses most of the variance into a narrow band. `corridor_strength = 0.0` throughout — the corridor detection condition was never triggered.

---

## Actuator Pipeline: Invocations vs World Changes

| Actuator | Invocations | Successes | Success rate | Actual world change |
|---|---:|---:|---:|---|
| `grass_wear` | 317,672 | **0** | 0% | **None confirmed** |
| `mob_behavior` | 317,672 | 36,655 | 11.5% | Mob attribute modifications — behavior change unconfirmed |
| `particle_visual` | 317,672 | 317,672 | **100%** | Packets sent only; no human client to observe them |
| `resource_regeneration` | 318,999 | 2,654 | 0.83% | Likely block placements — most concrete effect |
| `settlement_structure` | 317,734 | 391 | 0.12% | Structure placements if success=block change |
| `village` | 317,672 | **0** | 0% | **None confirmed** — no villages in loaded chunks |
| `weather_regional` | 6,082 | 6,082 | 100% | **One rain event** (then idempotent re-invocations) |
| **Total** | **1,913,503** | **363,454** | **19.0%** | **~3,046 concrete events at most** |

---

## Per-Actuator Findings

### grass_wear — 0/317,672
`GrassWearActuator` checks for grass blocks beneath moving players and replaces with dirt/path. The research bot may not walk on grass blocks, or the block-type check may not be satisfied in the generated world. **Zero world-state changes.**

### village — 0/317,672
`VillageActuator` requires a village structure in the loaded chunks. None was present. **Zero world-state changes.**

### particle_visual — 317,672/317,672 (100%)
`ParticleVisualActuator.actuate()` sends particle spawn packets to nearby players. SUCCESS means the packet was dispatched, not that any player saw it. **No human client was connected.** The "317,672 successes" metric is meaningless for evaluating visual gameplay effect.

### weather_regional — 6,082/6,082
`RegionalWeatherCoordinator.applyWorldWeather()` calls `setRaining(true)` every integration step after the stress threshold is crossed. `setRaining(true)` on an already-raining world is a no-op. **One distinct rain event occurred.** After that, every subsequent call re-asserted the already-true state. The counter inflates by a factor of ~6082.

Cover sheet says `Weather events: 0` — this counter tracks distinct weather state transitions, not invocations. The JSONL counter tracks invocations. Both are correct for what they measure; the cover sheet value is more useful for gameplay analysis.

### mob_behavior — 36,655/317,672
`MobBehaviorActuator` modifies mob AI goal weights or attributes when a mob is found in the chunk. SUCCESS when a mob was found and modified. The modification changes the mob's attribute values, which should affect its behavior. However, telemetry records only `observed_outcome=SUCCESS`, not whether the mob actually behaved differently. With no human observer, behavioral changes are unverifiable. **PARTIALLY VERIFIED.**

### resource_regeneration — 2,654/318,999
`ResourceRegenerationActuator` places blocks (e.g., regrows grass, replaces depleted resources). Success rate 0.83% is plausible for a world with limited suitable block positions. These 2,654 placements are the most concrete, persistent world-state changes produced by the actuator pipeline. **MOST LIKELY VERIFIED** — block placements are deterministic side effects not requiring a human observer.

### settlement_structure — 391/317,734
Success rate 0.12%. Placing 391 structure elements over 30,000 ticks is low but non-zero. Without reading `SettlementStructureActuator.java` in detail and cross-referencing the post-run world NBT, cannot confirm the exact world changes. **PARTIALLY VERIFIED.**

---

## Threshold Reachability

STRAINED threshold: T(x) ≥ 0.35. With A=0.9, M=0.6, D=1.2:
T(x) = (0.40 · 0.9/1.9 + 0.25 · 0.6/1.6 + 0.20 · 1.2/2.2) / 0.85 ≈ (0.189 + 0.094 + 0.109) / 0.85 ≈ 0.461

STRAINED was demonstrably reached (two STRAINED regions at run end, mean tension 0.46 and 0.38).

FRACTURED threshold: T(x) ≥ 0.60. Not observed in this run.
DECOUPLED threshold: T(x) ≥ 0.72. Not observed.

---

## Interpretation Differentiation Verdict

The interpretation layer produced differentiated outputs in two senses:
1. **Regional classification:** 2 STRAINED regions at run end (confirmed distinct from STABLE baseline).
2. **Weather:** rain was triggered by crossing the `aggregated stress with moderate stability` condition.

However:
- Most interpretation scores moved very little despite large substrate changes.
- Corridor formation never triggered.
- The single-chunk perturbation focus limited the variety of interpretable patterns.

The interpretation system is functioning but under-exercised by this experiment design.
