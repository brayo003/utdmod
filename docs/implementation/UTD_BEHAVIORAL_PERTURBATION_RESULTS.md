# UTD Behavioral Perturbation Results

**Date:** 2026-10-28  
**Runner:** `BehavioralPerturbationPipelineTest` + `CoefficientSensitivityTest`  
**Artifacts:** `analysis/behavioral_perturbation/`

---

## 1. Measured results (offline)

Reproducible summaries written to:

- `analysis/behavioral_perturbation/baseline_summaries.jsonl`
- `analysis/behavioral_perturbation/baseline_summaries.csv`
- `analysis/behavioral_perturbation/comparisons.jsonl`

Observed qualitative patterns under production `ParameterSet` (single-cell, 1 Euler step / logical tick):

| Comparison | Measured |
|------------|----------|
| Idle | A/M/D remain ~0; S stays at neutral 0.5 |
| One forestry proxy | Tiny transient A; negligible D; S unchanged at 0.5 |
| Treechop short reward timing (6 events) | Small A/D accumulation; M not qualified at this sparse scale |
| Sparse vs sustained mining | Sustained shows higher A peak than sparse |
| Burst then recovery | Impulse/burst path engaged; S does not rise above neutral in short window |
| Equal aggregate industrial vs arcane | Same schedule/magnitude; aspect signatures distinct via modal path |
| Timing interventions (wider/narrower/bursty/even) | Event count preserved; provenance tagged `synthetic` with empirical ref |
| Density thin | Event count reduced; labeled density intervention |

Identical fixtures replayed twice → identical A/M/D (determinism asserted in tests).

---

## 2. Hypotheses (not proven live)

- Stretching inter-reward intervals reduces Depth accumulation for equal event counts.
- Bursty grouping increases S damage relative to even spacing at equal count.
- Sustained moderate drive can elevate S offline when stability qualification is met (unit-proven on production Euler path with compressed timers).

---

## 3. Negative / null findings

- Short Treechop-like reward timing **does not** form Memory or elevate S under production thresholds in the short offline window — expected for sparse forestry-scale pulses.
- THERMAL / HYDROLOGICAL remain zero for all perturbation types (by design; no fabricated sources).

---

## 4. Inconclusive

- Whether live 5-tick cadence + world transport changes the ranking of timing interventions.
- Whether Treechop reward timing generalizes beyond treechop.
- Wall-clock hours-scale Depth/S trajectories vs V9 research probe (different dt/spatial assumptions).

---

## 5. Sensitivity (pre-tuning)

See `analysis/behavioral_perturbation/sensitivity_report.md` and `sensitivity_sweep.csv`.

- `sBuildGain` scales elevated S under stable-drive scenario (monotonic in sweep).
- `memoryQualificationSeconds` strongly affects final M under sustained A hold.
- `depthLedgerActivationGain` weakly scales final D under pulsed mining.
- Burst/`sImpulseGain` sweeps drive S to floor under sharp impulses in the damage-isolation scenario.

**Production coefficients were not changed.**

---

## 6. Recommended next actions

1. Manual live session with `semantic_telemetry_enabled=true` (and `modal_enabled=true` if aspect HUD/actuators are in scope).
2. Optional: convert additional Treechop demos with `tools/minerl_treechop_to_semantic.py` into versioned fixtures (retain provenance).
3. Only after live telemetry shows a concrete equation/gate defect should coefficient changes be proposed with dt/cadence mapping notes.

---

## 7. What these experiments do **not** demonstrate

- Live Minecraft correctness
- Mining/combat/ritual/thermal calibration from Treechop
- V9 numeric parity
- Attack-hold → Depth mapping
- Multiplayer authority or performance under load
