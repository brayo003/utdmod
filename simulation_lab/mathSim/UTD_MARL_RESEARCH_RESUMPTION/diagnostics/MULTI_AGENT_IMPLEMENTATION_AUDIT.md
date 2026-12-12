# MULTI_AGENT_IMPLEMENTATION_AUDIT.md

**Stage A deliverable — read-only repository & experiment audit**
Mission brief: `check.txt` (Two-Agent Shared-Substrate Information Transfer and Coordination Experiment),
PHASE 0–10. Scope of this document: PHASE 0 (repository audit) and the feasibility findings that
constrain the design. **No source file, config, checkpoint, or evidence artifact was modified.**

Author: Codex agent · Date: 2026-12-12 · Gate 2 status: COMPLETE (see `stage2b_d_gate2_runs/gate2_decision.json`).

---

## 0. TL;DR

1. **The environment already supports two agents.** `FaithfulMARLEnv` is built with `n_agents=2`; the
   Gate-2 harness simply *pins agent 0 to REST* and learns only agent 1. The substrate is **shared and
   synchronized**: both agents' impulses are accumulated and applied at a single `grid.integrate(...)`
   boundary. This is exactly the "accumulate → apply at a defined synchronization boundary" semantics the
   brief (PHASE 7) requires, and it is already the production behaviour.
2. **No direct observation leakage exists by construction.** Each agent's 32-D observation is **strictly
   local**: its own cell block `[A,M,D,B,S,res]` + 4 von-Neumann neighbours + its own normalised position.
   No other-agent position, action, reward, or history is exposed. The only cross-agent channel is the
   shared substrate itself — plus **resource depletion**, which is a *visible environmental cue* the brief
   already asks us to control.
3. **Two of the four requested arms are not implemented**: Arm B (private substrates) and Arm D
   (sender-contribution removal). Both are *additive* and do not require touching substrate physics; they
   need a driver-level change, detailed below.
4. **CRITICAL PRIOR ART — a documented two-learned-agent null.** Phase 4 (`run_phase4_learned_stigmergy.py`)
   already trained **two independent learned PPO agents** on the *same* `FaithfulMARLEnv(n_agents=2)` with a
   shared substrate. Result: the **blind** `resource_only` agent **tied/beat** the sighted agents → *no
   learned stigmergy*. Phase 5 localized the blocker to **discoverability/utility**, not observation: the
   trace at a *mobile* agent's cell is `M ≈ 1e-5`, so a `β·M` incentive (~8e-4) is dwarfed by the
   opportunity cost of forgoing a harvest (~+10). **Any new multi-agent design that ignores this will
   reproduce the same null.**

---

## 1. Existing reusable components (verified by reading source)

| Component | File | Key symbols | Reuse for multi-agent |
|---|---|---|---|
| Faithful MARL env | `UTD_STAGE_C_CALIBRATION/scripts/faithful_marl_env.py` | `FaithfulMARLEnv`, `step()` (L89–165), `_obs_single()` (L181–191) | **Primary.** Already `n_agents=2`, shared grid, per-agent rewards, local obs |
| Java-faithful substrate | `UTD_STAGE_C_CALIBRATION/scripts/java_faithful_substrate.py` | `Grid`, `JParams` | zero-divergence port; called by env |
| Accelerated backend | `accelerated_backend/accelerated_substrate.py`, `stagec_backend.py` | `AccelGrid`, `F_ACT`, `F_MEM`, `activate`, `limit_threads` | **Frozen execution backend** (Gate-2 approved); `env.grid` is swapped to `AccelGrid` |
| Sham (spatial scramble) | `UTD_STAGE_C_CALIBRATION/scripts/stagec_env.py` | `ShamMARLEnv`, `field_maps()`, `sham_construction_report()` | Arm C control (observation-level joint permutation of A,M,D,B,S) |
| Arm obs modes | `stage2b_b_ppo.py` | `make_kind_env(arm,seed)` (L152–159) | A=`resource_only`, B=`full`, D=`m_ablation`, C=`ShamMARLEnv` |
| Snapshot / restore | `stage2b_b_ppo.py` | `build_snapshot()` (L162–176), `restore_episode()` (L179–189) | Paired, deterministic initial states |
| PPO (shared-policy friendly) | `MARL_LEARNING/ppo_architecture.py` | `PPODiscreteActor`, `PPOCritic`, `RollbackBuffer`, `PPOAgent` | One actor/critic; parameter-sharing controls both agents |
| Checkpoint / resume | `diagnostics/stage2b_d_ckpt.py` (+ `stage2b_d_gate2_runner.py`) | `latest_valid`, `restore_into`, `config_fingerprint` | episode-boundary atomic resume |
| Producer→receiver hand-off | `scripts/run_phase8_stage3_memory_role.py` | `run_producer()`, `run_receiver()` | scripted-sender + frozen-receiver pattern |
| M-ablation / sham probe env | `scripts/run_phase6_stageD_causal_utility.py` | `ProbeEnv` | counterfactual hooks (M zeroed, sham-M, resource/position matched) |
| W2 fertility coupling | `scripts/phase8_stage3_env.py` | `Stage3Env`, `g_saturating` | documented M→resource causal channel (+10.51 ablation gap) |
| Two-learned-agent driver | `scripts/run_phase4_learned_stigmergy.py` | `train()` (L59–87) | **closest prior implementation of the requested experiment** |

