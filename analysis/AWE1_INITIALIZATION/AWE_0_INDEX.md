# AWE-0 Evidence Index

**Commit:** `6a997755b235f5bd84590bc8d583b8cd8560973e`
**Date:** 2026-11-18
**Status:** AWE-0 evidence package. Review pending; no implementation beyond this baseline exists.

---

## Deliverables

| File | Purpose |
|---|---|
| `analysis/AWE_BASELINE_ARCHITECTURE.md` | Component map, registration, scheduling, state ownership, persistence, solver/world-mutation relationships, capability classification, autonomy gaps, AWE extension points |
| `analysis/AWE_EXISTING_FIELD_MATHEMATICS.md` | Exact implemented equations, per-step semantics, spatial operators, parameter values, zero-input numerical reproduction |
| `analysis/AWE_BASELINE_TEST_RESULTS.md` | Pre-change commit/tree state, 980-test baseline, reference self-test, subsystem coverage, reproduction commands |
| `analysis/AWE_PROGRAM_STATUS.md` | Actual stage completion state, skim integration, dependency order, verdict rules |

---

## Zero-input numerical evidence

| Directory | Condition | Verdict |
|---|---|---|
| `analysis/AWE_ZERO_INPUT/configs/Z1_stationary_zero.properties` + `runs/Z1_stationary_zero/` | `A=M=D=B=0`, `S=0.5`, no input, 400 steps | **PASS** — exact fixed point |
| `analysis/AWE_ZERO_INPUT/configs/Z2_uniform_relaxation.properties` + `runs/Z2_uniform_relaxation/` | Uniform `0.5,0.5,0.2,0.1,S=0.5`, no input | **PASS** — monotone relaxation, no self-excitation |
| `analysis/AWE_ZERO_INPUT/configs/Z3_spatial_perturbation.properties` + `runs/Z3_spatial_perturbation/` | Centre bump, no input | **PASS** — dissipates, no persistent pattern |

Verifier: `analysis/AWE_ZERO_INPUT/tools/verify_zero_input.py` (stdlib only) re-checks all 20
properties and writes `analysis/AWE_ZERO_INPUT/zero_input_verification.json`. Last run:
**20 passed / 0 failed** (`logs/VERIFICATION_RUN.txt`).

Each run directory contains:

- `trajectory.csv` — per-step, per-chunk state and derivative record,
- `trajectory.sha256` — deterministic digest,
- `run_info.properties` — contract hash, parameter hash, commit, cadence, final values,
- `parameters.txt` — full runtime parameter snapshot.

Trajectory digests:

```
31aa07bb8ce118ef6f71158771405fee7f16299c94a7af568d433ee6375d1ef3  Z1
e9f826b68ffc5209c17716f31340600a4bdb45176b6004131a655599a421d465  Z2
4c07081c29abdab4d56a2f2bfcf7f6106ac8405ddbc14f89f1da17cdfa394a57  Z3
```

---

## Baseline verification commands and results

| Command | Result |
|---|---|
| `./gradlew cleanTest test --offline --console=plain` | BUILD SUCCESSFUL; `files=127 tests=980 failures=0 errors=0 skipped=0` |
| `./gradlew verifyReference --offline --console=plain` | `passed=16 failed=0` |
| `./gradlew runReference ...` ×3 | `CONTRACT OK entries=30`; digests above |

Contract manifest present but untracked at baseline:

```
sha256  e35513495d9cd41ec0ce1531cda9e78ddba9b268f4692a5501a405f801d9e8d5
entries 30
```

It was not refreshed.

---

## What this package does not claim

- It does **not** claim autonomous world evolution exists.
- It does **not** claim ecological succession exists as an autonomous process.
- It does **not** claim live Minecraft behaviour.
- It does **not** modify production dynamics, tests, the frozen campaigns, or the pinned contract.

The numerical result is the opposite of autonomy: the current field is a dissipative map with memory
and hysteresis but no endogenous source. That is the baseline AWE-1 onward must change.

---

## Integrity

`analysis/AWE_0_MANIFEST.sha256` lists the SHA-256 of every file in this package. Verify with:

```bash
cd /home/lenovo/Git/new_world
sha256sum -c analysis/AWE_0_MANIFEST.sha256
```
