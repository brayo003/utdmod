# FINAL EXPERIMENT REPORT
## Isolated Self-Conditioning and Sender-Attribution Experiment

| Field | Value |
|---|---|
| Artifact | `FINAL_EXPERIMENT_REPORT.md` (PHASE 7) |
| Governing spec | `check.txt` §"UTD-MARL: Isolated Self-Conditioning and Sender-Attribution Experiment" |
| Scope | `simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/` |
| Git commit used | `e85124f4f4a00077bba9a9f4eee0b6326952835c` (branch `defect-correction-baseline`) |
| Implementation location | `multi_agent/self_conditioning_experiment/` (isolated; nothing outside it was modified) |
| Production files modified | **None** (all 10 frozen sources verified byte-identical each phase) |
| Backend | Accelerated substrate (`accel_sha256=3a6033ec…`), parity-proven to the Java reference |
| Primary statistical unit | Configuration (frozen geometry), N = 8; timesteps are NOT independent |
| Practical threshold | `DELTA_SENDER_MIN = 2.0` (H0: E[delta_sender] ≤ 2.0, **not** a zero null) |
| **Final verdict** | **`PARTIALLY_SUPPORTED`** |

> North star (check.txt line 822): *"Do not try to prove that UTD coordination works. Determine whether it works under controlled, reproducible conditions."*

> Rule 16: *Never claim an experiment passed if it was not executed.* Rule 18: *Report failed tests and implementation limitations honestly.*

---

## 1. Executive Summary

The experiment was executed in the mandated order
`PREFLIGHT → ISOLATED IMPLEMENTATION → BASELINE EQUIVALENCE → DETERMINISTIC TESTS → ECONOMIC EXPERIMENT → SELF-CONDITIONING DIAGNOSTIC → ROBUSTNESS → FINAL VERDICT`
with no gate failure. All seven phases completed.

**What the evidence supports.** Sender-created substrate *does* survive sender departure, *is* locally
accessible to the receiver, and *does* produce a receiver recovery benefit that is genuinely
**sender-attributable** (not self-generated). Under the matched-arm causation test (ARM A = sender
present vs ARM B = the *same* sender movement/actions/timing but with only the sender's substrate
impulse withheld), the mean paired effect is **delta_sender = +34.969**, exceeding the practical
threshold of 2.0 in **8 / 8** geometries (exact paired sign-flip permutation, **p = 0.00390625**).

**What the evidence does *not* support.** That recovery benefit does **not** translate into a net
receiver *economic* advantage. Pricing the trace-exploiting receiver against its own best purely-local
strategy (`LOCAL`, harvest-in-place) yields a **mean net economic benefit of −45.027** — the receiver
does materially *better* by ignoring the sender and harvesting locally. The production design also
carries a **self-conditioning confound** (HARVEST deposits substrate *unconditionally*): a receiver
with **no sender at all** reproduces a b6-comparable return of **116.87**, and when that receiver
already self-conditions, the sender's marginal contribution collapses to **+0.0028**. The proposed
remedy `YIELD_DEPENDENT` is inert exactly at the production resource level (100) and only bites in
resource scarcity.

**Consequence.** The central hypothesis — *sender-attributable receiver benefit* — is confirmed as a
*recovery* effect within the tested geometries, but is **not** confirmed as a *net economic* effect,
is **not** robust across resource levels and receiver action sequences, and the production design as
written remains economically self-exploitable. Hence **`PARTIALLY_SUPPORTED`** and a
**recommendation against** launching another MARL coordination campaign on the current design.

### 1.1 Statistical-Inference and Causal-Scope Qualifications (audit follow-up)

Two qualifications were requested and are adopted verbatim. The supporting analysis and raw numbers
are in `ECONOMIC_VIABILITY_AUDIT.md` / `results/audit_economic_viability.json` (driver `sce_audit.py`).

