# Bistability and Hysteresis Assessment — Independent Audit

**Session:** 2026-11-12T18-22-32  
**Rest interval:** T32735–T52355  
**Elapsed:** 19620 server ticks = 981.00 s = 16.35 min at 20 TPS  
**Chunk for dense rest series:** (21,27) from `rest_chunk_21_27_snapshots.jsonl`

## Verdicts

| Property | Class | Verdict |
|----------|-------|---------|
| Memory persistence | **A** | Directly demonstrated: memory remained elevated after perturbations ceased. |
| Memory decay | **A** | Approximately exponential decay fitted independently: k≈0.0006389562214775092 /integration-step, half-life≈271.2 s, R²≈0.9969003516970252, retained≈7.9%. Matches prior report within rounding. |
| Activation recovery | **A** | Activation collapsed to ~0 during rest (start 0.0007021971021401997, end 1.1140964576184979e-09). |
| Tension recovery | **A** | Local T(x) at (21,27) decays with memory/depth (see REST_DYNAMICS_ANALYSIS.csv `local_tension_T`). |
| Depth recovery | **A/B** | Depth decays more slowly than memory; exponential fit poorer than memory (multi-timescale). |
| Structural resistance recovery | **A** | S observed below sNeutral=0.5 and slowly rising toward neutral during rest (not building above baseline). |
| Region dissolution | **A** | All spatial tracks dissolved before rest; no regions present during T32735–T52355 in field_summary regions arrays. |
| Bistability | **D / not established** | Rest shows continuous relaxation toward baseline, not two stable attractors under identical external conditions. |
| Hysteresis | **D / not established** | No controlled up/down input sweep at matched intensities; delayed recovery ≠ hysteresis. |

Classification key: A=directly demonstrated; B=supported incompletely; C=source-only; D=not testable here; E=contradicted.

## Why bistability is not established

Bistability requires evidence that the same external conditions and parameters can sustain two distinct stable states. This rest interval shows:

1. Near-zero external perturbation (1 movement event in Phase 5 per reconciliation).
2. Monotone (approximately exponential) decay of memory toward low values.
3. No second plateau or jump between attractors.
4. No paired trials returning to the same input level with different settled states.

Long half-life is **memory persistence / slow relaxation**, not bistability.

## Why hysteresis is not established

Hysteresis requires path dependence under comparable inputs (different state at the same input on up vs down sweeps). This session provides:

- Phase 3 hotspot mining then idle gaps then Phase 4 distributed mining then rest — not a matched intensity sweep.
- No comparison of activation vs deactivation thresholds for the same observable.
- Residual memory after input removal is consistent with a single slow state variable, not a hysteresis loop.

## Minimum future experiment (design only — not executed)

**Goal:** Distinguish exponential decay vs multi-timescale residual memory vs bistability vs hysteresis.

1. **Input schedule (chunk-local, fixed loaded set):**
   - Baseline idle ≥ 5× longest candidate half-life.
   - Up-ramp: N steps of identical mining bursts (fixed blocks/tick) with settle windows.
   - Hold at peak intensity H.
   - Down-ramp: symmetric decrease through the same intensity levels.
   - Long rest ≥ 5× half-life.
   - Optional: second identical up-ramp to test return-point memory.

2. **Controls:** Hold loaded-chunk population fixed (or log N every tick). Disable unrelated actuators if isolating substrate ODEs.

3. **Observe every integration step (5 ticks):** A, M, D, B, S, aspect exposures, T(x), T_global with N, region state, corridor strength.

4. **Evidence criteria:**
   - Exponential decay: single-exponential fit R² high; no second plateau.
   - Multi-timescale: nested exponentials or distinct A/M/D/S rates with additive residuals.
   - Residual memory: nonzero asymptote significantly above pre-perturbation baseline after >5 half-lives.
   - Bistability: two different settled states under identical hold H (or after identical rest) depending on history.
   - Hysteresis: at matched intensity I on up vs down ramp, state differs beyond noise after transients die.

5. **Do not** treat a single long idle after one mining burst as a hysteresis or bistability test.
