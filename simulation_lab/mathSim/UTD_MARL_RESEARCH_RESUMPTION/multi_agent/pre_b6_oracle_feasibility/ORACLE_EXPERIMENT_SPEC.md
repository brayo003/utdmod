# ORACLE EXPERIMENT SPEC — Pre-B6 Oracle Feasibility Diagnostic

**Stage:** 1 (protocol registration). **Status:** REGISTERED (pre-execution; not to be changed
after inspecting confirmatory outcomes).
**Companion:** `ORACLE_EXPERIMENT_SPEC.json` (machine-readable, authoritative for the runner).
**Governing task:** "# UTD-MARL — Pre-B6 Oracle Feasibility Diagnostic" (§1–§11).
**Stage-0 basis:** `ORACLE_SOURCE_AUDIT.md/.json`.

---

## 1. Purpose & framing

A **feasibility test**, not a policy-learning experiment. It uses **scripted / privileged
oracle receivers** (no training, no reward change, no environment change) to establish whether the
existing UTD substrate contains **productively exploitable information** — i.e. whether a receiver
that reads the sender's M trace can obtain **more harvest (R2)** than a receiver using only ordinary
local resource information.

Three propositions, never conflated:

- **P1 — Information availability.** Does the sender create a persistent, spatially structured M
  signal available to the receiver?
- **P2 — Productive feasibility.** Can an M-informed receiver obtain more harvest than a
  local-resource-only receiver?
- **P3 — Information ceiling.** Can a receiver with privileged access to substrate **and** resource
  state obtain a productive advantage (≈ upper bound on exploitable opportunity)?

A positive P1 does **not** imply P2; P2 does **not** imply PPO can learn it; P3 does **not** imply
the real observation interface is sufficient.

**Reward-economics context (Stage 0).** The direct M-reward term is *closed* for mobile /
trace-following policies (gate `[A<0.01 ∧ M>0.1]`; mobile M≈1e-5). The only potentially
exploitable channel is **indirect**: the W2 succession-fertility coupling (M → resource capacity /
regeneration). The diagnostic must therefore test whether the *indirect* pathway is exploitable.
The reward and environment are **never modified**.

---

## 2. Environment, horizon, controls (all arms shared)

| control | value | source |
|---|---|---|
| environment | `b51_obs_adapter.make_b51_env(kind, seed, …)` (production equations) | reused, unmodified |
| substrate kind | `"A"` (shared, coupling real) unless noted | `ma_env.ARM_SPECS` |
| grid / agents / horizon | 32×32 / 2 / **800 steps** | `b51_common.GRID,N_AGENTS,STEPS` |
| `harvest_yield` | 0.1 | `stage2b_b_ppo.YIELD` |
| `impulse_magnitude` | 0.12 | `stage2b_b_ppo.IMPULSE` |
| `resource_regen_rate` | 0.02 | `stage2b_b_ppo.REGEN` |
| reward | production reward, unchanged | `faithful_marl_env.step` |
| W2 coupling | `{κ_cap:0.5, κ_regen:1.0, M_ref:0.05}` | `b51_common.W2` |
| initial condition | frozen snapshot `stage2b_b_ppo.build_snapshot()` | reused |
| sender config | `ma_sender.ScriptedSender(target)`; deposits impulse 0.12 | reused |
| target | fixed opportunity centre `(16,16)` (primary) | `b51_sender.CENTER` |
| receiver start | `(16,20)` | `b51_common.RECEIVER_START` |
| direction | sender = agent 0, receiver = agent 1 (no swap) | `ma_runner.assign_roles` |
| seeds | EVAL `{1100,…,1105}` (6 independent seeds) | `b51_common.EVAL_SEEDS` |
| episode restore | `ma_runner.restore_episode_two(env, snap, positions, seed, ep_key=0)` | reused |

**Forbidden (enforced as asserts):** increasing M, scaling M observations, changing recovery
thresholds, changing `reward_recovery`, adding `mem_incentive`, modifying β, altering diffusion /
coupling, changing harvest reward, any new reward shaping. The diagnostic **reads** the production
env and reward; it does not alter them.

---

## 3. Arms (scripted / privileged receivers)

Each arm is a deterministic **receiverside** controller producing one action/step from an
observation (or, for privileged arms, from the raw env state). The sender is always the production
`ScriptedSender`.

Registered receiver-side constants (single source of truth = `oracle_common.py`):
`RES_MIN = 0.1` (= production `harvest_yield`; a cell "sustains" a full-yield harvest iff its
resource ≥ 0.1), `FULL_INFO_GAMMA = 5.0`, `YIELD_CAP = 0.1` (= production `harvest_yield`).

