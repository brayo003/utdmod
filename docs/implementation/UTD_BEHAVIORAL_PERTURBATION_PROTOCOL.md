# UTD Behavioral Perturbation Protocol

**Version:** 1  
**Date:** 2026-10-28  
**Scope:** Offline, provenance-aware comparison of reward-timed forestry proxies and synthetic field-contract scenarios.

---

## 1. Provenance categories

| Id | Meaning |
|----|---------|
| `observed` | Direct instrumented observation |
| `minerl_reward_confirmed` | MineRL `reward>0` → forestry-scale proxy (not block-break truth) |
| `inferred` | Partial-signal derivation with explicit uncertainty |
| `synthetic` | Constructed or transformed schedule |
| `live_utd` | Emitted from a live UTD session |

Transformed reward schedules are always `synthetic` and must retain `empirical_source_ref`.

---

## 2. Uncertainty and calibration flags

- `certainty` — free-form tag (e.g. `reward_confirmed`, `timing_intervention:wider`).
- `calibrate_coefficients` — must be `false` for MineRL proxies and synthetic timing/density interventions unless a separate calibration study is declared.
- Attack-hold steps are **not** Depth drivers.

---

## 3. Timing model

| Concept | Definition |
|---------|------------|
| Fixture `tick` | Logical index (MineRL step or synthetic schedule index) |
| Live cadence | Substrate integrate every **5** Minecraft ticks |
| Euler `dt` | `ParameterSet.INTEGRATION_DT_SECONDS = 0.25` |
| Replay modes | `SINGLE_CELL` (local equations) vs `SPATIAL_MOORE` (production transport/stencil/regional B) |

Do not conflate fixture ticks, Minecraft ticks, and wall-clock seconds.

---

## 4. Controlled variables

**Held constant for timing interventions:** event count, per-event magnitude, aspect mapping, ParameterSet, initial state, replay mode.

**Changed for timing interventions:** inter-event intervals / burstiness / evenness.

**Changed for density interventions:** event count (explicitly labeled; not a pure timing claim).

---

## 5. Transformations

| Transform | Count preserved? | Label |
|-----------|------------------|-------|
| `scaleIntervals` wider/narrower | Yes | timing |
| `burstGroup` | Yes | timing |
| `evenDistribute` | Yes | timing |
| `thin` / `densify` | No | density |

Do not call random timing “human-like.” Prefer “empirically anchored reward-timing perturbation” or “synthetic burstiness intervention.”

---

## 6. Metrics

Per run: A peak/final, M peak/final + memory timer peak, D peak/final, S min/max/final, B_local final, aspect intensities, finite/bounds flags, inter-event interval stats, provenance counts.

Paired comparisons: baseline/perturbation ids, held vs changed properties, absolute/relative deltas, provenance notes, interpretation limits.

---

## 7. Interpretation limits

- Treechop supports **reward-timed forestry proxies only**.
- Forestry magnitude matching production `0.0085` is a **mapping assumption**, not empirical Depth calibration.
- Equal-aggregate aspect distinguishability is offline/modal evidence, not live gameplay proof.
- Offline spatial mode is not a substitute for loaded-world corridors.

---

## 8. Fixture locations

- Versioned baselines/perturbations: `src/test/resources/replay/baselines_v2/`
- Prior fixtures preserved: `src/test/resources/replay/*.jsonl`
- Machine-readable outputs: `analysis/behavioral_perturbation/`
