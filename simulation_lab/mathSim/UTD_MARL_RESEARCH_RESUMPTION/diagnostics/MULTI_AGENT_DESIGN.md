# MULTI_AGENT_DESIGN.md

**Stage A deliverable — proposed experimental design (PROPOSAL, not yet registered)**
Companion to `MULTI_AGENT_IMPLEMENTATION_AUDIT.md`. Mission: `check.txt`. This document defines
hypotheses, arms, environment, observation restrictions, update synchronization, controls, metrics, and
**proposed** (uncalibrated) success criteria. Nothing here is executed until Stage B is authorized.

---

## 1. Hypotheses (PHASE 1)

- **H1 (transfer):** an agent can modify the shared UTD substrate such that another agent **subsequently
  exploits** it, without direct communication.
- **H2 (utility):** that deposited information **improves collective task performance** relative to private
  substrates.

Distinguish four links (the brief's evidence chain):
`substrate modification → cross-agent reception → behavioural response → collective utility`.
Passing one link does **not** establish the next.

**Explicit negative prior to beat.** Phase 4 trained **two independent learned agents** on the *same*
`FaithfulMARLEnv(n_agents=2)`; the blind (`resource_only`) agent **tied/beat** the sighted agents
(`RESUMPTION_FINDINGS_REPORT.md` Part 5). Phase 5 localized the blocker to **discoverability/utility**: a
mobile agent's cell holds `M ≈ 1e-5`, so any `β·M` incentive is negligible vs. the ~+10 cost of forgoing a
harvest. **A design that does not make the sender's trace consequential will reproduce that null.**

---

## 2. The central design decision (must be resolved before Stage B)

The substrate's *default* trace is faint and not obviously worth walking to. Two families of design:

- **Option 1 — Keep the existing task; rely on the recovery reward.** Uses the production reward
  `0.3·M·[A<0.01 ∧ M>0.1]`. **Documented problem:** this gate is *structurally unreachable* at a mobile
  agent's cell (Phase 5 Stage A: gate opens for **no** policy; M reaches only ≈0.083). → **Not viable**.
- **Option 2 — Make the trace consequential via a documented harness coupling (recommended).** Reuse the
  **W2 fertility coupling** already validated in **Phase 8 Stage 3** (`phase8_stage3_env.py`,
  `g_saturating`; M modulates resource capacity/regen). It produced a **real causal M→fertility→reward**
  channel (+10.51 intact vs M-ablated, 16/16 start cells). Substrate physics are **untouched** — the coupling
  lives in the task/resource layer, exactly like the existing reward. **Caveat to register:** Phase 8 also
  found the benefit is **amount-driven, not content-driven** (spatially scrambled M matched intact). The
  design must therefore include a matched-magnitude control (Arm C) and treat "content vs amount" as an
  explicit question, not an assumption.

> **RESOLVED (user, 2026-12-12): Option 2 adopted.** Task = W2 **succession-fertility** coupling via
> `scripts/phase8_stage3_env.py :: Stage3Env(memory_coupling="succession_fertility")`. This subclass
> **never touches the substrate** — it replaces only the harness regeneration step (resource bookkeeping) and
> is proven **bit-identical** to `FaithfulMARLEnv` when off (`verify_baseline_equivalence_stage3()`). It
> exposes `coupling_input ∈ {real, zero, shuffle, uniform}` — i.e. the INTACT / M-ABLATION / SHAM-M /
> RESOURCE-MATCHED surrogates — so THE SAME frozen class supplies the task *and* the content-vs-amount
> controls. `kappa_M`, `kappa_R`, `M_ref` will be **calibrated by a short pilot before launch** (not assumed).

---

## 3. Environment (PHASE 2)

- **Reuse** `FaithfulMARLEnv(n_agents=2, grid_size=(32,32))` and the **accelerated** substrate
  (`AccelGrid`); do **not** simplify UTD to a scalar field.
- Two agents, **one shared spatial environment**, **independent positions/actions**, **no messaging**.
- **Agent 0 = Sender** (deposits), **Agent 1 = Receiver** (exploits); roles are **swapped** for the reverse
  direction (requirement: role reversal).
- **Observation restriction (PHASE 5):** each agent sees only its own 32-D local observation
  (own cell `[A,M,D,B,S,res]` + 4 neighbours + own position). **No other-agent position / action / reward /
  history.** The substrate is the only information channel; **resource depletion is a controlled confound**.
- **Policy:** **shared actor/critic** (parameter sharing) controlling both agents — the standard, minimal
  choice; `PPOAgent` already supports it. Separate policies are an alternative if sharing proves limiting.
  **No centralized critic** unless justified and documented.

### Update synchronization (PHASE 7)
Keep the existing **accumulate-then-integrate** semantics: gather both agents' impulses into `ext`, call
`grid.integrate(...)` **once** per step. This is already order-independent and reproducible. For **Arm B
(private)**, own two `AccelGrid`s and integrate each once per step. **Validate** any new driver against the
current single-agent (agent-1-only) trajectory before trusting results.

---

## 4. Experimental arms (PHASE 3) — 4 matched conditions

| Arm | Configuration | Purpose | Reuse |
|---|---|---|---|
| **A** | Shared **full** UTD | main treatment | `FaithfulMARLEnv(obs_mode="full")` |
| **B** | **Private** substrates (one per agent) | does *sharing* matter? | NEW: 2 × `AccelGrid` |
| **C** | Shared **spatially scrambled** UTD | does *spatial organisation* matter? | `ShamMARLEnv` (joint permutation of A,M,D,B,S per episode; marginals preserved exactly) |
| **D** | Shared, **sender-contribution removed** before receiver observes | does the receiver use *the sender's* deposit? | NEW: counterfactual (D1/D2 below) |

**Arm D mechanism (recommendation):** primary = **D2 replay** — run the identical sender trajectory twice,
once *with* and once *without* the sender's impulses; compare receiver behaviour between the two. Secondary =
**D1 shadow-substrate** — present the receiver `shared − shadow_sender`, where `shadow_sender` received only
the sender's impulses, isolating the sender-attributable residual. Both reuse the frozen `integrate`; **neither
clears the whole substrate nor removes naturally-occurring environmental state**. If a clean attribution proves
impossible, **report the limitation** rather than fabricate it (per brief).

**Pending sub-arm (from PHASE 8 caveat):** a **matched-magnitude / permuted-M** control (Phase 8 Stage 3B
pattern) to separate *content* from *amount*, if time permits.

---

## 5. Tests (PHASE 4)

- **Test 1 — Cross-agent information transfer (mandatory).** Sender interacts with a designated opportunity;
  record substrate state + sender-attributable change; receiver approaches without direct info; measure
  identification / selection / movement response / exploitation. **Both directions.** Reception delays:
  immediate / short / intermediate / long.
- **Test 2 — Complementary collective task (mandatory).** One agent discovers useful sites; the other can
  exploit them; neither sees the other's position/actions. Measure collective completion, time-to-completion,
  resource utilisation, duplicate visits, unproductive movement, receiver exploitation of sender-discovered
  opportunities, and performance vs **private substrate (Arm B)**. Do **not** use reward alone as proof of
  coordination — establish causal association with the sender's deposit.
- **Test 3 — Persistence (mandatory).** Deposit → receiver receives after progressively longer delays; measure
  identification, exploitation, degradation, and recovery after disturbance. Operational bridge to the later
  robustness campaign (not a substitute for it).

---

## 6. Controls against false positives (PHASE 5)

No direct messaging · no access to the other's position/actions · no hidden centralized channel · **matched
initial conditions across arms** (same snapshot + starts) · matched opportunity distributions · reproducible
seeds · **role reversal** · **counterfactual (Arm D)** · identical task objectives/rewards across arms · **no
changes to substrate numerics** except the registered interventions. Use **paired initial states** and
deterministic replay where possible; document unavoidable differences.

---

## 7. Evaluation and success gates (PHASE 8) — thresholds to be CALIBRATED before launch

Gates are **functional**, not claims of generality. **Do not invent thresholds after seeing results**; calibrate
each against the environment's own seed-to-seed variability from a short pilot, then register.

| Gate | Criterion (structure) | Threshold |
|---|---|---|
| **G1** Deposition | Sender measurably modifies substrate at the opportunity | calibrate (e.g., Δfield > noise floor) |
| **G2** Reception | Receiver identifies sender-origin info without direct comms | calibrate (vs permutation null) |
| **G3** Causal dependence | Removing sender's contribution reduces receiver exploitation | Arm A vs Arm D, calibrated |
| **G4** Spatial dependence | Scrambling spatial organisation reduces exploitation | Arm A vs Arm C, calibrated |
| **G5** Collective utility | Shared UTD > private substrates on the task | Arm A vs Arm B, calibrated |
| **G6** Directional transfer | Works both A→B and B→A | both directions pass |
| **G7** Persistence | ≥1 nonzero delay retains usable info | calibrated delay curve |

If a gate cannot be evaluated reliably within budget → mark **INCONCLUSIVE**, never force a pass.

---

## 8. Budget & structure (PHASE 6)

- **Two stages.** **Stage 1 — minimal functional validation** (2 agents, 4 arms, both directions, short matched
  evaluation, reuse existing policy if possible). **Stage 2 — coordination validation** (complementary task,
  shared vs private, scramble control, delays) — **proceeds only if Stage 1 shows real cross-agent transfer.**
- "~1 hour" is an **engineering budget**, not a promise. Fix episode counts from a short **runtime pilot**.
- Use a **justified small number of seeds**; **do not manufacture statistical certainty** from a small sample.

---

## 9. Fidelity guarantees (PHASE 7) — non-negotiable

Preserve Numba-accelerated substrate, `parallel=True`, threading config, numerical parameters, equations,
transport, and RNG semantics. Do **not** disable Numba, switch to a slow backend, replace the substrate with
an approximation, or simplify the five-field equations. Any unavoidable update-ordering change must be tested
against the original single-agent trajectory and documented.

---

## 10. Deliverables (PHASE 9)

`MULTI_AGENT_DESIGN.md` (this file) · `MULTI_AGENT_IMPLEMENTATION_AUDIT.md` · `MULTI_AGENT_RESULTS.md` (to be
produced after execution) · machine-readable raw results + config snapshots · a final decision artifact
stating which of G1–G7 passed / failed / were inconclusive.

---

## 11. Resolved decisions (user, 2026-12-12)

1. **Task / trace: Option 2 — W2 succession-fertility coupling** (`Stage3Env`, substrate untouched; kappa to
   be pilot-calibrated).
2. **Policy: one shared actor/critic** controlling both agents (parameter sharing).
3. **Arm D: BOTH** — **D2 replay** as primary, **D1 shadow-substrate** as a cross-check.
4. **Reuse existing trained weights first**; pilot a short retrain only if the frozen policy cannot operate
   in the 2-agent task.
5. **Seeds / episodes:** fixed by the runtime pilot (not assumed).

---

## 12. Proposed Stage B implementation plan (EXECUTION — awaiting explicit authorization)

**Design principle:** all new code is *additive* and lives in new files under
`UTD_MARL_RESEARCH_RESUMPTION/multi_agent/`. **No existing source is modified**: `faithful_marl_env.py`,
`java_faithful_substrate.py`, `stagec_env.py`, `phase8_stage3_env.py`, `accelerated_substrate.py`,
`ppo_architecture.py`, and every Gate-2 artifact stay byte-for-byte unchanged.

**B1. Two-agent env adapter** — `multi_agent/ma_env.py`
- Subclass `Stage3Env` (thus `FaithfulMARLEnv`) with `n_agents=2`, `memory_coupling="succession_fertility"`.
- Arm A: shared grid (default). **Arm B:** override to own **two `AccelGrid`** instances — agent 0's impulse
  → grid0, agent 1's impulse → grid1, each `integrate` once/step; obs reads only the owner's grid.
- **Arm C:** reuse `ShamMARLEnv`-style per-episode joint field permutation (observation-level).
- **Arm D:** (D2) replay with sender impulses withheld; (D1) shadow grid receiving only sender impulses,
  receiver sees `shared − shadow`.
- Emits per-agent `last_records`; keeps the accumulate-then-integrate ordering.

**B2. Shared-policy two-agent driver** — `multi_agent/ma_runner.py`
- One `PPOAgent`; both agents act from the shared actor; per-agent `RollbackBuffer`; joint `PPOAgent.update`.
- Sender/receiver role assignment + **role reversal**; matched starts across arms; delays for Test 3.

**B3. Fidelity pre-checks (mandatory before trusting any number)** — `multi_agent/ma_verify.py`
- (i) `Stage3Env(memory_coupling off)` **bit-identical** to `FaithfulMARLEnv` (reuse the shipped verifier).
- (ii) 1-agent **agent-1 trajectory** under the new driver reproduces the current single-agent trajectory
  (same RNG bases) — *no update-ordering regression*.
- (iii) powered-on coupling with `kappa=0` → bit-identical (guards the coupling layer).

**B4. Runtime pilot** — `multi_agent/ma_pilot.py`
- Fix episode counts (runtime), calibrate `kappa_M/kappa_R/M_ref` and the G1–G7 **numeric thresholds** against
  the env's own seed-to-seed variability, and confirm the frozen policy operates (else brief retrain).

**B5. Calibrated experiment** — `multi_agent/ma_campaign.py` → `MULTI_AGENT_RESULTS.md` +
`multi_agent_decision.json` (G1–G7 passed/failed/inconclusive).

**Stage B will NOT begin until you explicitly authorize it.** Two review points before execution: after
**B3** (fidelity) and after **B4** (pilot-calibrated thresholds).