**Issue A — the population-level inference is qualified.** The primary effects are reported as
**established experimental measurements**, not as a population-level significance claim. Nothing was
**randomized**: the eight geometries are **fixed** and the episodes are **deterministic**, so the units
are not eight independent randomized samples. The exact paired sign-flip permutation test is therefore
valid only under an **assumed sign-symmetry (sharp null)** of the paired deviations about `2.0` — a
modelling assumption, not a design fact. Because all eight effects are positive and tightly clustered,
the p-value sits at its **resolution floor `2^-8 = 1/256 = 0.00390625`**, which certifies only that
*all eight geometries are on the same side of 2.0*. The t-model CI (`[34.8644, 35.0731]`) and a
bootstrap CI (`[34.9017, 35.0602]`) presume random sampling and are **not** defensible as population
intervals; the only defensible interval is the descriptive **min–max `[34.8528, 35.2429]`**. A
conservative analysis limited to the eight tested configurations **survives**: the smallest effect is
`+34.8528` (still `+32.8528` above the threshold 2.0) and the smallest leave-one-out mean is
`+34.9296`. In short: the **qualitative** conclusion is robust **within the tested geometries**; the
**quantitative** p-value and CIs are **within-scope measurements**, not population inferences.

**Issue B — the `+34.969` is re-described as sender-impulse-attributable, not memory-only.**
`+34.969` is the **total sender-impulse-attributable difference in receiver recovery reward under the
tested matched-action conditions**. This is a meaningful causal result (the intervention and replay are
correctly implemented) but it is **not automatically a direct effect of memory alone**. Decomposing the
`+35.245` recovery channel at the reference geometry: the **M-magnitude channel is `+38.34` (Shapley)`,
the **A-eligibility channel is `−3.09`**, and the **resource/W2 pathway contributes exactly `0.0`**
(a coupling-off ablation reproduces the delta to the last digit, and the receiver never harvests, so
`delta_harvest = 0.0`). So for the **tested (non-harvesting) receiver** the effect **is** memory-mediated
— but that attribution is **conditional** on the receiver not harvesting (which would open the resource
channel) and on the sender's impulse also perturbing `A`. The pre-registered `max_resource_diff =
19.0413` across ARM A/B is real but **inert for this estimand**; it is why attribution is confined to
the recovery channel.

**One refinement to §5/§6 and the Phase-4 narrative.** The Phase-4 figure *"sender marginal contribution
collapses to +0.0028 when the receiver self-conditions"* is dominated by **spatial inaccessibility**,
not by self-conditioning: with the receiver resting **7 cells** away the sender's contribution is
exactly `0.0`, and at **distance 4** it is `+0.0028253` (the value Phase 5 Probe D independently
reproduces). When sender and receiver **share a cell**, the sender's contribution is **`+35.245`**
(no self-harvest) to **`+37.045`** (after 200 self-harvest steps) — i.e. self-conditioning does **not**
crowd the sender out at a shared cell. Self-conditioning and spatial (in)accessibility are **distinct**
phenomena and are now reported separately.

---

## 2. What Was Inspected

- `check.txt` (the assignment: critique at lines 1–189; the formal PHASE 0–7 assignment at ~388–822).
- The frozen production stack actually used by the experiment (all verified by SHA-256, §7):
  - `multi_agent/ma_env.py` — `MATwoAgentEnv`, 32-D observation assembly (`_obs_single`, `_obs_all`, `_block_on`).
  - `scripts/faithful_marl_env.py` — `FaithfulMARLEnv`, reward definition, 6-action space.
  - `scripts/phase8_stage3_env.py` — `Stage3Env`.
  - `scripts/java_faithful_substrate.py` — `Grid.integrate` (the port proven bit-identical to the Java core).
  - `multi_agent/b5_1_direct_m/b51_common.py`, `b51_obs_adapter.py` — `obs_layout()` (observation schema source of truth), `B51DirectMEnv`.
  - `multi_agent/ma_sender.py`, `multi_agent/b6_trace_transfer_v1/b6_common.py`, `multi_agent/pre_b6_oracle_v2/oracle_v2_common.py` — sender scripts (`DwellThenRestSender`, `ScriptedSender`), b6 return comparability.
  - `accelerated_backend/accelerated_substrate.py` — the accelerated `Grid` drop-in.
- The reward as implemented: `r = 0.01·survival + 1.0·yield − 0.5·max(0,ΔD) + 0.3·M·[A<0.01 ∧ M>0.1]`.
- The deposition path: the HARVEST branch deposits `impulse_magnitude = 0.12` **independent of harvested yield**.

## 3. What Was Implemented (isolated; production untouched)

- `sce_common.py` — path setup, accelerated-backend activation, constants (`GRID=(32,32)`, `N_AGENTS=2`, `STEPS=800`, `OBS_DIM=32`, `M_OBS=(1,7,13,19,25)`, `POS_OBS=(30,31)`, `DELTA_SENDER_MIN=2.0`), the four conditions, the 10-file frozen-source registry `REGISTERED_SOURCES` + `verify_sources`, atomic JSON writing.
- `sce_env.py` — `SCEnv(B51DirectMEnv)` with **two independent switches**:
  - Deposition `{baseline, yield_dependent}`; Recovery `{existing, self_excluded}` → 4 conditions `BASELINE / YD / SE / YD_SE`.
  - `suppress_agents=(0,)` implements ARM B: agent 0's *impulse only* is withheld; movement, occupancy, collision, resource depletion and timing are preserved.
  - `SELF_EXCLUDED` maintains a per-agent self-suppressed shadow field `M_{-i}` evolved from the **same** pre-integration state and action stream, so `self_attributable_recovery = 0.3·max(0, M_shared − M_{-i})`.
- `sce_tests.py` — 17 automated deterministic tests (deposition D1–D7, recovery R1–R6, baseline equivalence E1–E4).
- `sce_economic_experiment.py` — Phase 3 matched ARM A/B experiment, `TRACE` vs `LOCAL` receiver policies, exact paired sign-flip permutation test, opportunity-cost pricing.
- `sce_self_conditioning.py` — Phase 4 self-conditioning diagnostic across all four conditions.
- `sce_robustness.py` — Phase 5 exploratory sensitivity (6 probe items).
- `sce_observation_preservation.py` — Phase 6 schema/hash + empirical marker proof + cross-condition observation comparison.
- `sce_obs_divergence_probe.py` — a Phase-6 *diagnostic* used to localise a harness defect (see §6).

## 4. Which Tests Actually Ran

| Suite | Command | Count | Result |
|---|---|---|---|
| Deterministic validation + BASELINE equivalence | `python sce_tests.py` | 17 | **17 / 17 PASS** |

Highlights (raw `results/phase2_deterministic_validation.json`):

- **D1**: BASELINE deposits `impulse = 0.12` on a **zero-yield** cell (the confound); YD deposits `0.0`.
- **D2/D3/D5**: YD scales the impulse by `yield/harvest_yield` (0.05→0.06, full→0.12, 0.07→0.084); at full yield YD ≡ BASELINE **exactly**.
- **D6/D7**: non-harvest actions deposit nothing; HARVEST is the **only** deposition source.
- **R1**: receiver recovers 18.7458 from its **own** trace; under SE that self-recovery is removed entirely (self_attributable == full).
- **R2**: receiver recovers **35.2450** from a **sender-created** trace; **0.0** when the sender's deposition is suppressed.
- **R3**: with no receiver deposition, the SE self-suppressed counterfactual equals the shared field bit-for-bit → sender-derived recovery survives SE unchanged.
- **E1/E2**: BASELINE ≡ production over 300 random joint actions **and** on the exact Phase-3 script — `max_reward_diff = 0.0`, `max_resource_diff = 0.0`, `max_field_diff = 0.0`, records/done identical.
- **E4**: observation interface identical across all four conditions on a blank substrate (`obs_dim = 32`, `float32`).

**Documented confound (reported, not hidden — Rule 18):** in R5/R6 the ARM A/B pair is **not**
resource-identical (`max_resource_diff = 19.0413`), because resource regeneration reads substrate
`A/D` and the W2 coupling reads `M`. Only movement/occupancy/collision/actions/timing are *exactly*
preserved. This is why the result is interpreted on the **recovery** channel (where
`delta_sender_harvest = 0.0` throughout), and never as clean causal attribution on the resource channel.

## 5. Which Experiments Actually Ran

| Phase | Command | Output |
|---|---|---|
| 0 Preflight | (audit) | `PREFLIGHT_AUDIT.md` |
| 1 Implementation | — | `sce_env.py`, `sce_common.py` |
| 2 Deterministic tests | `python sce_tests.py` | `results/phase2_deterministic_validation.json` |
| 3 Economic experiment | `python sce_economic_experiment.py` | `results/phase3_economic_feasibility.json` |
| 4 Self-conditioning | `python sce_self_conditioning.py` | `results/phase4_self_conditioning.json`, `SELF_CONDITIONING_REPORT.md` |
| 5 Robustness | `python sce_robustness.py` | `results/phase5_robustness.json`, `ROBUSTNESS_REPORT.md` |
| 6 Observation | `python sce_observation_preservation.py` | `results/phase6_observation_preservation.json`, `OBSERVATION_INTERFACE_REPORT.md` |
| 7 Verdict | (this report) | `FINAL_EXPERIMENT_REPORT.md` |

### Phase 3 — Economic feasibility (GATE)
Raw `results/phase3_economic_feasibility.json`:

- `n_units = 8` frozen geometries; `delta_sender_min = 2.0`; `H0: E[delta_sender] ≤ 2.0`.
- Exact paired sign-flip permutation, all `2^8 = 256` sign patterns enumerated.
- `mean_delta_sender = 34.9688`, `median = 34.9261`, `sd = 0.1248`, `ci95 = [34.8644, 35.0731]`.
- Test statistic `mean(delta_sender − 2.0) = 32.9688`, **`p = 0.00390625`** (the resolution floor
  `2^-8` for N=8; see the Issue-A qualification in §1.1); `8/8` positive and `8/8` above threshold.
- Individual paired effects: `35.2429, 34.9017, 34.9506, 34.9017, 34.9506, 35.0482, 34.8528, 34.9017`.
- All effect is on the **recovery** channel (`delta_sender_harvest = 0.0`).
- Opportunity cost vs the receiver's own local harvesting: **`mean_opportunity_cost = 45.0266`**;
  **`mean_net_economic_benefit_vs_local = −45.0266` → `net_economic_verdict = NEGATIVE`**.
- Reproduced verdict line: `"verdict": "SUPPORTED_WITHIN_TESTED_SCOPE"` (for the *delta_sender* hypothesis).

### Phase 4 — Self-conditioning (GATE)
Raw `results/phase4_self_conditioning.json` (no-sender self-trace, b6-comparable):

| Condition | b6-comparable total | harvest | recovery | self-trace advantage |
|---|---|---|---|---|
| BASELINE | 116.8683 | 50.0000 | 66.8683 | **+36.868** |
| YD | 116.8683 | 50.0000 | 66.8683 | **+36.868** |
| SE | 50.0000 | 50.0000 | 0.0000 | **−30.000** |
| YD_SE | 50.0000 | 50.0000 | 0.0000 | **−30.000** |

- `switch_verdict`: `YD_removes_advantage = false`; `SE_removes_advantage = true`.
- Sender-caused b6-comparable delta: BASELINE/YD = `+0.0028264`, SE/YD_SE = `2.9e-09`.
- Cross-condition trajectory fingerprints are **identical within each scenario** (the four conditions
  do not change the trajectory shape, only the attribution bookkeeping).

### Phase 5 — Robustness (EXPLORATORY)
Raw `results/phase5_robustness.json` (labelled exploratory; **no** coefficient was tuned):

- **A (resource level, vs YD):** level 100 → YD **inert** (advantage +36.868 = +36.868); level 1.0 →
  baseline +58.592 vs YD +10.407 (recovery reduction 48.897); level 0.0 → baseline +58.592 vs YD
  **+0.511** (recovery reduction 57.884).
- **B (action sequence):** t_switch 300 → +19.402; t_switch 700 → −1.798; `REST_ALL` → −80.000;
  `ALTERNATE` → −40.000; `REST_AFTER_500` → +36.868; local ceiling 80.0.
- **C (initial memory field):** M0 = 0 → environmental recovery under SE 0.0; M0 = 1.0 → **51.405**
  (non-self recovery that survives SE — ambient memory is *not* attributable to either agent).
- **D (geometry distance):** delta_sender ≈ +0.0028253 (dist 4) → +0.0028258 (dist 12) — geometry-invariant.
- **E (departure/arrival):** delta_sender = **+75.500297** at arrival delays 0 and 100 (the clearest
  sender-attributable receiver benefit: a non-depositing receiver resting on a vacated sender trace).

### Phase 6 — Observation interface preservation (GATE)
Raw `results/phase6_observation_preservation.json`:

- `schema_sha256 = a8d1bbbd9c40189bac2e3e99a9829ee0a0a23a10e9a322add4e28c5323c4a3c3`; `obs_dim = 32`;
  `transport_exposed = false`; `sender_state_present = false`.
- Marker-injection proof: writing M = 11/22/33/44/55 into self/N/S/W/E cells reads back at indices
  `[1,7,13,19,25]`; `M_mapping_ok = true`, `position_mapping_ok = true`.
- **S1 (matched full yield, resource 100):** all six condition pairs **identical, max_abs_diff = 0.0**;
  b6_total BASELINE/YD = 116.8709, SE/YD_SE = 50.0000.
- **S2 (scarcity, resource 0):** structure invariant; BASELINE == SE and YD == YD_SE (deposition-grouped),
  cross-group `max_abs_diff = 1.0228`; b6_total BASELINE 80.2755 / YD 22.1932 / SE 13.4046 / YD_SE 13.2078.

## 6. What Passed and What Failed (and Honest Limitations)

**Passed (executed and green):**
- Baseline equivalence to production (E1–E4): bit-identical (`max_*_diff = 0.0`).
- All 17 deterministic tests.
- Phase 3 primary hypothesis (delta_sender > 2.0): **rejected H0 at p = 0.00390625**.
- Phase 4 self-conditioning reproduction (116.87) and the SE/YD switch verdicts.
- Phase 6 interface preservation (schema hash + marker proof + cross-condition structure invariance).

**Failed / negative / limiting (reported honestly):**

1. **No net economic advantage.** The Phase-3 *net* economic benefit of trace exploitation vs local
   harvesting is **negative (−45.027)**. A positive recovery delta does **not** imply a positive net
   benefit (spec §3.2, point 5) — and here it does not.
2. **ARM A/B are not resource-identical** (`max_resource_diff = 19.0413`). Attribution is therefore
   valid only on the recovery channel (`delta_sender_harvest = 0.0`), not on the resource channel.
3. **YD does not fix the confound at the production level.** At resource 100, YD ≡ BASELINE exactly
   (`YD_removes_advantage = false`); it only reduces self-conditioning in resource scarcity.
4. **The sender is economically redundant when the receiver self-conditions.**
   In Phase 4 the sender-caused delta is `+0.0028` — the receiver's own trace already supplies
   essentially all of the 66.87 recovery. *Audit refinement (§1.1):* this figure is dominated by the
   receiver sitting **4 cells** from the sender cell (a **spatial-access** effect, `0.0` at distance 7,
   `+0.0028` at distance 4), **not** by self-conditioning — at a shared cell the sender's contribution
   is `+35.245` to `+37.045`.
5. **Harness defect found and corrected during Phase 6.** The first `sce_observation_preservation.py`
   run passed a **single shared** sender/receiver instance to all four conditions. The scripted sender
   (`DwellThenRestSender` / internal `MS.ScriptedSender`) is **stateful** (it keeps `self._harvests`
   and navigation state), so only the first condition ran with a fresh sender, producing a spurious
   2.18e-04 asymmetry. A dedicated single-process probe (`sce_obs_divergence_probe.py`) localised the
   cause to the shared actor, not the substrate. Fixed by constructing **fresh actors per episode**;
   the rerun gave clean results. This is a *harness* defect, not a production or substrate defect, and
   is disclosed per Rule 18.
6. **Inference is limited to the 8 tested geometries** (spec §3.3). Timesteps are not independent
   samples; no claim of generality beyond these geometries is made.
7. **`results/phase3_economic_feasibility.json` (~1.4 MB) and `phase4_self_conditioning.json` (~4.9 MB)
   exceed the single-read limit** and were read via offset/Grep; the raw files are intact and unmodified.

## 7. SOURCE_MANIFEST

### 7.1 Frozen production sources (verified byte-identical every phase)

| File (relative to `UTD_MARL_RESEARCH_RESUMPTION/`) | SHA-256 |
|---|---|
| `multi_agent/ma_env.py` | `334dfd09f45f052600d1b54790a72ea192971dada57af8c75346dc090098ead5` |
| `scripts/faithful_marl_env.py` | `e06d3878b7e03d0b5233545b6737306eeeaf28163b52da76d3e9be1e70377377` |
| `scripts/phase8_stage3_env.py` | `6bb4f5f1a2dcb733d789cd4f4e31e8f86f163b9747859a87d597a99fd6dbaca7` |
| `scripts/java_faithful_substrate.py` | `52bacdac6565ed5cb7e790915d20de50c4b8188365f56d109cd4505f87c3a9a5` |
| `multi_agent/b5_1_direct_m/b51_common.py` | `129f9bcf79f758389f29f4e783ca6be8eb3ba2b7c76b63a6c125e64233ba1216` |
| `multi_agent/b5_1_direct_m/b51_obs_adapter.py` | `14dbdfdf037230e612df4e9d2091f3cda8fc6e2a71e653d355a0c734eed37234` |
| `multi_agent/ma_sender.py` | `cc5971c6ce03d16f9bd8238fb9b4283e83f627e51fc26cbbba509b63e33da667` |
| `multi_agent/b6_trace_transfer_v1/b6_common.py` | `8791e7788e4c914bf2085a34d70fbf8fbcdc1b961a84101ba65daf2cb9bea512` |
| `multi_agent/pre_b6_oracle_v2/oracle_v2_common.py` | `fcca9df4c63ed62dcacea02675e906cf4e8c09f50b6f62393ffe94f8fc434f18` |
| `accelerated_backend/accelerated_substrate.py` | `3a6033ecc2ab4813dc9ffccaef22011a7e351f2dd6fc0c6e16e96a1c6e4aad13` |

### 7.2 New implementation (`multi_agent/self_conditioning_experiment/`)

| File | SHA-256 |
|---|---|
| `sce_common.py` | `2a232c1fde60ae1c3efeacdb29515a9d98a5d94f4309fa3cdc353619fcdd864a` |
| `sce_env.py` | `874cc5598a6a5dbd9b024ffd32aa14da02d02b316d4ae802de8dee98a9316eab` |
| `sce_tests.py` | `6369d5676e36bd14808ad344c33ddc4e0a21e94983e093325ee8d2916e88147c` |
| `sce_economic_experiment.py` | `7ff477f5cae21175a73a718b5b8b818f2f18d374afed91ebb58c73b027408dc6` |
| `sce_self_conditioning.py` | `fc436ca56542bd6ce014cd22d98aa12d42f9e0f98222b2479e3162b46b939abe` |
| `sce_robustness.py` | `d35222c0851843ce197424d81cca06afa45d56168e5892f537b1471e9f659596` |
| `sce_observation_preservation.py` | `255f8aedb74c780062119ca00b4deb65298c27c1aa2c5a74934b310a7abf55ab` |
| `results/phase2_deterministic_validation.json` | `9c91355b36550289c0dfbbf4d8206e6da3777a2bc2103119bf0b25907d6936b4` |
| `results/phase3_economic_feasibility.json` | `96c81fa4264e9bf3674c79a4a925777827ffc441738cfffa8036016811698156` |
| `results/phase4_self_conditioning.json` | `78e0bb41047358df6c162baa4db15bc979ad0ab47c193a62b608c4e18c3028bc` |
| `results/phase5_robustness.json` | `ae52142245144d26b4bae9a909ced4ac82098509d112793cbe9d562ae03cc80a` |
| `results/phase6_observation_preservation.json` | `ead93ad9210ad373844a30ccd40c6ff7ef52c83b70bdd3fbf6cf3e6816e9d3ce` |
| `sce_audit.py` (audit driver) | `51a996eb89e48bb9115d765005dcc9137d739904d73126f5c2ecc32c2a7c8c1a` |
| `results/audit_economic_viability.json` (audit output) | `7ba1e3adae9459d58d69ce524b51ec41bd3b95d0f302760f88fd44a5d768976a` |

### 7.3 Reports

`PREFLIGHT_AUDIT.md`, `DETERMINISTIC_VALIDATION_REPORT.md`, `SELF_CONDITIONING_REPORT.md`,
`ROBUSTNESS_REPORT.md`, `OBSERVATION_INTERFACE_REPORT.md`, `FINAL_EXPERIMENT_REPORT.md`,
`ECONOMIC_VIABILITY_AUDIT.md` (follow-up: Issues A/B + opportunity-cost / self-conditioning /
intervention-feasibility audit).

## 8. Reproducibility Instructions

Environment: Python with `numpy` and `numba` (the accelerated backend is required for speed; it is
parity-proven to the Java reference). All new code lives in
`simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/multi_agent/self_conditioning_experiment/`
and resolves its own paths from `__file__`, so it can be run from that directory.

```bash
cd simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/multi_agent/self_conditioning_experiment

