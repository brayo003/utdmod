# DETERMINISTIC VALIDATION REPORT

**Artifact:** `PHASE2_DETERMINISTIC_VALIDATION`
**Spec:** `check.txt` → `# UTD-MARL: Isolated Self-Conditioning and Sender-Attribution Experiment`, `PHASE 2 — DETERMINISTIC VALIDATION`
**Module:** `multi_agent/self_conditioning_experiment/`
**Verification class:** `UNIT TESTED` + `LIVE OBSERVED` (exact float64 arithmetic, no simulation noise)

---

## 1. Purpose and gate

Phase 2 is the **GATE** between "isolated implementation" and "experiments". The spec states:

> *Run identical deterministic trajectories through the original production environment and the
> isolated BASELINE experimental environment. … Require exact equality where deterministic
> arithmetic permits it. … **Do not proceed if baseline equivalence fails.***

This report discharges that requirement and the seven deposition tests, six recovery tests and
four baseline-equivalence tests named in the spec. **All 17 tests pass.**

- `n_tests = 17`, `n_pass = 17`, `all_pass = true`
- `git_head = e85124f4f4a00077bba9a9f4eee0b6326952835c`
- `source_integrity.all_ok = true` (all 10 frozen production sources hash-match the registered
  SHA-256; the experiment touched **none** of them)

---

## 2. Complete test command

```bash
cd simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/multi_agent/self_conditioning_experiment
python sce_tests.py
```

Raw machine-readable results: `results/phase2_deterministic_validation.json`.
The suite is fully deterministic — fixed seeds, fixed action scripts, no training, no RNG except a
fixed `RandomState(20261213)` for the random joint-action equivalence run.

### Observed console output

```
[backend] activated mode=accelerated bound=AccelGrid accel_sha256=3a6033ecc2ab4813...
[PASS] D1 harvest dry cell (resource=0)
[PASS] D2 harvest partially depleted cell (resource=0.05)
[PASS] D3 harvest full cell (resource>=harvest_yield)
[PASS] D4 zero resource yield produces zero harvest-derived impulse
[PASS] D5 positive resource yield produces positive impulse
[PASS] D6 non-harvest actions do not trigger deposition
[PASS] D7 no other legitimate deposition source on the grid (HARVEST is the only one)
[PASS] R1 receiver recovers from its own trace
[PASS] R2 receiver recovers from a sender-created trace (and only from it)
[PASS] R3 receiver attribution correct under SELF_EXCLUDED
[PASS] R4 environmental substrate evolution is not attributed to either agent
[PASS] R5 suppressed sender deposition does not suppress unrelated sender actions
[PASS] R6 matched replay preserves receiver actions and environmental timing
[PASS] E1 BASELINE == production over 300 random joint actions
[PASS] E2 BASELINE == production on the exact Phase-3 sender/receiver script
[PASS] E3 episode termination identical (max_steps horizon)
[PASS] E4 observation interface identical across the four conditions (blank substrate)

17/17 passed -> results/phase2_deterministic_validation.json
```

---

## 3. Source integrity (PE-1)

Every production file the experiment depends on is read-only and hash-pinned. All checks pass
(`got == expected`):

| Source | SHA-256 (short) |
|---|---|
| `multi_agent/ma_env.py` | `334dfd09f45f0526` |
| `scripts/faithful_marl_env.py` | `e06d3878b7e03d0b` |
| `scripts/phase8_stage3_env.py` | `6bb4f5f1a2dcb733` |
| `scripts/java_faithful_substrate.py` | `52bacdac6565ed5c` |
| `multi_agent/b5_1_direct_m/b51_common.py` | `129f9bcf79f75838` |
| `multi_agent/b5_1_direct_m/b51_obs_adapter.py` | `14dbdfdf037230e6` |
| `multi_agent/ma_sender.py` | `cc5971c6ce03d16f` |
| `multi_agent/b6_trace_transfer_v1/b6_common.py` | `8791e7788e4c914b` |
| `multi_agent/pre_b6_oracle_v2/oracle_v2_common.py` | `fcca9df4c63ed62d` |
| `accelerated_backend/accelerated_substrate.py` | `3a6033ecc2ab4813` |