---

## 2. What the environment actually does (verified)

**Step semantics** — `faithful_marl_env.FaithfulMARLEnv.step(actions)` ([L89–165](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/UTD_STAGE_C_CALIBRATION/scripts/faithful_marl_env.py#L89-L165)):

1. **Simultaneous movement** resolved with collision → both stay put if they target the same cell (L92–106).
2. **Harvest** at each agent's cell: depletes `resource[y,x]`, and adds the impulse into a shared
   `ext[(x,y)]` accumulator (L108–118).
3. **One** `self.grid.integrate(...)` call integrates the shared substrate with the accumulated external
   input (L127–128). → deterministic, order-independent w.r.t. which agent acted.
4. Resource regen inhibited by `activation + fieldDepth` (L130–137).
5. Per-agent reward `r = survival + harvest + degradation + recovery`, recovery `= 0.3·M` iff
   `A<0.01 ∧ M>0.1` (L139–161). Non-invasive `last_records` side-channel tags each record with `agent`.

**Observation** — `_obs_single(i)` ([L181–191](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/UTD_STAGE_C_CALIBRATION/scripts/faithful_marl_env.py#L181-L191)):
own block + 4 neighbours + own position = 32-D. **No global state; no other-agent variables.**

**How Gate 2 used it** (`stage2b_d_gate2_common.py` `run_episode_g2`, L162–194): a loop where agent 0 is
**always** `REST` and only agent 1 is policy-controlled (`env_act = [B.REST, B.ACT_MAP[a5]]`). Discovery /
recovery are measured on agent 1 only. Snapshots are placed so agent 0 ("farmer") sits at the patch centre.

---

## 3. Missing multi-agent functionality (required changes)

### 3.1 Driver to control **both** agents — MISSING (small)
Gate 2 hard-codes `env_act = [REST, ACT_MAP[a5]]`. A two-agent driver must produce both actions. Two viable
forms: **(i) shared policy** (same actor/critic weights drive both agents — the standard, parameter-efficient
choice; already supported by `PPOAgent`), or **(ii) two policies** (each agent its own `PPOAgent`). Both
agents already receive 32-D obs and emit 5-action logits, so no interface change is needed.

### 3.2 Arm B — private substrates — MISSING (moderate, additive)
The env holds a **single** `self.grid`. Arm B requires **two independent substrate states**, each receiving
only its owner's impulse, each integrated once per step, and each read only by its owner. Implement as a
driver-level wrapper that owns two `AccelGrid` instances and calls `integrate` twice (once per agent's
`ext`). **Does not alter substrate physics**; it is two copies of the same frozen kernel.

### 3.3 Arm D — sender-contribution removal — MISSING (needs a design decision)
Because the substrate is **nonlinear and integrated jointly**, "Agent A's contribution" is not a separable
term in the stored fields. A faithful counterfactual requires either:
- **(D1) Shadow-substrate**: run a parallel substrate that receives *only the sender's* impulses, and present
  the receiver the difference `shared − shadow` (isolates the sender-attributable component); or
- **(D2) Replay/ablation**: replay the identical sender trajectory with the sender's impulses withheld, and
  compare receiver behaviour between the two realizations.

Both are physics-preserving (they reuse the frozen `integrate`). Per the brief (PHASE 3, Arm D), if a clean
attribution is impossible we must **report the limitation and propose the alternative** rather than fabricate
one. Recommendation: **D2 (replay)** as primary, **D1 (shadow)** if a per-cell residual is required — see
`MULTI_AGENT_DESIGN.md §4`.

### 3.4 Snapshot restore assumption
`restore_episode` assumes `pos[0] = FARMER` (centre) and `pos[1] = start`. A two-agent design must define both
agents' starts explicitly and keep them matched across arms.

---

## 4. Observation-leakage assessment (PHASE 5 controls)

| Vector | Status | Action |
|---|---|---|
| Other agent's **position** | Not exposed (obs is local) | None needed |
| Other agent's **actions / reward / policy state** | Not exposed | None needed |
| **Shared substrate fields** | Exposed locally (the *intended* channel) | This is the treatment |
| **Resource depletion** at sender's cell | **Visible** via neighbour `res_norm` | **Must control** (resource-matched arm, as in Phase 6/8) |
| **Collision** (both pause if same target) | Present | Document; a mild position coupling, not information |
| Global resource map | Not exposed | None needed |

Conclusion: the design is **sound** — the only *information-bearing* cross-agent channel is the substrate,
but **resource depletion is a confound** that must be neutralised (the brief explicitly requires it).

---

## 5. Risks to substrate fidelity

1. **No equation / coefficient / threading change is needed** for Arms A/C/D. Keep `activate("accelerated")`,
   `parallel=True`, `limit_threads(1)`, `torch.set_num_threads(1)` exactly as Gate 2.
2. **Arm B** = two frozen substrate instances; verify a 1-agent run stays **bit-identical** to the current
   single-agent (agent-1-only) trajectory before trusting the 2-agent numbers.
3. **Update ordering**: the existing accumulate-then-integrate is order-independent; any wrapper must preserve
   it (do not call `integrate` once per agent on the *same* grid).
4. **Snapshot hash** `5889ebc7e3ee20b5` and **config fingerprint** `937f907e…` must remain valid for the
   unchanged parts of the stack.
5. Any new driver must reproduce Gate-2 agent-1 trajectories under the same RNG bases if it claims to reuse
   the frozen harness.

---

## 6. Expected computational cost (for the ~1-hour target)

- Gate-2 measured ~14.5 s per 800-step episode (single policy-controlled agent, accelerated backend) →
  ~7–8 s per 500-step episode. Two agents roughly ~1.6–2× per step.
- **Budget envelope for one hour:** ~150–250 two-agent episodes with evaluation, depending on steps/episode
  and number of arms/seeds.
- **Recommendation:** reuse existing **trained** policy weights where the brief permits (`deterministic
  evaluation`), and run a short runtime pilot to fix episode counts rather than assume them (PHASE 6).
- Do **not** launch a large training campaign; if retraining is needed, pilot first and keep N small.

---

## 7. Feasibility verdict (Stage A gate)

| Question (PHASE 0) | Answer |
|---|---|
| Can the existing env accept two agents? | **Yes — already does** (`n_agents=2`) |
| Are substrate updates shared & synchronized? | **Yes** (single `integrate` boundary, order-independent) |
| Can actions/positions leak into the other's obs? | **No direct leak**; resource depletion is a controllable confound |
| Does PPO support the arrangement? | **Yes** — shared actor/critic drives both agents; no new arch needed |
| Can the Numba substrate be retained unchanged? | **Yes** — no physics change required for A/C/D; B is two instances |
| Can eval/checkpoint infra be reused? | **Yes** — `stage2b_d_ckpt` + Gate-2 runner patterns |
| Blocking design risk | **Discoverability/utility** of the trace (Phase-4/5 prior null) — must be addressed in design |

**Stage A conclusion:** the experiment is **implementable with modest driver-level additions** and **no
substrate modification**. The design must confront the Phase-4/5 negative head-on (see
`MULTI_AGENT_DESIGN.md`). Awaiting authorization before any Stage B implementation.
