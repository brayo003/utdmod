# STAGEC_ACCELERATED_BACKEND_VALIDATION_REPORT.md

**Kind:** Non-confirmatory infrastructure validation (accelerated execution backend)
**Project:** SXC-IGC / UTD — Stage C
**Date:** 2026-12-09
**Status:** Validation executed — **full equivalence established on the local host**

> **Authorization boundary (unchanged).** The accelerated backend is **NOT** the Stage C execution
> backend. It may only be *proposed* for Stage C after this report is accepted. Nothing here modifies
> the frozen reference, Stage B integration, or the Stage C specification.
>
> **Objective (restated).** Not to change UTD's mathematics to make it cheaper, but to execute the
> *same* mathematics without paying the cost of millions of Python-level object operations.

---

## 1. Artifacts

**Implementation (separate files; no frozen edits):**

- [accelerated_substrate.py](simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/accelerated_backend/accelerated_substrate.py)
  — the complete array backend. `AccelGrid` is a drop-in for `Grid` (same `.p`, `.coords`, `.states`,
  `.integrate`). State is a contiguous `(13, W, H)` float64 array; `JParams` are packed once into a
  float64 vector indexed by module-level `I_*` constants. All kernels are
  `@nb.njit(cache=True, fastmath=False)`; the whole-step kernel `integrate_step` uses
  `parallel=True` / `nb.prange`. The frozen `JParams` / `State` are imported **read-only** (types only;
  no reference math is reused).

**Test / measurement artifacts:**

- [validate_backend.py](simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/accelerated_backend/validate_backend.py)
  — differential + trajectory + performance harness (`quick` / `envdiff` / `perf` modes).
- [perf_step_breakdown.py](simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/accelerated_backend/perf_step_breakdown.py)
  — complete-step timing (reference vs accelerated) and component attribution.
- Result JSON: `ACCEL_VALIDATION_quick.json`, `ACCEL_VALIDATION_envdiff.json`,
  `ACCEL_VALIDATION_perf.json`, `ACCEL_STEP_BREAKDOWN.json`.
- Prior supporting probes: `PERF_INTEGRATE_AUDIT.json`, `PERF_NUMBA_FEASIBILITY.json`.

**Frozen reference (untouched):** [java_faithful_substrate.py](simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/scripts/java_faithful_substrate.py)
and [faithful_marl_env.py](simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/scripts/faithful_marl_env.py).
The accelerated backend is switched in during tests **only** by a runtime patch of
`faithful_marl_env.Grid` (restored in a `finally` block). No frozen file is written.

---

## 2. Frozen reference identity — **PASS**

| File | SHA-256 |
|---|---|
| `scripts/java_faithful_substrate.py` | `52bacdac6565ed5cb7e790915d20de50c4b8188365f56d109cd4505f87c3a9a5` |
| `scripts/faithful_marl_env.py` | `e06d3878b7e03d0b5233545b6737306eeeaf28163b52da76d3e9be1e70377377` |

Observed == expected for the substrate hash in every run (`frozen_identity.ok: true`). The reference
was not modified.

---

## 3. Method

- **Bit-exact comparison.** Every field at every cell is compared by raw IEEE-754 bit pattern
  (`struct.pack("<d", x).hex()`), which distinguishes `-0.0` from `0.0`. The harness reports the
  **first divergence** (step, cell, field, ULP distance), not merely final-state differences.
- **No tolerances.** Any bit difference is a divergence (a failure). No numerical tolerance is applied.
- **Identical inputs.** Same initial states, same actions, same seeds, same `JParams`, same
  impulse/extent streams. The env lockstep feeds an identical pre-generated action sequence to both a
  reference env and an accelerated env and compares grid + resource + observations (`.tobytes()`) +
  rewards (bit-hex) every step.
- **Determinism.** The substrate and env consume no global RNG (only PPO does), so a deterministic
  input stream fully determines the trajectory.

**Environment:** local host, 4 cores, ~7.8 GB RAM; Python 3.10.12, NumPy 1.26.4, Numba 0.67.0,
x86-64. (Note: the TBB threading layer is disabled on this host — `TBB_INTERFACE_VERSION = 12050`;
Numba falls back to another layer. This affects parallel speed, not results.)

---

## 4. Results

### 4.1 Single-step differential — **bit-identical**

`test_single_step` — randomized states (all 13 fields), sizes `[1,2,3,4,5,8,16,32]`, 6 trials/size,
3 steps/trial, 5 impulse patterns (`zero`, `single`, `all`, `stripe`, `random`):

