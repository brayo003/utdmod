# PHASE 6 — Stage A: Mobile-Agent M Accessibility Baseline

**Workstream:** `simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/`
**Substrate:** FROZEN. `java_faithful_substrate.py` (bit-identical to Java production, max |Δ| = 0.0). No equation, coefficient, threshold, decay, transport or stencil was changed.
**Raw evidence:** `scripts/phase6_stageA_probe.json` · **Script:** `scripts/run_phase6_stageA_probe.py`
**Evidence class:** **SIMULATION-OBSERVED** (deterministic substrate → exact single runs, not statistical samples).

---

## A.0 Purpose

Reconstruct, from the actual implementation, the **exact difference between the Phase-3 conditioning protocol** (which built a strong M trace) **and ordinary mobile-agent interaction** (which did not). Establish the impulse→M arithmetic, the accumulation prerequisites, decay, spatial transport and burst behaviour — the accessibility baseline against which Stages B–E are measured.

## A.1 Source references (the mobile-agent action → impulse → M chain)

| Element | Location | Value / behaviour |
|---|---|---|
| Harvest deposit | [faithful_marl_env.py](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/scripts/faithful_marl_env.py#L111-L118) | HARVEST adds `impulse_magnitude` **= 0.037** to the agent's **own** cell, **unconditionally** (regardless of yield), plus `extent += 1.0`. Non-harvest actions deposit **0**. |
| Memory formation | [java_faithful_substrate.py](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/scripts/java_faithful_substrate.py#L348-L354) | `activation_drive = max(0, A − memoryFormationThreshold)`; if `≤ 0` formation is **exactly 0**. |
| Formation prerequisites | [apply_unified_field_step](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/scripts/java_faithful_substrate.py#L555-L560) + [ramp_gate](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/scripts/java_faithful_substrate.py#L129-L133) | `memoryTimerSeconds` increments by `dt` **only while `prevA ≥ 0.012`**; it **resets to 0** the moment A drops below. Formation gate = 0 until the timer reaches **`memoryQualificationSeconds = 10.0 s`**, then ramps over **5.0 s**. |
| Memory decay | [_memory_decay_rate](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/scripts/java_faithful_substrate.py#L357-L359) | `memoryDecayRate (0.0002) / (1 + 0.8·D)` — depth-retarded (D protects the trace). |
| Burst ceiling | [JParams](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/scripts/java_faithful_substrate.py#L75-L76) | `sBurstRateThreshold = 0.04`, `sBurstEwmaTauSeconds = 5.0`. |
| Integration cadence | [JParams](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/scripts/java_faithful_substrate.py#L84) | `INTEGRATION_DT_SECONDS = 0.25` (1 env step = 1 epoch = 0.25 s; 40 epochs = 10 s). |
| Spatial transport of M | [compute_incoming / _accumulate_edge_flux](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/scripts/java_faithful_substrate.py#L249-L310) | von-Neumann (4-neighbour) flux; `memoryDiffusionGain = 0.002`, anti-diffusion term opposes spreading. |

**Established fact:** a mobile agent's ONLY substrate input is the per-harvest impulse `0.037` at its own cell. All trace production is driven by it.

## A.2 A1 — Impulse → M accumulation (continuous single-cell harvest, impulse 0.037)

| epoch (=0.25 s) | A | **M** | D | burstEwma |
|---|---|---|---|---|
| 1 | 0.00272 | **0.0** | 1.5e-8 | 0.00185 |
| 40 (10 s) | 0.04040 | **0.0** | 0.00149 | 0.03225 |
| 80 (20 s) | 0.04648 | **0.00750** | 0.00364 | 0.03639 |
| 120 (30 s) | 0.04950 | **0.02062** | 0.00548 | 0.03692 |
| 200 (50 s) | 0.05388 | **0.04852** | 0.00753 | 0.03700 |
| 400 (100 s) | 0.06254 | **0.12348** | 0.00645 | 0.03700 |
| 800 (200 s) | 0.07595 | **0.28079** | 0.00412 | 0.03700 |

**Derived finding:** M stays **exactly 0** for the first ~40 epochs (10 s) even under *perfectly continuous* harvest, because the formation gate requires A ≥ 0.012 held for a full 10 s before it opens (A only crosses 0.012 at epoch ~5, so the gate opens near epoch ~45–60). A mobile agent that does not occupy one cell for ≥ ~10 s **cannot form any memory at all**.

## A.3 A2 — Decay / persistence after conditioning (200 epochs of conditioning)

| rest (epochs) | rest (s) | **M** |
|---|---|---|
| 0 | 0 | 0.04852 |
| 20 | 5 | 0.05133 |
| 80 | 20 | 0.04903 |
| 200 | 50 | 0.04413 |
| 400 | 100 | 0.03706 |
| 800 | 200 | 0.02633 |
| 1600 | 400 | 0.01368 |
| 3200 | 800 | 0.00413 |
| 4000 | 1000 | 0.00238 |

**Derived finding:** the trace is **long-lived** once formed (early half-life ≈ 200 s = 800 epochs; M > 0.03 for ~100 s+). **Persistence is not the bottleneck.** Note M *rises* slightly for the first ~20 epochs of rest (formation is still accruing while A decays) before decay dominates.

## A.4 A3 — Spatial spread (after 200 epochs conditioning, target (2,2))

| Manhattan ring | cells | max M | fraction of centre |
|---|---|---|---|
| 0 (own) | 1 | **0.04852** | 100% |
| 1 (von-Neumann) | 4 | 0.000720 | **1.48%** |
| 2 | 8 | 5.47e-6 | 0.011% |
| 3 | 8 | 4.34e-8 | ~0 |
| 4 | 4 | 5.60e-10 | ~0 |

**Derived finding:** the trace is **highly localised**. A receiver on an adjacent cell sees only **~1.5%** of the centre-cell M; two cells away it is ~5e-6. Transport does **not** make the trace broadly accessible — it is effectively a **single-cell** signal. The receiver window (own cell + 4 von-Neumann) has `window_max = 0.04852` (own) and `window_mean = 0.01028`.

## A.5 A4/A5 — Intermittent cadence and burst

Harvest every K-th epoch at one cell, horizon 400 epochs:

| K | #harvests | final M | peak burstEwma |
|---|---|---|---|
| 1 | 400 | **0.12348** | 0.03700 |
| 2 | 200 | 0.03308 | 0.01897 |
| 3 | 133 | 0.01037 | 0.01232 |
| 5 | 80 | **0.0** | 0.00818 |
| 10 | 40 | **0.0** | 0.00461 |
| 20 | 20 | **0.0** | 0.00288 |
| 50 | 8 | **0.0** | 0.00200 |

**Derived findings:**
1. **Cadence is decisive.** Any harvest interval of K ≥ 5 epochs (1.25 s of *not* harvesting) resets `memoryTimerSeconds` before the 10 s gate opens → **M never forms** (exactly 0). A mobile agent that moves even briefly between harvests forms **no memory**.
2. **Burst is never the limiter here:** peak burstEwma with a single harvest impulse (0.037) stays below the 0.04 ceiling at every cadence. The S-gate blockage (Part 3) is *not* re-triggered by mobile harvesting; the binding constraint is the **10 s continuous-activation memory gate**, not burst.

## A.6 Established facts vs newly derived measurements

**Established (pre-existing, Phase 3/5):** the recovery reward gate `[A<0.01 ∧ M>0.1]` is unreachable; sustained conditioning reaches M≈0.28 at 800 epochs.

**Newly derived (this stage):**
- The per-harvest impulse is 0.037 at the agent's own cell, unconditionally.
- M requires **≥10 s of continuous A ≥ 0.012 at the same cell** before any formation.
- Decay is slow; persistence is *not* the limiter.
- Spatial accessibility is ~1.5% at one cell of separation — effectively single-cell.
- **Any inter-harvest gap ≥ ~1.25 s (K ≥ 5 epochs) yields exactly zero memory.**

**Boundary/contamination checks:** results are on a 5×5 grid with a single target cell; boundary effects are negligible (rings 0–4 fully populated). Initial state is pristine (`State()`); no resource coupling (the substrate has no resource dimension). No agent overlap (single agent).

---
*Stage A establishes the mechanical reason to expect realistic mobile trajectories to under-produce M: the 10 s continuous-occupancy gate. Stages B–E test whether this prediction holds and where the causal chain breaks.*