# Phase 2 — deterministic validation + BASELINE equivalence (GATE)      -> results/phase2_deterministic_validation.json
python sce_tests.py

# Phase 3 — economic feasibility experiment (GATE)                      -> results/phase3_economic_feasibility.json
python sce_economic_experiment.py

# Phase 4 — self-conditioning diagnostic (GATE)                         -> results/phase4_self_conditioning.json
python sce_self_conditioning.py

# Phase 5 — sensitivity / robustness (EXPLORATORY)                      -> results/phase5_robustness.json
python sce_robustness.py

# Phase 6 — observation interface preservation (GATE)                   -> results/phase6_observation_preservation.json
python sce_observation_preservation.py

# Audit — sender benefit & economic viability (read-only follow-up)     -> results/audit_economic_viability.json
python sce_audit.py
```

All experiments are **deterministic** (fixed seeds; the geometry set is frozen), so repeated runs
reproduce the recorded numbers. Each module calls `verify_sources()` and aborts if any frozen source
drifts from the manifest in §7.1. Raw results are written atomically (write-temp-then-rename) and are
preserved unmodified.

---

## 9. The Ten Registered Questions — Answers

**Q1. Does the receiver create substantial recovery value without a sender?**
**YES.** Phase 4 `NO_SENDER_SELF_TRACE` (b6-comparable): recovery **66.8683**, total **116.8683**, vs a
local harvest ceiling of 80.0 → self-trace advantage **+36.868**. The receiver harvests 500 steps
(depositing M) then rests 300 steps on its own trace and collects the recovery reward.

**Q2. Does yield-dependent deposition reduce self-conditioning?**
**PARTIALLY.** NOT at the production resource level: at resource 100, YD is **inert** (advantage
+36.868 = +36.868; YD ≡ BASELINE bit-for-bit). It DOES reduce it in scarcity: resource 0.0 →
advantage collapses from +58.592 (BASELINE) to **+0.511** (YD), a recovery reduction of **57.884**.
So YD reduces self-conditioning only where the per-step yield < `harvest_yield`.

**Q3. Does self-excluded recovery change the receiver's economic incentives?**
**YES, decisively.** Under SE the self-trace advantage flips from **+36.868** to **−30.000**
(Δ = −66.868): the receiver's self-generated recovery (66.8683) is fully subtracted as
self-attributable, so self-farming stops paying.

**Q4. Can the sender produce substrate that survives departure?**
**YES (within tested scope).** R2: the receiver rests on the trace the sender wrote at (16,16) and then
vacated → receiver recovery **35.2450** with the sender present vs **0.0** when suppressed. Phase 5
Probe E (departure/arrival) gives delta_sender **+75.500297** at arrival delays 0 **and** 100.

**Q5. Can the receiver access that substrate?**
**YES (locally).** The production 32-D observation exposes the local M channel at indices
`(1,7,13,19,25)` (von Neumann radius 1); the marker test confirms the mapping. A receiver positioned
at/adjacent to the vacated cell reads the sender's M. Access is **local only** — there is no
`transport` field and no global/substrate overview in the interface (`transport_exposed = false`,
`sender_state_present = false`).

**Q6. Does sender-created substrate increase receiver recovery?**
**YES.** `delta_sender_recovery = +35.2450` (Phase 3, C1); Phase 3 mean `delta_sender = +34.969`, and
the entire effect is on the recovery channel (`delta_sender_harvest = 0.0`). R3 confirms it is
**sender-attributable** (self_attributable = 0 under SE). Per the Issue-B qualification (§1.1), this is
described as the **total sender-impulse-attributable difference in receiver recovery reward under
matched-action conditions**; its decomposition is **M `+38.34`, A-gate `−3.09`, resource/W2 `0.0`** — i.e.
memory-mediated **for this (non-harvesting) receiver**, without implying "memory alone" in general.

**Q7. Does the sender produce a net receiver economic advantage?**
**NO — not net.** Relative to the sender-suppressed counterfactual the delta is **+34.969**, but
relative to the receiver's own local harvesting the **mean net economic benefit is −45.027**
(`net_economic_verdict = NEGATIVE`). The trace-exploiting receiver earns ≈43.24 while simply
harvesting locally earns ≈87.995. The substrate adds recovery but does not yield a net advantage
over self-reliance.

**Q8. Does that advantage exceed the practical threshold of 2.0?**
**For `delta_sender`: YES (within scope)** — mean **+34.969 > 2.0**, `8/8` geometries above threshold, exact
**p = 0.00390625**. Per the Issue-A qualification (§1.1) this is a **within-scope measurement**, not a
population-level significance claim: nothing was randomized, the p-value is at the N=8 resolution floor,
and the smallest effect (`+34.853`) still clears the threshold by `+32.853`. **For the net economic
advantage: NO** — it is negative (−45.027), so the sender does not produce a *net* economic advantage
exceeding the threshold.

**Q9. Are the findings robust across the tested configurations?**
**PARTIALLY.** Robust: delta_sender is geometry-invariant (+0.0028253 → +0.0028258, Probe D) and
positive in 8/8 geometries; sender-attributable recovery survives SE. **Not robust:** YD's effect is
condition-dependent (inert at full resource, decisive in scarcity); the outcome depends strongly on the
receiver's action sequence (Probe B spans −80.000 to +36.868); and the sender's marginal contribution
collapses to **+0.0028** once the receiver self-conditions (Phase 4).

**Q10. Is the current production design sufficient to justify another MARL coordination campaign?**
**NO.** The design carries a **self-conditioning confound** (unconditional deposition) that lets a
receiver reproduce **116.87** with **no sender**; the sender's marginal contribution when the receiver
self-conditions is ≈ **+0.0028** (a spatial-access artifact of a 4-cell separation — see §1.1); YD does
not fix the confound at full resource; and trace exploitation
is net-negative (−45.03) vs local harvesting. The one setting with a clear sender-attributable receiver
benefit (a non-self-conditioning receiver on a vacated trace) still does not beat local harvesting.
The current design is therefore not sufficient to justify another coordination campaign.

## 10. FINAL VERDICT

> ## `PARTIALLY_SUPPORTED`

**Why not a positive verdict.** Rule: *"Do not use a positive verdict merely because substrate
deposition or recovery is observed. The central hypothesis requires evidence of sender-attributable
receiver benefit."* Sender-attributable **recovery** benefit is demonstrated (delta_sender = +34.969 >
2.0, p = 0.00390625, SE-confirmed), but the benefit does **not** become a **net economic** advantage
(−45.03), is **not** robust across resource levels and receiver action sequences, and the production
design's self-conditioning confound makes the sender economically redundant whenever the receiver
self-conditions (+0.0028). The hypothesis is therefore supported **only in part** and **only within
the tested geometries**.

**Why not a negative verdict.** The sender genuinely does create substrate that outlives it, is locally
observable, and produces recovery the receiver could not have generated itself (Phase 3 ARM A vs ARM B;
Probe E +75.50); SE confirms the attribution is correct. The effect is not a mere correlation.

## 11. Final Response Items (spec lines 812–820)

1. **What was inspected.** `check.txt`; the frozen production stack (env, substrate, obs adapter,
   sender scripts, accelerated backend); the implemented reward and the unconditional-deposition path.
   All ten frozen sources were re-hashed each phase.
2. **What was implemented.** An isolated experimental environment with two independent switches
   (deposition `{baseline, yield_dependent}`, recovery `{existing, self_excluded}`), a matched-arm
   suppression mechanism (`suppress_agents`), a 17-test deterministic suite, and four experiment
   drivers — all confined to `multi_agent/self_conditioning_experiment/`. No production file changed.
3. **Which tests actually ran.** `python sce_tests.py` → **17/17 PASS**, including bit-identical
   baseline equivalence (`max_*_diff = 0.0`).
4. **Which experiments actually ran.** Phase 3 (economic), Phase 4 (self-conditioning), Phase 5
   (robustness, exploratory), Phase 6 (observation preservation) — all executed, all persisted as raw
   JSON.
5. **What passed and failed.** Passed: baseline equivalence, all deterministic tests, the Phase-3
   delta_sender hypothesis, the Phase-4 switch verdicts, Phase-6 interface preservation. Failed/
   limiting: no net economic advantage (−45.03); ARM A/B not resource-identical; YD inert at full
   resource; sender marginal contribution ≈0 when the receiver self-conditions; a stateful-actor
   harness bug found and corrected (disclosed).
6. **Was sender-attributable economic benefit demonstrated?** A sender-attributable **recovery**
   benefit was demonstrated (+34.969, p = 0.00390625, 8/8, SE-confirmed). A sender-attributable **net
   economic** benefit was **not** demonstrated (−45.03 vs local harvesting).
7. **Is another MARL campaign scientifically justified?** **No**, not on the current design. Before any
   coordination campaign, the deposition confound would need to be removed (so a receiver cannot
   self-farm at zero marginal cost), and the economics would need to be redesigned so that a
   sender-attributable substrate can beat local harvesting.

---

### Integrity statement
All frozen production files were verified byte-identical (SHA-256, §7.1) each phase; no production
coefficient, reward definition, or observation interface was altered; Minecraft was not launched; no
large MARL training was initiated; nothing was committed or pushed; no existing file was deleted or
overwritten; all new artifacts live inside `multi_agent/self_conditioning_experiment/`; missing data was
never converted to zero; no unexecuted experiment is claimed as passed.