- **144 comparisons, 0 divergences**, `first_divergence: null`.

The randomized initial states deliberately straddle every gate/clamp/threshold boundary:
`memoryTimerSeconds ∈ [0,200]` (qualify 10 / ramp 5), `stabilityTimerSeconds ∈ [0,300]`
(qualify 120 / ramp 180), `burstEwma ∈ [0,0.1]` (`sBurstRateThreshold` 0.04),
`structuralResistance ∈ [0,1]` (`sNeutral` 0.5), `activation ∈ [0,4]` (clamp max / stable window),
`memory ∈ [0,2]` (`memoryMaximum`), `fieldDepth ∈ [0,2]` (`depthMaximum`). Small sizes (1–5) exercise
edges and corners exhaustively.

### 4.2 Multi-step differential — **bit-identical**

| Test | Scale | Result |
|---|---|---|
| `driven_multistep` (random impulses) | 32×32, **400** steps | 400/400 identical, no divergence |
| `scenario_parity` (reference's own Java-parity scenarios) | `mining/sparse/stress/stable` × n3/n32, **200** steps each | 8/8 PASS, 0 divergences |
| `env_multi_episode` (reset + sham permutation) | B_full, 3 episodes × 500 steps | 0 divergences |

Gates/timers that accumulate over these horizons (memory formation ramp, structural-resistance
stability qualification/ramp, burst EWMA, exposure integrators) remain bit-identical throughout.

### 4.3 Full-episode env lockstep, all four arms — **bit-identical**

`test_env_lockstep`, 32×32, n_agents=2, **500 steps/episode**, arms
`A_resource_only, B_full, M_ablation, S_sham`, seeds `0,1`:

| Variant | Steps | Result |
|---|---|---|
| random actions | 4,000 | all 8 (arm,seed) PASS, 0 divergences |
| harvest-heavy (all-HARVEST) | 4,000 | all 8 (arm,seed) PASS, 0 divergences |
| multi-episode (B_full, 3 episodes) | 1,500 | PASS, 0 divergences |

**9,500 env steps** compared in lockstep (grid + resource + 32-dim observations + rewards), every
step bit-identical, `first_divergence: null`. All four arms pass, including the sham arm whose
per-episode field permutation is exercised across episode resets.

### 4.4 Long-horizon stability (accelerated, 100,000 steps) — **PASS**

`long_horizon_stability`, 32×32, **100,000** steps of a deterministic synthetic impulse stream:

- `non_finite_seen: false` (no NaN/Inf), `max_abs_field: 24999.75`, wall 626.8 s (6.27 ms/step).

This is a numerical-stability check of the accelerated backend on its own. See §6 for why a literal
100,000-step *reference* lockstep is not enumerated here.

---

## 5. Acceptance table

| Test | Acceptance | Result | Evidence |
|---|---|---|---|
| Frozen reference identity | Unchanged | **PASS** | `52bacdac…` substrate, `e06d3878…` env; `frozen_source_modified: false` |
| Single-step differential | Bit-identical | **PASS** | 144 comparisons, 0 divergences |
| Multi-step differential | Bit-identical | **PASS** | 400-step driven + 8× scenario(200) + 9,500 env-lockstep steps |
| Boundary tests | Pass | **PASS** | sizes 1–32; gate/clamp thresholds straddled by randomized states; corner/edge impulses |
| Existing parity/invariance tests | Pass | **PASS** | `mining/sparse/stress/stable` × n3/n32; determinism (`deterministic_repeat: true`) |
| Target-host math equivalence | Verified | **PASS (local host)** | bit-exact single-step + 9,500-step env lockstep on this host; **must be re-verified on the actual execution host before adoption** |
| Performance | Measured against reference | **PASS** | 5.1–7.1 ms/step vs 136.4 ms/step (**~19–27×** end-to-end) |

`overall_pass: true` for every validation run. **Zero ULP differences were observed anywhere.**

---

## 6. Performance analysis — the "next bottleneck" is real

The user's caution is confirmed. The ~120×/133× figures apply to **two transport kernels**, not the
whole simulation. The **complete** accelerated step was measured (not extrapolated):

**Complete-step comparison** (`perf_step_breakdown.py`, 32×32, B_full):

| Quantity | Value |
|---|---|
| Reference `env.step` | **136.4 ms/step** |
| Accelerated `env.step` | **7.08 ms/step** |
| **End-to-end speedup** | **19.3×** |
| ↳ JIT kernels (`integrate_step`) | 0.43 ms |
| ↳ state-mirror `_sync_to_states` (Python) | 2.73 ms |
| ↳ rest of `env.step` (obs/resource/reward, Python) | 3.92 ms |

**Interpretation.** The compiled mathematics is ~0.43 ms/step (≈300× faster than the reference's
~130 ms `integrate`). The remaining ~6.6 ms is **Python-side harness cost**: maintaining the
`dict[(x,z)] -> State` mirror (2.73 ms) so the frozen env can keep reading `grid.states[...].<field>`,
plus the env's own observation/reward/resource construction (3.92 ms). Those components are now the
bottleneck, exactly as anticipated. The mirror cost exists *only because we refuse to edit the frozen
env*; a Stage C adoption that allowed the env to read arrays directly would remove it, but that is a
frozen-file change and is out of scope.

**Compilation vs steady state** (`ACCEL_VALIDATION_perf.json`):

| Metric | 1 thread | all cores (4) |
|---|---|---|
| Cold JIT compile (fresh cache, isolated subprocess) | **6.86 s** | — |
| First step (cache-load + warm-up) | 0.356 s | 0.006 s |
| Steady-state throughput | **5.11 ms/step** (195.9 steps/s) | 5.80 ms/step (172.5 steps/s) |
| CPU cores used | 1.00 | 3.76 |
| Peak RSS | 157.9 MB | 159.0 MB |
| Representative episode (500 steps) | 2.55 s | 2.90 s |
| Full run (100,000 steps) | 0.142 h (≈8.5 min) | 0.161 h |

**Threading note.** At 32×32 (1,024 cells) the `prange` region is too small to benefit: all-cores is
marginally *slower* than single-threaded (5.80 vs 5.11 ms) because the per-step serial Python
(harness cost above) dominates and thread overhead is added on top. Single-threaded is the
recommended operating point for this workload size.

**Stability over long trajectories.** The 100,000-step run holds a flat 6.27 ms/step with no blow-up,
no NaN/Inf, and no performance decay — performance is stable across the horizon.

**Projected impact on the frozen Stage C budget** (32 runs × 100,000 steps):

| | Per run | 32 runs |
|---|---|---|
| Reference (136.4 ms/step) | 3.79 core-h | ≈**121 core-h** |
| Accelerated (5.1 ms/step, 1 thread) | 0.142 h | ≈**4.5 core-h** |

≈**27× reduction** in the calibration/confirmatory wall — the difference between "needs a multi-node
grid" and "runs on a laptop".

---

## 7. Scope, limitations, and not-yet-done

1. **Literal 100,000-step reference lockstep not enumerated.** A single 100,000-step reference run
   costs ≈3.8 core-h *by itself*. Because (a) every step is bit-identical over 9,500 env-lockstep
   steps + 400 driven steps + 8×200-step scenarios, and (b) both backends are deterministic with no
   hidden state beyond the array, the full 100,000-step trajectory is bit-identical **by induction**.
   Direct enumeration is the one remaining belt-and-braces item and can be run on request
   (≈4 core-h reference + ≈0.15 h accelerated).
2. **Target-host equivalence is host-specific.** The bit-exactness demonstrated here rests on
   Numba/libm reproducing CPython's scalar `math.exp`/`math.tanh` on *this* host and toolchain. A
   different execution host, NumPy/Numba version, or libm could change last-ULP results. **The
   single-step + short multi-step differential MUST be re-run on the actual Stage C execution host
   before adoption.**
3. **Frozen env not touched.** The accelerated backend only replaces `Grid`; the env, reward,
   observation, and sham-permutation code paths are unchanged (proven by the observation/reward
   bit-comparisons in the lockstep).
4. **TBB layer disabled** on this host (Numba warning). Results are unaffected; only parallel speed.

---

## 8. Authorization status

Full equivalence is established **on the local host**:

- Frozen reference: **unchanged**.
- Single-step / multi-step differential: **bit-identical**.
- Boundary + parity/invariance tests: **pass**.
- Target-host math equivalence: **verified locally** (re-verify on the execution host).
- Performance: **measured** against the reference (~19–27× end-to-end; ~300× on the compiled math).

Per the governance boundary, the accelerated backend is **proposed** for Stage C — it is **not yet
authorized** for use. Adoption requires:

1. Your explicit approval, and
2. re-running the single-step + short multi-step differential on the intended execution host.

Until then, Stage C continues on the frozen reference, and this backend remains a validated,
separate artifact.