### Arm A — Local-harvest baseline (no substrate info)
Reads **only** the resource channel of the observation (`res_indices` `5,11,17,23,29` = self,N,S,W,E;
A/M/D/B/S are ignored). Rule: if the **own** cell's `res_norm` ≥ `RES_MIN` (0.1) → **HARVEST**;
else **MOVE** to the adjacent cell with the greatest observed `res_norm` (tie → block order
self,N,S,W,E). Rationale: regeneration holds any occupied cell at/above the yield cap, so once the
agent reaches *any* cell with `res ≥ 0.1` a full-yield harvest is sustainable for the whole horizon;
the strongest purely local strategy is therefore to harvest in place. Refuses to read any substrate
field. This is the reference "ordinary local resource exploitation".

### Arm B — M-following oracle
Reads **only** the M channel of the observation (`M_indices` `1,7,13,19,25` = self,N,S,W,E; no
A/D/B/S). **Policy specified before execution** (max-M is *not* assumed optimal). Rule = **M-gradient
ascent with a commit latch**, and **no absolute M threshold**:
- If already committed → **HARVEST** (permanently).
- Else compute the adjacent/self block with the greatest observed M. If the **own** block is the
  maximum (no neighbour holds strictly greater M) → **commit**, **HARVEST** (local M maximum = the
  trace).
- Else **MOVE** one step toward that block (up-gradient). A committed move that fails to change the
  agent's cell (collision — e.g. the scripted sender occupies the M peak) also commits to HARVEST
  (best-effort arrival).
Rationale: stigmergy = ascend the trace gradient, then exploit where the trace is strongest. The
commit latch prevents the gradient-treadmill/oscillation artefact (a moving reward landscape would
otherwise keep re-triggering the "improve" rule and starve harvest). No absolute M threshold is
imposed, so the rule does **not** presuppose that the largest M value is the right target — it
ascends whatever spatial M structure is present and exploits its peak. (The earlier
`M_FOLLOW_THRESH` gate was removed after the Stage-2 dry run showed it camped the receiver
immediately at its start cell.)

### Arm C — Full-information oracle (privileged)
Reads the **raw** env state (privileged): the full A,M,D,B,S fields, the resource field, agent
position. It is a **plan-then-camp** planner: at `t=0` it selects the single grid cell maximising
the **sustainable-harvest score**, navigates there axis-first, and camps (harvests) for the rest of
the horizon.
- `score(cell) = min(resource[y,x], YIELD_CAP) + γ·regen_proxy(cell)`, with
  `regen_proxy = (1 + κ_regen·g(M)) / (1 + A + D)`, `g(M) = M/(M+M_ref)`, `γ` fixed = 5.0.
Rationale: the immediate-yield term is capped at the production harvest yield, so the score measures
a cell's *productive* value (can it sustain a full harvest, and how fast does it refill) rather than
its raw standing stock; the privileged upper bound exploits the **indirect** W2 channel (prefer
cells that are both resource-rich **and** fast-regenerating — high M, low A+D). Committing to one
target (rather than re-deciding every step) is what makes this a genuine *upper bound* on a slowly
drifting landscape. Documented accessible variables: A,M,D,B,S,resource per cell (any cell via the
grid) and the receiver position. Cannot change env/reward.

### Arm D — Resource-only oracle (privileged)
Same **plan-then-camp** planner as Arm C but **without substrate information**: at `t=0` it selects
the single grid cell with the greatest standing `resource[y,x]` (no regen term), navigates there and
camps. Isolates "resource-selection quality" from "substrate information" (Outcome-3 control).

### Arm E — No-sender controls
Repeat Arm B, Arm C (and Arm A as the shared baseline) under a **matched no-sender** condition:
`suppress_agents=(sender,)` so the sender's **complete** environmental footprint (impulse AND its
downstream resource effect) is removed. Per §1 determination #6 this is a **total-footprint**
control, *not* a pure-M ablation — it is labelled accordingly and never called "pure M ablation".

### Arm F — Substrate-information control (spatial scramble)
Arm B evaluated with a **spatially scrambled M observation** (`scramble_m_obs=True`, the registered
`B51DirectMEnv` observation-only permutation; multiset of M preserved, spatial structure
destroyed; **physical substrate unchanged**). Tests whether *spatial organisation* — not merely the
presence/quantity of M — matters. Verified to reuse the exact registered scramble semantics.

---

## 4. Endpoints

