# UTD-MARL Comprehensive Audit (Stage 0 + Stage 1)

**Date:** 2026-12-23
**Branch:** `defect-correction-baseline`
**HEAD:** `7faec68b27d06ac9004bdcd6a55afda2580d30da`
**Scope of this document:** Stage 0 (repository and experiment protection) and Stage 1
(source-level audit). No invasive implementation, training, environment change, reward
change, substrate change, or protected-artifact modification has been performed.

---

## 0. Prompt decision: recommended hybrid

The user supplied three governing documents:

1. **Master Codex Prompt** ("UTD-MARL Comprehensive Economic, Observability, Learning and
   Sender-Attribution Resolution").
2. **Experiment D** ("Joint-Welfare and Comparative-Advantage Resolution").
3. **Addendum v1.1** to the Master Prompt.

**Recommendation: use a hybrid, with Addendum v1.1 as the governing overlay.**

| Document | Verdict | Role in hybrid |
|---|---|---|
| Master Prompt | Strong scope and integrity rules; **not sufficient alone** | Retained as the backbone: five-issue structure, source audit, controls, deliverables, no-privileged-info and no-fabrication rules. |
| Experiment D | Valuable joint-welfare accounting; **not sufficient alone** | Its `ΔW = W_transfer − W_best_feasible_independent` estimand, regime matrix (short-horizon, late-arrival, heterogeneous, site-constrained), and reward-integrity rule are integrated into the joint-welfare and generalization stages. |
| Addendum v1.1 | **Best single document**; explicitly overrides conflicts | Governing overlay: staged gates A/B/C, turnover as primary economic regime, matched scalar-pheromone baseline, RAW/LOG/BLIND observation arms, field-only ablations, statistics fixes (seed count/gatekeeping, unit of analysis, practical margin), replay validation, and the added verdict questions 9–10. |

**Why the hybrid is better than either standalone:**

- Master alone leaves unattainable multiplicity designs (6 seeds cannot pass Holm for
  ≥4 comparisons), lacks a matched non-UTD baseline, mislabels an M-only ablation as a
  navigation test, and permits later stages to run after failed economic gates.
- Experiment D alone fixes joint-welfare accounting but does not fix the statistical,
  observability, baseline, or staged-gate defects, and its long-lived-agent transfer regime
  is already expected to be negative from the supplied audit and Phase 12.
- Addendum v1.1 fixes the decisive defects. Experiment D's `ΔW` estimand and its
  heterogeneous/site-constrained regimes add useful scope to Stage 3 and Stage 7 without
  contradicting the addendum.

**Reconciliation rules used in the hybrid:**

1. Where Addendum v1.1 conflicts with the Master Prompt or Experiment D, **Addendum v1.1
   wins**.
2. The primary economic regime is the addendum's **4-generation, 400-step turnover**
   inheritance-vs-reset comparison. Joint total return over generations is the primary
   economic endpoint; Experiment D's `ΔW` against the best feasible independent baseline is
   the required joint-welfare estimand within that regime and in the other regimes.
3. The two-long-lived-agents shared-800-step transfer is retained as an
   **expected-negative control**, not as the primary regime.
4. Stage 4 must include the addendum's **matched scalar pheromone** arm, the **RAW / LOG /
   BLIND** arms, and **M_ONLY / B_ONLY / A_ONLY / D_ONLY** ablations.
5. Statistics follow Addendum A6 (fixed-sequence gatekeeping with at most 3 ordered
   primaries at α = 0.05, or ≥8 independent training seeds; practical margin ≥10% of the
   harvest-only baseline; scripted unit = configuration, learned unit = independent
   training seed).
6. The existing Stage 4 RG-2 preregistration is **reviewed and reconciled, not silently
   replaced** (it is explicitly advisory/non-binding and has not been executed).

---

## 1. Stage 0 — Repository and experiment protection

### 1.1 Verified repository state

| Item | Verified value |
|---|---|
| Repository root | `/home/lenovo/Git/new_world` |
| Branch | `defect-correction-baseline` |
| HEAD | `7faec68b27d06ac9004bdcd6a55afda2580d30da` ("Update checkpoints and add redesign runs") |
| Working tree | **Clean** (`git status --porcelain` empty) |
| Uncommitted changes | None |
| Active training/evaluation processes | None found (no relevant Python/training processes running) |

Note: the three Stage2b-D checkpoint files that were previously modified in the working tree
are now committed at HEAD. They are not modified or deleted by this audit.

### 1.2 Protected experiment: Stage2b-D Field Ablation V2

- Protected output directory:
  `simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/diagnostics/stage2b_d_field_ablation/`
- Completed evaluation units verified present:
  `.../stage2b_d_field_ablation/redesign/runs/` contains **72 JSON result units** (72/72).
- Completed checkpoint extension runs verified present:
  `.../diagnostics/stage2b_d_gate2_extension_runs/armB_seed{7,8,9}/latest.ckpt.pt`.
- Protected preregistration and scripts remain in `.../diagnostics/`
  (`STAGE2B_D_PREREGISTRATION.md`, `stage2b_d_*` files).

**Protection rule enforced for all new work:**

- No new experiment will write into `stage2b_d_field_ablation/`,
  `stage2b_d_gate2_extension_runs/`, `stage2b_d_gate2_runs/`, or any `stage2b_d_*` path.
- All new work uses an independent workstream directory:
  `simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/multi_agent/comprehensive_resolution/`
  with its own scripts, manifests, seeds, and output subdirectories.
- No changes to `ma_env.py`, `ma_runner.py`, `ma_sender.py`, or frozen substrate/reward code
  are made for the audit or for new experiments. Observation/reward variants, when later
  justified, will be isolated wrappers or separate modules.

### 1.3 Stop-condition check (Stage 0)

| Stop condition | Status |
|---|---|
| Active Stage2b-D run would be affected | **No conflict** — no active run; outputs untouched |
| Working tree contains conflicting uncommitted changes | **No** — clean |
| Production implementation cannot be identified | **No** — identified below |
| Reward contradicts supplied economic assumptions | **No** — matches (see §2.2) |
| Missing required data | **Econ scripts absent** (see §3); recorded, not fabricated |
| Existing preregistration conflict | **No blocking conflict** — Stage4 RG-2 is advisory and not executed; must be reconciled before any execution |

---

## 2. Stage 1 — Source-level audit

### 2.1 Production environment (verified by import and source)

**Source of truth:** `simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/multi_agent/ma_env.py`
(factory `make_ma_env`; class `MATwoAgentEnv`, subclass of `Stage3Env`, which subclasses the
frozen `FaithfulMARLEnv`).

Verified by instantiating `make_ma_env("A", seed=0)`:

| Parameter | Verified value |
|---|---|
| Grid | `32 × 32` |
| Agents | `2` |
| Default `max_steps` | `800` |
| `harvest_yield` | `0.1` |
| `impulse_magnitude` | `0.12` |
| `resource_regen_rate` | `0.02` |
| `initial_resource` | `100.0` |
| `reward_survival` | `0.01` |
| `reward_resource` | `1.0` |
| `reward_degradation` | `-0.5` |
| `reward_recovery` | `0.3` |
| Observation dimension | `32` |
| Action count | `6` (`HARVEST=0`, `REST`, `MOVE_N/S/E/W`) |

**Note on W2 coupling:** `make_ma_env` defaults to `coupling=True`, which sets
`memory_coupling="succession_fertility"`, but the default `kappa_cap=0.0` and
`kappa_regen=0.0` make `cap_boost = 1 + 0·g(M) = 1` and `regen_boost = 1 + 0·g(M) = 1`.
Therefore the production default is **numerically identical to coupling-off**; `coupling_active`
is `True` but no reward or resource difference is produced. The older 4×4
`faithful_marl_env.py` is not used as the production environment; it is only the frozen base
class whose reward constants and substrate interface `ma_env.py` inherits.

### 2.2 Exact reward implementation

Authoritative implementation: `MATwoAgentEnv.step`, lines 269–291 of `ma_env.py`, identical in
structure to `FaithfulMARLEnv.step` / `Stage3Env.step`:

```python
r_survival = self.reward_survival
r_harvest  = self.reward_resource * yields[i] if a == HARVEST else 0.0
r_degrade  = self.reward_degradation * max(0.0, st.fieldDepth - pre_D[i])
eligible   = (st.activation < 0.01 and st.memory > 0.1)
r_recovery = self.reward_recovery * st.memory if eligible else 0.0
r = r_survival + r_harvest + r_degrade + r_recovery
```

With production constants this is:

```
r_i = +0.01
      + 1.0 * min(0.1, resource_at_cell) * [action == HARVEST]
      - 0.5 * max(0, D_post - D_pre)                 (D at own cell)
      + 0.3 * M_post * [A_post < 0.01 and M_post > 0.1]
```

Key implementation details:

- `yields[i]` is computed after movement and before substrate integration; it equals
  `min(harvest_yield, resource[y, x])`. Resource is depleted by that yield before reward.
- `pre_D[i]` is captured **before** substrate integration; `st` in the reward block is the
  **post-integration** state. Thus the degradation penalty is applied to an increase in `D`
  caused by the step's impulses.
- Recovery eligibility is checked on the **post-integration** state at the agent's own cell.
- Harvest and recovery are mutually exclusive at a given cell/step because harvest requires
  `action == HARVEST` while recovery is paid on the post-step state; in the production
  environment a HARVEST step typically leaves `A` high enough to fail `A < 0.01`, so resting
  is required for recovery.
- The reward is **creator-agnostic** and **agent-local**: no term attributes substrate to the
  agent that deposited it, and there is no team-reward term.

Direct recovery-versus-harvest comparison: `0.3 * M > 0.1` ⇒ `M > 1/3`. This is a local
per-step threshold and does not by itself determine full-episode return (survival, movement,
activation eligibility, horizon, and resource effects also matter).

This matches the supplied economic audit and independently matches the Phase 12
reconstruction (`max_abs_residual = 0.0`; see §3).

### 2.3 Exact observation implementation

Implemented in `MATwoAgentEnv._obs_single` and `_block_on` (`ma_env.py` lines 131–154).

**Layout (32 float32 values, indices 0–31):**

| Indices | Content | Order inside each 6-vector |
|---|---|---|
| `0–5` | Agent's own cell | `[A, M, D, B, S, res_norm]` |
| `6–11` | Neighbour `(dx=0, dy=-1)` (N if y increases south) | same |
| `12–17` | Neighbour `(dx=0, dy=+1)` (S) | same |
| `18–23` | Neighbour `(dx=-1, dy=0)` (W) | same |
| `24–29` | Neighbour `(dx=+1, dy=0)` (E) | same |
| `30–31` | Normalised own position `[x/(w-1), y/(h-1)]` | — |

Where the five substrate fields are, in order:

```
OBS_FIELDS = ("activation", "memory", "fieldDepth", "baseline", "structuralResistance")
             A            M         D            B          S
```

and `res_norm = resource[y, x] / max(1.0, initial_resource)`.

Boundary handling: if a neighbour is out of bounds, that entire 6-vector is zeros (all five
substrate fields, resource, and position component for that block are zero). This matters for
replay validation at grid edges (see Addendum A8).

Observation modes:

- `full`: as above.
- `m_ablation`: `M` (block index 1) is zeroed in all five blocks.
- `resource_only`: the five substrate fields are zeroed in all five blocks; resource and
  position remain.

**Leakage check:** the observation contains only local substrate/resource values and the
agent's own normalised coordinates. It contains **no target coordinates, no sender position,
no trace identity, and no privileged global M map**. A receiver can observe M only within
Manhattan radius 1 of its current cell.

### 2.4 Exact policy architecture and policy sharing

**Source:** `ma_runner.py` (`make_shared_policy`, `run_episode_two_agent`, `joint_update`) and
`UTD_STAGE_C_CALIBRATION/scripts/MARL_LEARNING/ppo_architecture.py`.

- `PPODiscreteActor(observation_dim=32, hidden_dim=64, n_actions=6)`:
  - `input_projection` is `nn.Identity()` because `observation_dim == 32`.
  - `feature_extractor`: `Linear(32, 64) → ReLU → Linear(64, 64) → ReLU`.
  - `action_head`: `Linear(64, n_actions)`.
  - Xavier-uniform initialisation with ReLU gain; biases zeroed.
  - **No actor-side observation normalisation** (the critic has a `normalize` flag that is a
    no-op in `forward`).
- `PPOCritic(observation_dim=32, hidden_dim=64)`:
  - `Linear(32, 64) → ReLU → Linear(64, 64) → ReLU → Linear(64, 1)`.
- **Policy sharing:** `make_shared_policy` creates **one** `PPOAgent` containing one actor
  and one critic, shared by both agents. In `run_episode_two_agent`, both agents sample from
  the same actor and read the same critic. `joint_update` concatenates both agents' rollout
  buffers and performs a single PPO update on the shared parameters.
- Therefore the current architecture is **not independent sender/receiver PPO**. It is a
  single shared policy trained on both agents' per-agent rewards. Any claim about a
  "negative sender gradient" must be derived from this actual shared-parameter update, not
  from comparing isolated returns.
- The frozen Gate-2 policy used in earlier experiments has a **5-action head** excluding
  HARVEST (`ACT_MAP = [REST, MOVE_N, MOVE_S, MOVE_E, MOVE_W]`). The 6-action head
  (`n_actions=6`, HARVEST reachable) is constructed by `make_shared_policy(..., n_actions=6)`
  and by `ma_sender.make_six_action_receiver` / `make_pb_receiver`; the latter are documented
  as untrained scaffolds unless separately trained.

### 2.5 Collision implementation

Implemented in `MATwoAgentEnv.step`, lines 193–207 (`ma_env.py`):

1. For each agent, a movement action proposes `(x + dx, y + dy)` clamped to the grid;
   REST/HARVEST/non-move actions propose the agent's current cell.
2. Count how many agents propose each destination.
3. An agent moves to its proposed destination **only if that destination was proposed by
   exactly one agent**; otherwise it stays at its current position.

Consequences:

- Two agents cannot enter the same cell in the same step.
- A sender that stays on the target cell (proposing its own cell) blocks a receiver from
  moving into that cell: both propose the same destination, so neither moves (the sender
  also stays, which is its intent).
- If one agent leaves a cell and another enters it in the same step, the proposals are
  distinct and the move succeeds.
- Harvesting is applied after movement resolution, at the post-movement position.

### 2.6 Activation and M recovery conditions

- Recovery eligibility in `ma_env.py` (and `FaithfulMARLEnv`/`Stage3Env`):
  `st.activation < 0.01 and st.memory > 0.1` on the **post-integration** cell state.
- Recovery reward: `0.3 * st.memory`.
- Physical substrate evolution is delegated to the frozen
  `AccelGrid.integrate(...)` / `java_faithful_substrate` path. `ma_env.py` only routes
  per-agent impulses and extents into that integrator; it does not change substrate equations
  or coefficients.
- A HARVEST action adds `impulse_magnitude = 0.12` and extent `1.0` at the agent's cell.
  Activation `A` is elevated by deposition and must decay below `0.01` before recovery is
  eligible; `M` must simultaneously exceed `0.1` (and for recovery to beat harvest,
  `M > 1/3`).
- Occupancy and activation eligibility are separate events: a receiver may physically enter a
  vacated cell before `A < 0.01`, then wait or harvest until eligible. The new Stage 3
  timeline instrumentation must measure these separately.

### 2.7 Existing relevant evidence (preserved, not re-run)

| Work | Existing conclusion | Source location |
|---|---|---|
| Gate2 | Registered conjunctive result `NO EVIDENCE`: full spatial substrate improved over resource-only/sham, but M-specific observation necessity was not established. | Stage2b-D / Gate2 reports |
| Phase12D | Scripted reciprocal exchange produced positive partner-associated recovery, but gains were essentially identical to self-conditioning; no additional exchange welfare. | `multi_agent/phase12d_mutual_viability/` |
| Phase12 economics | Reward reconstruction exact (`max residual 0.0`); break-even `M > 1/3`; separate-trace sender-attributable gain only `+4.76`; sender return ≈ 0; co-located joint deposition is the one material inter-agent regime. | `multi_agent/phase12_substrate_economics/` |
| Phase13A | Scripted substrate effects existed without demonstrated functional advantage under tested comparisons. | Phase13A artifacts |
| Phase14I | Learned policy failed to retain scripted recovery behaviour: `POLICY_RETENTION_FAILURE`. | `multi_agent/phase14i_autonomous_discovery_diagnostics/` |
| B5.1 | Tested policy did not demonstrate M-specific productive behaviour (valid negative for that configuration). | `multi_agent/b5_1_direct_m/` |
| B6 | Sender remaining on its own trace blocked receiver exploitation; sender incremental reward negligible. | `multi_agent/b6_trace_transfer_v1/` |
| N1-C / N1-D | Neighbourhood context improved next-window dM prediction over local M; N1-D did not show usable history beyond matched present-state information. | `PHASE_N1*` reports |
| Stage4 RG-2 | Advisory, non-binding preregistration exists; **not executed**. Uses sender leave + receiver start distance 7, T_dwell 400, arms A–E; waiting behaviour unresolved. | `multi_agent/stage4_sender_attribution_design/` |
| Oracle v2 | Registered four-cell criterion (≥4 eligible cells within radius 3, M ≥ 0.5) failed (`O0`); single-cell economic exploitability was not tested. | `multi_agent/pre_b6_oracle_v2/` |
| Stage1B | Scripted farmer/seeker demonstrated gradient exploitation after encountering a local M gradient. | `diagnostics/STAGE1B_FARMER_SEEKER_REPORT.md` |
| Stage2b-D | Protected; complete; 72/72 evaluation units present. | `diagnostics/stage2b_d_field_ablation/` |

### 2.8 Existing registered protocols

- `diagnostics/STAGE2B_D_PREREGISTRATION.md` — protected; frozen observation-ablation design
  on Gate2 arm-B policies.
- `multi_agent/stage4_sender_attribution_design/STAGE4_PREREGISTRATION.json` — advisory only
  (`binding: false`), never executed; uses RG-2 (dwell-then-leave) with 8 fixed configs,
  receiver start distance 7, T_dwell 400, and primary estimand `Δ_sender` (Arm A − Arm B
  fixed replay). It is **not** silently replaced; the new protocol will cite it and document
  where the hybrid differs (notably: start distance 3 primary / 6 secondary, turnover regime,
  matched pheromone baseline, and the addendum's gate structure).
- `multi_agent/pre_b6_oracle_v2/ORACLE_V2_EXPERIMENT_SPEC.md/.json` — frozen and failed under
  its own four-cell criterion; criterion not rewritten.

---

## 3. Economic audit figures: reproduction status

### 3.1 Independently verified in this audit

| Claim | Status |
|---|---|
| Production reward terms and constants (`+0.01`, `+0.1` harvest at yield 0.1, `-0.5·max(0,ΔD)`, `+0.3·M` under `A<0.01 ∧ M>0.1`) | **Verified from source** (`ma_env.py`, `faithful_marl_env.py`) and runtime import. |
| Break-even `M > 1/3` for direct recovery vs harvest | **Verified from source**; also independently verified in Phase 12 with exact reward reconstruction (`max residual 0.0`). |
| Observation is local radius 1, 32-dim, no target/sender leakage | **Verified from source** and runtime observation dump. |
| Policy is a single shared actor/critic across both agents | **Verified from source** (`ma_runner.py`). |
| Collision blocks conflicting destination proposals | **Verified from source** (`ma_env.py`). |

### 3.2 Not yet independently reproduced

The economic audit scripts `econ1.py`, `econ2.py`, `econ3.py`, `econ4.py`, and `gen_vt.py` are
**not present in the repository** (searched the full tree). Therefore the following supplied
numbers remain **unverified** until the scripts are supplied or an independent reproduction is
implemented and labelled as such:

- Lone-agent frontier (`T_h` sweep; best 124.9 vs harvest-only 88.0).
- Vacated single-cell trace table (`D = 200…800`; `D=400` receiver total 168.8).
- Spread trace result 56.6.
- Joint 800-step welfare table (202.9 / 218.9 / 220.1 vs 249.7).
- Receiver horizon sweep (`L = 100…600`; `D=400` 96.6 vs 44.0 at `L=400`).
- Recovery-coefficient `k` sensitivity table.
- Turnover reference numbers (no-inheritance 176.0 vs inheritance 266.3; per-generation
  44.0 / 87.9 / 76.7 / 57.6).
- Field profile table (`A/M/D/B` by distance at first recovery-eligible step) and the derived
  claim that M falls 50–150×/cell beyond `d=2` while A/D/B fall ~3×/cell.
- Blind-discovery probabilities (distance 2: 0.801; 4: 0.605; 6: 0.529; 8: 0.46) — reported
  as Stage2b-D calibration figures, not re-derived in this audit.

**Do not fabricate these values.** Stage 2 will either commit the supplied scripts unchanged
into the new workstream directory and reproduce them, or implement an independent
reproduction explicitly labelled "independent reproduction, not the missing original scripts."

---

## 4. Unverified or qualified claims

1. **"Independent PPO sender receives a negative gradient"** — not established; current code
   uses a shared actor/critic across both agents. Must be analysed from the actual shared
   update.
2. **M-only ablation as a navigation test** — invalid according to the supplied field profile;
   A/D/B carry the long-range signal. New diagnostics must include field-only arms.
3. **Spread-trace / B6-async economic relevance** — expected dominated under production
   reward; not to be reused as an economic claim.
4. **Oracle v2 scope** — its O0 result is valid under the registered four-cell criterion, but
   does not establish that a single concentrated cell is economically useless.
5. **Short-horizon / turnover advantage** — economically plausible from the supplied audit
   (a pre-existing trace can pay 2.2–2.4× harvest for a ≤400-step receiver, while self-building
   does not pay), but not yet reproduced in this repository.
6. **Joint welfare** — one-way transfer among two long-lived agents is reported to reduce
   joint return; must be tested with full accounting (sender + receiver), not inferred from
   receiver gain alone.

---

## 5. Dependency-ordered hybrid plan (Stage 2 → Stage 8)

All new artifacts go under
`simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/multi_agent/comprehensive_resolution/`
with independent manifests, seeds, and output paths.

### Stage 2 — Reproduce economic baseline

- If supplied, commit `econ1.py`–`econ4.py` and `gen_vt.py` **unchanged** to the workstream
  directory and run them on the production environment.
- If still absent, implement an independent reproduction clearly labelled as such.
- Reconcile with `phase12_substrate_economics/` (do not redo its exact reward
  reconstruction, break-even, or self-conditioning control).
- Deliverable: reproduction record with reference-vs-observed table and any discrepancies.

### Stage 3 — Single-cell physical/economic attribution (Gate A)

- Production 32×32 env, blank substrate, D=400 primary (plus dwell sweep), sender leaves to
  a park cell ≥10–12 away, receiver starts at distance 3 primary / 6 secondary with HARVEST
  available and finite horizon.
- Measure collision/timeline events separately: last sender harvest, first move away,
  confirmed departure, receiver first move, arrival, first `A<0.01`, first `M` threshold,
  first recovery reward, last eligible step; save full A/M time series at target.
- Scripted arms: harvest-in-place, true vacated trace, spatially scrambled trace,
  sender-suppressed, self-build, local M-gradient oracle, privileged target oracle,
  no-recovery control.
- Add turnover regime (4 generations × 400 steps; inheritance vs reset-at-handover; start
  distance 3 primary / 6 secondary) as primary economic setting per Addendum A2.
- Integrate Experiment D regimes: short-horizon, late-arrival, heterogeneous capability,
  site-constrained availability; joint-welfare estimand
  `ΔW = W_transfer − W_best_feasible_independent`.
- **Gate A pass:** receiver that must travel under real collision rules, with HARVEST
  available, beats (i) own harvest-in-place by ≥10% of that baseline, (ii) self-build, and
  (iii) sender-suppressed, in ≥7/8 configurations. If fail: stop and report
  "not economically viable under a realistic timeline."

### Stage 4 — Receiver observability and learning diagnostics (Gate B)

- Observation distribution diagnostics, M-by-distance, M-channel pre-activation/gradient,
  action probabilities conditional on M, causal input interventions.
- Field-only ablations: M_ONLY, B_ONLY, A_ONLY, D_ONLY.
- Pre-registered scaling arms: RAW, LOG
  (`T(x)=sign(x)·log10(1+|x|/1e-8)/8` on A, M, D, B, S at all five blocks), BLIND; start
  distance 3 and 6.
- Matched scalar-pheromone baseline (A4): field P, +delta on HARVEST, 4-neighbour diffusion
  d, decay 0.9998; calibrate (delta, d) on sender-only D=400 vacated-trace M profile within
  radius 6 before any receiver result; same scaling and reward.
- Validate any replay simulator against the real env on obs, reward, and positions, including
  random-walk edge cases.
- **Gate B pass:** at least one deployable interface reaches ≥2× blind-exploration discovery
  at start distance 6, or restrict scope to start distance ≤3 and state it.

### Stage 5 — Learned receiver (Gate C)

- Train/evaluate under true trace, no trace, spatial sham, M ablation, and justified
  scaling/interface arms; separate discovery from exploitation.
- Unit of analysis = independent training seed; use fixed-sequence gatekeeping with ≤3
  ordered primaries or ≥8 seeds; margin and seed rules per Addendum A6.
- **Gate C pass:** learned receiver reaches ≥50% of scripted-oracle return in ≥4 training
  seeds. If fail: do not run Stage 6.

### Stage 6 — Sender incentive and learning (exploratory)

- First document shared-parameter update and sender cost against its best alternative
  (not pure harvest).
- Confirmatory arms use scripted sender; learned sender is exploratory only under turnover
  (vacating exogenous) or one pre-registered incentive variant with original creator-agnostic
  reward retained as control.

### Stage 7 — Joint welfare and generalization

- Full joint accounting (`sender + receiver`), per-regime `ΔW`, spatial-sham and no-transfer
  controls, sender opportunity cost, turnover inheritance vs reset, and generalization across
  unseen target coordinates, dwell durations, start positions, horizons, trace ages, and seeds.
- Report unsuccessful regimes and expected-negative controls.

### Stage 8 — Final evidence synthesis

- Answer the five issues independently with categories
  CONFIRMED / PARTIALLY CONFIRMED / NOT CONFIRMED / RESOLVED / STILL OPEN.
- Answer all integrated verdict questions, including addendum questions 9 (turnover
  inheritance advantage) and 10 (UTD vs matched scalar pheromone).
- Reconcile against Gate2, Phase12D, Phase13A, Phase14I, B5.1, B6, N1-C/N1-D, Oracle v2, and
  Stage4 RG-2 without rewriting prior findings.

---

## 6. Immediate next action

Stage 2: obtain/commit the supplied economic scripts (`econ1.py`–`econ4.py`, `gen_vt.py`) into
the new workstream directory unchanged and reproduce the reference numbers; if they remain
unavailable, implement an independent reproduction labelled as such. No Stage 3+ execution
begins until Stage 2 reconciliation is recorded.