---

## 4. Results by group

### 4.1 Deposition tests (spec PHASE 2 §Deposition)

Each test performs a single one-step HARVEST at cell `(16,16)` and reads the impulse actually
applied at that cell (`State.externalInput`) and the extent ledger (`State.extentE`).

| # | Test | Verdict | Key evidence |
|---|---|---|---|
| D1 | harvest dry cell (resource = 0) | PASS | BASELINE impulse = **0.12** (full, yield-independent — *the confound*); YIELD_DEPENDENT impulse = **0.0**, extent = **0.0** |
| D2 | harvest partial cell (resource = 0.05) | PASS | BASELINE = 0.12; YD = **0.06** = 0.12 × (0.05/0.1) |
| D3 | harvest full cell (resource ≥ 0.1) | PASS | BASELINE = 0.12; YD = **0.12** (identical at full yield) |
| D4 | zero yield ⇒ zero impulse | PASS | YD impulse = 0.0 **and** extent = 0.0 (no trace block created) |
| D5 | positive yield ⇒ positive impulse | PASS | YD = **0.084** = 0.12 × 0.7 (proportionality holds) |
| D6 | non-harvest actions deposit nothing | PASS | REST / MOVE_N / MOVE_S / MOVE_E / MOVE_W ⇒ impulse = 0.0, extent = 0.0 in **both** modes |
| D7 | HARVEST is the only deposition source | PASS | Both agents REST ⇒ max |impulse| over whole grid = **0.0**; a single HARVEST writes **exactly** `[(16,16)]` |

**Interpretation.** D1–D5 confirm the deposition switch is exactly the intended one: the baseline
path is byte-for-byte the production rule (unconditional `0.12`), while `yield_dependent` scales by
`yield / harvest_yield` and collapses to **nothing** (zero impulse *and* zero extent) at zero yield.
D6–D7 confirm no *other* deposition mechanism was altered — the spec requires "other legitimate
deposition mechanisms remain unchanged", and the only impulse source anywhere on the grid is the
HARVEST action path.

### 4.2 Recovery tests (spec PHASE 2 §Recovery)

| # | Test | Verdict | Key evidence |
|---|---|---|---|
| R1 | receiver recovers from its **own** trace | PASS | receiver(agent 1) BASELINE recovery = **18.74580891219126**; under SELF_EXCLUDED recovery = **0.0** exactly, and `self_attributable == recovery_full` exactly |
| R2 | receiver recovers from a **sender** trace (and only from it) | PASS | receiver recovery with sender present = **35.245020629045335**; with sender suppressed (ARM B) = **0.0** exactly |
| R3 | attribution correct under SELF_EXCLUDED | PASS | receiver never deposits ⇒ SE recovery = BASELINE recovery = 35.245020629045335; `self_attributable` = **0.0** exactly |
| R4 | environmental evolution not attributed | PASS | neither agent deposits ⇒ M-field sum = **0.0**, every `self_attributable` = 0.0, every recovery = 0.0 |
| R5 | suppression does not suppress unrelated sender actions | PASS | positions identical = **true**; sender moved = **true**; `max_M_field_diff` = **0.162** (suppression took effect) |
| R6 | matched replay preserves receiver actions + timing | PASS | `actions_identical` = **true**, `positions_identical` = **true**, `timing_identical` = **true**, `n_steps` = **800** |

**Interpretation.**
- **R1/R3** establish the SELF_EXCLUDED counterfactual is exact at the two extremes that matter:
  a *sole depositor* has `self_attributable == recovery_full` (so SE recovery = 0 exactly), and a
  *never-depositor* has `self_attributable == 0` (so SE recovery = EXISTING recovery exactly). This
  is the algebraic signature of a correctly matched counterfactual.
- **R2** shows the sender-derived recovery is real and is *entirely* attributable to the sender's
  impulse: suppressing only agent 0's deposition drives the receiver's recovery to **exactly zero**.
- **R4** confirms no environmental drift is falsely charged to an agent.