- **Primary (P2/P3):** `R2 = total harvest yield` = Σ over steps of the receiver's `harvest` reward
  component (`b51_eval._eval_rollout` definition; **recovery excluded**).
- **Secondary (recorded separately):** recovery reward, total reward, harvest fraction,
  # successful harvest actions, resource encounters, resource depletion, receiver movement,
  time spent following M, time spent harvesting, M at receiver location, M at neighbours,
  spatial M autocorrelation, A/D/B/S at relevant locations, sender-created vs natural substrate
  (via `sender_residual_m`), **recovery_eligible step count** (resolves Stage-0 blocker B2).

Total reward is **never** used as a substitute for productive harvest; a recovery bonus is **never**
interpreted as harvest acquisition.

---

## 5. Statistics

- **Experimental unit:** the matched **seed-level** comparison (not timesteps).
- Per comparison: paired per-seed ΔR2; all individual seed differences; mean & median paired
  differences; counts of positive/negative/zero; **exact paired sign-flip test** (enumerate all
  2^6 = 64 sign patterns, exact) — **one-sided upper tail** (H1: with > control), the registered
  `b51_stats.signflip_scalar_exact` convention shared with B5.1; exact p and denominator (64);
  **Holm correction** across the prespecified primary comparisons (m = 5). The exact **two-sided**
  value is also reported for transparency, but the registered primary p is the one-sided upper value.
- **Prespecified primary comparisons** (fixed, data-independent):
  1. M-following vs baseline (Arm B − Arm A)
  2. Full-information vs baseline (Arm C − Arm A)
  3. Resource-only vs baseline (Arm D − Arm A)
  4. M-following vs matched no-sender (Arm B − Arm B_nosender)
  5. Full-information vs matched no-sender (Arm C − Arm C_nosender)
- **Additional attribution tests** (not in the Holm family): Arm B − Arm B_scramble
  (spatial-M); Arm C − Arm C_nosender already in primary #5.
- The comparison family is **not** changed after inspecting results. With n = 6 the exact
  two-sided sign-flip floor is 2/64 = 0.03125; this limitation is reported, not worked around.

---

## 6. Interpretation framework (Outcomes 1–6) — see task §7

- **O1** M-following beats baseline **and** weakens under no-sender/scramble ⇒ supports productive
  exploitation of sender-created spatial M (feasibility for a scripted receiver, not coordination).
- **O2** M-following fails, full-information succeeds ⇒ opportunity may exist in the broader
  coupled substrate; investigate which variables; do **not** conclude M alone carries the signal.
- **O3** Resource-only succeeds, substrate oracles do not improve ⇒ resource-selection quality
  explains it; does **not** establish substrate-mediated transfer.
- **O4** Full-information succeeds but no-sender equivalent ⇒ advantage may not depend on
  sender-created information; investigate natural structure / initial conditions / resource dist.
- **O5** No oracle beats baseline ⇒ current environment provides **no demonstrated productive
  advantage** for substrate exploitation ⇒ strong reason to pause B6 (not a mathematical proof).
- **O6** Oracle advantage exists but learned receivers failed ⇒ policy-discovery / obs-to-action
  problem; B6 needs a specific learning+credit-assignment strategy justified by the oracle results.

---

## 7. Execution stages

- **Stage 2** — environment/reward/sender/substrate/resource **fidelity check** vs production over
  matched steps; assert harvest/recovery separation and arm intervention semantics; short dry run.
- **Stage 3** — execute arms A–F over the 6 registered seeds; persist **raw per-episode records**
  and **per-seed summaries** (atomic JSON).
- **Stage 4** — analysis → `ORACLE_RESULTS.json`, `ORACLE_DECISION.json`,
  `ORACLE_FEASIBILITY_REPORT.md`, `ORACLE_INTEGRITY_REPORT.json`; answer Q1–Q10; P1/P2/P3 verdicts;
  Outcome-1–6 classification.

## 8. Isolation & provenance

All new code/specs/outputs live in `multi_agent/pre_b6_oracle_feasibility/`. No production env
file, B5/B5.1 artifact, Stage 2b-D decision artifact, checkpoint, or registered spec is modified.
Production implementations are reused via imports (no equation duplication). Protected-source
SHA-256 hashes are recorded in `ORACLE_SOURCE_AUDIT.json` and re-checked in
`ORACLE_INTEGRITY_REPORT.json`.

## 9. Missing-dependency rule

If any required source, snapshot, or configuration is unavailable, **stop and report** the missing
dependency rather than substitute a proxy (§11).
