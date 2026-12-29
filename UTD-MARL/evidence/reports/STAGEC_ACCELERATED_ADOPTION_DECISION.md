# STAGEC_ACCELERATED_ADOPTION_DECISION.md

**Task:** Stage C — Execution-Host Verification and Accelerated Backend Adoption Gate
**Kind:** Infrastructure verification (not a behavioural experiment)
**Date:** 2026-12-09
**Verification window (UTC):** 2026-12-09T12:53:36Z → 2026-12-09T13:18:14Z
**Evidence artifact:** [STAGEC_EXECUTION_HOST_VERIFICATION.json](simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/STAGEC_EXECUTION_HOST_VERIFICATION.json)

---

## 1. Decision

| Item | Result |
|---|---|
| **Gate result** | **PASS** |
| All differential tests bit-identical | **YES** |
| Frozen files remained unchanged | **YES** |
| Actual execution host matches the validated local host | **YES** |
| Measured performance | **5.57 ms/step** (1 thread); cold compile 7.58 s; 0.155 h / 100k-run |
| Unresolved numerical/implementation limitations | See §6 |

**Adoption status: APPROVED (2026-12-09) — ACTIVATED.**
A PASS established *eligibility*; explicit approval was subsequently granted by the project
owner ("Approve accelerated-backend adoption for Stage C, with the frozen reference retained as
the scientific authority"). The accelerated backend is therefore **ADOPTED and ACTIVATED** as the
Stage C execution implementation, with the frozen reference retained as the scientific authority.
See §8 for the activation record and mechanism. The initial verification window did not itself
switch any backend; activation is a separate, explicit step recorded below.

No training, calibration, or confirmatory Stage C runs were performed by the verification task. No
specification, PPO, substrate, reward, observation or action definitions were modified.

---

## 2. Recorded identities

**SHA-256 (verified identical before and after execution):**

| Artifact | SHA-256 |
|---|---|
| `scripts/java_faithful_substrate.py` (frozen reference) | `52bacdac6565ed5cb7e790915d20de50c4b8188365f56d109cd4505f87c3a9a5` |
| `scripts/faithful_marl_env.py` (frozen environment) | `e06d3878b7e03d0b5233545b6737306eeeaf28163b52da76d3e9be1e70377377` |
| `accelerated_backend/accelerated_substrate.py` (accelerated) | `3a6033ecc2ab4813dc9ffccaef22011a7e351f2dd6fc0c6e16e96a1c6e4aad13` |
| `accelerated_backend/validate_backend.py` (harness) | `d50b75e08df377e71ba07d1aafaa23a0101d6c5bcad3b07fe556ebe5a3b96bae` |

The frozen substrate hash matches the authoritative `52bacdac…`. `hashes_before == hashes_after`.

**Execution environment (the accelerated implementation's identity is bound to this environment):**

| Property | Value |
|---|---|
| Hostname | `pop-os` |
| Platform | Linux 6.17.4-76061704-generic, x86_64, glibc 2.35 |
| CPU (logical cores) | 4 |
| Python | CPython 3.10.12 |
| NumPy | 1.26.4 |
| Numba | 0.67.0 |

> Equivalence is **host- and toolchain-specific**: it rests on Numba/libm (§6) reproducing CPython's
> scalar `math.exp`/`math.tanh` on this exact environment. Changing the NumPy/Numba version, libc, or
> CPU would require re-running this gate.

---

## 3. Differential verification (all bit-identical, zero ULP)

Every substrate field at every cell was compared by raw IEEE-754 bit pattern, plus observations
(`.tobytes()`), resources and rewards in the env lockstep. First divergence is reported (none occurred).

| Test | Scale | Result |
|---|---|---|
| Single-step differential | sizes 1–32, 5 impulse patterns | 144 comparisons, **0 divergences** |
| Scenario parity (mining/sparse/stress/stable) | n3 & n32, 200 steps each | 8/8 **PASS**, 0 divergences |
| Driven multi-step differential | 32×32, 400 steps | 400/400 identical |
| Invariants (determinism) | 16×16, 10 steps | `deterministic_repeat: true` |
| **Env lockstep — random actions (A, B, M, sham)** | 4 arms × seeds 0,1 × 500 steps = 4,000 | all **PASS**, 0 divergences |
| **Env lockstep — harvest-heavy (A, B, M, sham)** | 4 arms × seeds 0,1 × 500 steps = 4,000 | all **PASS**, 0 divergences |
| Multi-episode (reset + sham permutation) | B_full, 3 episodes × 500 = 1,500 | **PASS**, 0 divergences |

**9,500 full-environment steps** compared in lockstep across all four experimental arms — grid,
observations, resource and rewards all bit-identical. `first_divergence: null`; `overall: PASS`.

---

## 4. Compilation time vs steady-state runtime (recorded separately)

| Metric | Value |
|---|---|
| Cold JIT compile (fresh cache, isolated subprocess) | **7.58 s** |
| First step (cache-load + warm-up) | 0.005 s |
| Steady-state (1 thread) | **5.57 ms/step** (179.5 steps/s), 1.00 core, peak RSS 158.5 MB |
| Representative episode (500 steps) | 2.79 s |
| Full Stage C run (100,000 steps) | 0.155 h (≈9.3 min) |

Reference comparison (from the validated report): reference `env.step` ≈ **136.4 ms/step** ⇒
**~24× end-to-end** on this host (the compiled substrate math alone is ~300×; the residual is the
Python state-mirror + env harness, see §6).

---

## 5. Frozen files unchanged

`sha256sum` recorded before and after the full suite; the four artifacts have identical digests.
`frozen_unchanged: true`. The accelerated backend was only swapped in via a runtime patch of
`faithful_marl_env.Grid`, restored in a `finally` block. No file outside the new verification
artifacts was touched.

---

## 6. Unresolved numerical / implementation limitations

1. **No literal 100,000-step reference-vs-accelerated enumeration.** Equivalence beyond 9,500 env
   steps is argued by induction: the step is deterministic and stateless beyond the state array, and
   every step is bit-identical. A direct 100k reference lockstep costs ≈3.8 core-h (reference alone)
   and was deliberately not run. It can be executed if governance requires direct enumeration.
2. **Host-specific equivalence.** Bit-identity holds for this host/toolchain (CPython 3.10.12,
   NumPy 1.26.4, Numba 0.67.0, glibc 2.35, x86_64). Any change to these requires re-running the gate.
3. **Python-side residual cost.** The full step is ~5.6 ms; ~4–5 ms is the state-mirror
   (`dict→State`) plus env observation/reward/resource construction, not the compiled math (~0.43 ms).
   Removing it would require editing the frozen env and is out of scope.
4. **Parallel threading not beneficial at 32×32.** All-cores is marginally slower than
   single-threaded (prange region too small). The TBB layer is disabled on this host
   (`TBB_INTERFACE_VERSION = 12050`); single-threaded is the recommended operating point. Neither
   affects numerical results.

---

## 7. Boundaries observed

- No Stage C calibration, power analysis, or confirmatory execution was started.
- No modification to the Stage C specification, PPO, substrate equations, coefficients, thresholds,
  reward, observations, or action definitions.
- The frozen reference remains the scientific authority; the accelerated backend is a separate,
  validated fast-execution artifact.

> Next steps (not performed here): resume Stage C calibration and power estimation → resolve Rev6
> freeze requirements → confirmatory A/B/M/sham run → (separately) the agent learning-window
> investigation.

---

## 8. Activation record (APPROVED → ACTIVATED)

**Authorizing decision:** *"Approve accelerated-backend adoption for Stage C, with the frozen
reference retained as the scientific authority."* Scope is limited to: adopt
`accelerated_substrate.py` as the Stage C execution backend; retain `java_faithful_substrate.py`
as the authoritative reference; resume calibration; complete FB-3 power analysis; resolve Rev6
freeze requirements. It does **not** authorize changing the substrate equations, PPO, experimental
arms, reward, observations, actions, or acceptance criteria.

**Adopted backend identity (must equal the validated artifact):**

| Artifact | SHA-256 |
|---|---|
| `accelerated_backend/accelerated_substrate.py` | `3a6033ecc2ab4813dc9ffccaef22011a7e351f2dd6fc0c6e16e96a1c6e4aad13` |

**Mechanism (thin, non-frozen switch).** The frozen environment constructs its substrate in
`FaithfulMARLEnv.reset()` via the module-global `Grid` bound by `faithful_marl_env`
(`from java_faithful_substrate import Grid, JParams`). Adoption is implemented WITHOUT editing any
frozen file: the Stage C driver installs a runtime rebinding

```
faithful_marl_env.Grid = accelerated_substrate.AccelGrid
```

immediately after the frozen-hash gate passes. `AccelGrid` is a drop-in for `Grid` (same `.p`,
`.coords`, `.states`, `.integrate`), so every observation, resource and reward path in the frozen
env is unchanged; only the substrate step is executed by the validated accelerated kernel. Because
the driver forks worker processes *after* the rebinding, every worker inherits it. The frozen
`Grid` remains importable and is retained as the reference.

**Activation artifacts (non-frozen):**

| Artifact | Role |
|---|---|
| `accelerated_backend/stagec_backend.py` | activation helper — verifies the adopted SHA, installs/removes the switch, is idempotent |
| `accelerated_backend/run_stagec_accelerated.py` | non-frozen launcher — runs the frozen gate, activates the switch, drives the calibration session |
| `<outdir>/STAGEC_BACKEND_ACTIVATION.json` | machine-written record: backend mode, adopted SHA, frozen hashes before/after, host identity, UTC |

**Boundaries of this activation.** The frozen bundle (`UTD_STAGE_C_CALIBRATION/`) is left
byte-identical: no file listed in its `SHA256SUMS` is modified, and the frozen-hash gate remains in
force. Activation changes only *which* substrate implementation executes; it does not change any
scientific definition. Any change to the host/toolchain (CPython, NumPy, Numba, glibc, CPU) voids
the equivalence and requires re-running §2–§3.

> First Stage C calibration run under the activated backend is gated on the project owner's
> confirmation of the calibration plan (sessions/seeds/arms/output directories/cost). No calibration
> or confirmatory run has been launched.