### 4.3 Baseline equivalence (spec PHASE 2 §Baseline equivalence)

Identical deterministic trajectories are pushed through the **production** env (`make_b51_env("A")`)
and the **isolated BASELINE** env (`make_sc_env("BASELINE")`), comparing substrate state, resource
state, agent positions, actions, individual rewards, recovery rewards and termination.

| # | Test | Verdict | Key evidence |
|---|---|---|---|
| E1 | BASELINE == production, 300 random joint actions | PASS | `max_reward_diff = 0.0`, `max_resource_diff = 0.0`, `max_field_diff = 0.0`, records identical, done identical |
| E2 | BASELINE == production, exact Phase-3 script (800 steps) | PASS | all four diffs = **0.0**; records identical; done identical |
| E3 | termination identical | PASS | done flag agrees every step; `prod_t = iso_t = 50` |
| E4 | observation interface identical across 4 conditions | PASS | obs length = **32**, dtype = **float32**, M-channel values identical across BASELINE/YD/SE/YD_SE on blank substrate |

**Interpretation.** Equivalence is **exact** (zero difference), not within tolerance: the isolated
BASELINE path reproduces the frozen production arithmetic bit-for-bit over `3×10²` random and `800`
scripted steps, and the observation schema is untouched by any switch (no new dimensions, no
`transport`, no sender identity). This satisfies the gate's strongest possible evidence standard.

---

## 5. Documented confound (spec PHASE 3 anticipation)

Spec PHASE 3 requires ARM B to "preserve sender movement, occupancy, collision behaviour, resource
depletion, receiver action sequence, environmental timing, initial conditions", and adds:

> *If exact preservation is impossible, document the confound and do not interpret the result as
> clean causal attribution.*

Opening only the sender's impulse is **not** resource-neutral, because the resource field is
endogenously coupled to the substrate:

- resource regeneration reads substrate state (`inh = 1 / (1 + A + D)`), and
- the W2 "successional fertility" coupling makes capacity/regeneration read `M`.

**Measured (LIVE OBSERVED), ARM A vs ARM B on the sender-trace script, 800 steps:**

| Quantity | Preserved? | Value |
|---|---|---|
| Sender + receiver positions / occupancy / collision | **exact** | `positions_identical = true` |
| Action sequence (both agents) | **exact** | `actions_identical = true` |
| Step counter / environmental timing | **exact** | `n_steps = 800` |
| Substrate M field | **diverges** | `max_M_field_diff = 0.1620` |
| Resource field | **diverges** | `max_resource_diff = 19.04` |

**Consequence for interpretation.** ARM A vs ARM B are matched on **movement, occupancy, collision,
actions and timing**, but they are **not resource-identical**. Any `Δ_sender` measured in Phase 3
therefore mixes (i) the direct recovery reward enabled by the sender's trace with (ii) the
endogenous resource-regeneration consequences of that trace. Phase 3 must report both the
substrate-mediated chain and this resource-channel caveat; it must **not** be described as clean
single-channel causal attribution. This is a documented, expected property of the frozen nonlinear
substrate — not a defect of the implementation (verified byte-identical to production in E1/E2).

---

## 6. Verdict

| Gate criterion | Status |
|---|---|
| 7 deposition tests pass | **YES** (D1–D7) |
| 6 recovery tests pass | **YES** (R1–R6) |
| 4 baseline-equivalence tests pass | **YES** (E1–E4), differences exactly 0.0 |
| Production sources unmodified | **YES** (all 10 SHA-256 match) |
| **Phase 2 GATE** | **PASSED** — authorized to proceed to Phase 3 |

**Classification:** `UNIT TESTED` (D1–D7, R1–R4, E3–E4), `LIVE OBSERVED` (E1–E2 exact equivalence,
R5–R6 preservation/divergence). No test was skipped; no missing value was converted to zero; no
unexecuted experiment is claimed to have passed.

**Next:** Phase 3 — Economic Feasibility Experiment (`Δ_sender = R(present) − R(suppressed)` over
the 8 frozen configurations, testing `H0: E[Δ_sender] ≤ 2.0`).
