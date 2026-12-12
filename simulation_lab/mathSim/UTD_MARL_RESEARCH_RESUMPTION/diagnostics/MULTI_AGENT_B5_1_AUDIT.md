# B5.1 — Direct-M Information Channel and Receiver-Learning Correction
## Read-Only Audit Report (Stage I)

**Project:** UTD / SXC-IGC — UTD-MARL research resumption
**Governing preregistration:** `MULTI_AGENT_B5_PREREGISTRATION.md` (Rev 3.2, + PE-1)
**Companion documents:** `MULTI_AGENT_B5_1_EXPERIMENT_SPEC.md`, `MULTI_AGENT_B5_1_IMPLEMENTATION_REPORT.md`
**Package under audit:** `multi_agent/b5_1_direct_m/`
**Machine-readable evidence:** `b51_preflight.json`, `b51_fidelity.json`, `b51_positive_control.json`,
`b51_protected_manifest.json`
**Date (UTC):** 2026-12-12
**Status:** Audit complete — **all 12 reconstructed audit questions answered from repository evidence**.

> **Reconstruction note (binding).** The original B5.1 task prompt was **not retained** in the
> repository (`check.txt` holds the session transcript, not the prompt). The **12 audit questions
> below are reconstructed** from the documented audit scope that the transcript *does* preserve
> (check.txt ln 1040–1041): the read-only audit of
> *env/obs construction, sender impulse, coupling (M→resource), receiver train, runner, verify,
> scramble/controls, reward, checkpoints, campaign artifacts*, plus the three explicitly named
> findings — **M-observability, spatial geometry, and the G4/G5 denominator check**.
> Every answer is grounded in repository evidence (source + executed preflight/probe artifacts).
> **No requirement is invented**; where the implementation is a choice not dictated by the
> preserved scope, it is tagged `[IMPL]`. Questions are tagged `[RECON]` to mark them reconstructed.

---

## Audit method and evidence base

The audit is **read-only**. It was executed against the live repository with the frozen sources
unchanged (verified below). Evidence classes used, per the project evidence standard:

| Tag | Meaning used in this report |
|-----|-----------------------------|
| `LIVE OBSERVED` | Read directly from source or from a freshly executed preflight/probe this session |
| `TELEMETRY CORROBORATED` | Recorded in a JSON artifact produced by the frozen/previous stage |
| `UNIT TESTED` | Exercised by a `b51_preflight` PF section on synthetic or live vectors |
| `NOT VERIFIED` | Not exercised under Stage I (e.g. anything requiring receiver training) |

**Integrity gate (prerequisite for the audit):** `b51_preflight.json → PF1–PF3` confirm the 7 frozen
sources, the 12 Rev 3.2 receiver checkpoints, and the Gate-2 checkpoint all hash-match their
established records; `PF4` hashes the 7 protected B5 modules + 7 B5 artifacts; `all_pass=true`
(wall 40.43 s). No protected file was modified by Stage I.

---

## Q1 `[RECON]` — M-observability: does the receiver observation genuinely expose the substrate memory field M, and at exactly which indices? Is any new encoding introduced?

**What the implementation does.**
The B5.1 direct-M channel is **not a new encoding** — it is the existing memory channel inside the
32-D observation tensor produced by the frozen `ma_env.MATwoAgentEnv._block_on` /
`_obs_single`. `b51_obs_adapter` only *documents and selects* that channel.

**Relevant source files / functions.**
- [ma_env.py](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/multi_agent/ma_env.py#L75-L76) — `OBS_DIM = 6 + 6*4 + 2 = 32`, `N_ACTIONS = 6`.
- [ma_env.py](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/multi_agent/ma_env.py#L131-L142) — `_block_on` (per-block 6-vector; memory at `b[1]`), `_obs_single`.
- [b51_obs_adapter.py](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/multi_agent/b5_1_direct_m/b51_obs_adapter.py#L62-L81) — `obs_M_channel`, `obs_layout`; `M_OBS_INDICES=(1,7,13,19,25)`.
- [b51_common.py](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/multi_agent/b5_1_direct_m/b51_common.py#L60-L64) — `M_OBS_INDICES`, `POS_OBS_INDICES=(30,31)`.

**Observed evidence.**
- `b51_fidelity.json → F3`: mode `full` `M_channel_absmax = 3.5578e-3` (> 0); `resource_only` and
  `m_ablation` `M_channel_absmax = 0.0`. (`UNIT TESTED`, live rerun)
- `b51_fidelity.json → F4`: `obs_dim=32`, `M_global_indices=[1,7,13,19,25]`,
  `position_indices=[30,31]`, `sender_state_present=false`.
- `b51_preflight.json → PF5`: `obs_M_channel(arange(32)) == [1,7,13,19,25]`, `layout_ok=true`.

**Satisfied?** `VERIFIED`. M is present in the live tensor at the registered indices in `full`
mode, and no new observation encoding is introduced.

**Remaining limitations.** The channel is the *neighbourhood* M (self + 4 von-Neumann). A receiver
cannot perceive M beyond its own+adjacent footprint; this is an intrinsic property of the frozen
tensor, not a B5.1 choice.

---

## Q2 `[RECON]` — Spatial geometry: is the M field spatially autocorrelated, and does the Arm-C scramble destroy that spatial structure while preserving the value multiset?

**What the implementation does.**
Arm C applies a **fixed grid-wide permutation** to the M field *as reported in the observation only*
(`B51DirectMEnv._scrambled_M_field` → `_block_on`). The permutation index is drawn once from
`RandomState(scramble_seed)`. This reuses the *same construction* as the frozen W2
`coupling_input="shuffle"` (`phase8_stage3_env.Stage3Env.coupling_M_field`) but inserts it on the
**observation** pathway instead of the coupling pathway.

**Relevant source files / functions.**
- [b51_obs_adapter.py](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/multi_agent/b5_1_direct_m/b51_obs_adapter.py#L113-L130) — `_scrambled_M_field`, `_block_on`.
- [phase8_stage3_env.py](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/scripts/phase8_stage3_env.py#L97) — `coupling_M_field` (the frozen shuffle reference).
- [b51_probe.py](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/multi_agent/b5_1_direct_m/b51_probe.py#L136-L161) — check 5.

**Observed evidence.**
- `b51_positive_control.json → 5_scramble`: `multiset_preserved=true`,
  `morans_I_real = 0.69293`, `morans_I_scrambled = -0.00815`, `morans_I_null = -0.00098`,
  `structure_destroyed=true`, `substrate_untouched_by_scramble=true`. (`LIVE OBSERVED`)
- `b51_fidelity.json → F2`: scramble changes observations (`observations_differ=true`) while
  `substrate_initial_identical=substrate_final_identical=true`, `resource_hash_identical=true`,
  `state_hash_identical=true`. (`UNIT TESTED`)

**Satisfied?** `VERIFIED`. Real M is strongly autocorrelated (Moran's I ≈ 0.69); the scramble
collapses it to the spatial null (≈ −0.008 vs null −0.001) while preserving the multiset and leaving
the physics untouched.

**Remaining limitations.** The scramble is **M-only**. It says nothing about a joint A/M/D/B/S
permutation (a broader sham). B5's exact coupling-only shuffle is retained only as the **secondary**
`C_coupling_shuffle` condition and is never conflated with `C_scramble`.

---

## Q3 `[RECON]` — Sender impulse: how does the scripted sender deposit M, and is the deposit localised at the target?

**What the implementation does.**
The sender stays **scripted** (`ma_sender.ScriptedSender`): deterministic axis-first navigate-then-
HARVEST. HARVEST applies a fixed impulse (`impulse_magnitude=0.12`, extent increment 1.0) at the
current cell, building a localised M trace. B5.1 only *fixes and documents* this configuration
(`b51_sender`); it never touches the impulse equation.

**Relevant source files / functions.**
- [ma_sender.py](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/multi_agent/ma_sender.py#L67-L81) — `ScriptedSender`, `act`.
- [b51_sender.py](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/multi_agent/b5_1_direct_m/b51_sender.py#L54-L72) — `make_sender`, `training_target`, `eval_target`, `sender_config`.
- [b51_probe.py](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/multi_agent/b5_1_direct_m/b51_probe.py#L70-L98) — `_mfield_deposit_stats`, check 1.

**Observed evidence.**
- `b51_positive_control.json → 1_deposition`: `dM_target = 0.18823`,
  `M_control_cell_after = 1.598e-47`, `M_field_sum = 2.5164`, `localised_to_target=true`.
  So ΔM at the target exceeds the far control cell by ≫ 100×. (`LIVE OBSERVED`)

**Satisfied?** `VERIFIED`. The deposit is positive and localised to the target.

**Remaining limitations.** `A_without` removes the sender's **total** environmental footprint
(impulse *and* downstream resource consequences); it is not an M-only removal (§7 caveat). The
pure-M spatial contrast is `A_with` vs `C_scramble`.

---

## Q4 `[RECON]` — Coupling (M→resource): how does the W2 "successional fertility" coupling map M to resource, and is it bounded?

**What the implementation does.**
W2 is the frozen `memory_coupling="succession_fertility"` mode: capacity boosted by
`g(M)=M/(M+M_ref)` in `kappa_cap`, regen boosted in `kappa_regen`. It is **bounded** by construction.
B5.1 registers the frozen coefficients `{kappa_cap=0.5, kappa_regen=1.0, M_ref=0.05}` and never
edits the equations.

**Relevant source files / functions.**
- [phase8_stage3_env.py](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/scripts/phase8_stage3_env.py#L61) — `g_saturating`; `real_M_field`, `coupling_M_field`.
- [b51_common.py](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/multi_agent/b5_1_direct_m/b51_common.py#L54) — `W2`.
- [b51_obs_adapter.py](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/multi_agent/b5_1_direct_m/b51_obs_adapter.py#L159-L172) — `make_b51_env` passes the frozen W2 coefficients.

**Observed evidence.**
- `b51_fidelity.json → F1`: subclass vs base are bit-identical with the coupling ON
  (`final_state_hash="1cfbdf0997493759"`, identical resource hash). (`UNIT TESTED`)
- `b51_preflight.json → PF1`: `phase8_stage3_env.py` SHA-256 unchanged
  (`6bb4f5f1…dbaca7`). (`LIVE OBSERVED`)
- B5's own preflight (`TELEMETRY CORROBORATED`) measured the W2 resource lift
  `res_real − res_zero = +89.31` at the registered coefficients.

**Satisfied?** `VERIFIED`. W2 is applied unchanged and bounded (`g∈[0,1)`).

**Remaining limitations.** W2 is a **second-order** path (M affects where/how fast resource
returns). B5.1's scientific claim concerns the **direct** M observation, not the coupling; the
coupling is a shared, identical background across Arms A/B/C.

---

## Q5 `[RECON]` — Observation modes: what do `full` / `resource_only` / `m_ablation` do, and do they differ only in the M channel?

**What the implementation does.**
These are existing `ma_env` modes: `full` = all six per-block fields; `resource_only` zeroes the
substrate fields (A/M/D/B/S), leaving only `res_norm`; `m_ablation` zeroes only M. `b51_obs_adapter`
selects them, adding no new mode.

**Relevant source files / functions.**
- [ma_env.py](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/multi_agent/ma_env.py#L136-L140) — obs-mode switch inside `_block_on`.
- [b51_fidelity.py](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/multi_agent/b5_1_direct_m/b51_fidelity.py#L116-L138) — `verify_obs_modes`.

**Observed evidence.**
- `b51_fidelity.json → F3`: `full_exposes_M=true`, `resource_only_zeros_M=true`,
  `m_ablation_zeros_M=true`; all three keep `obs_len=32`. (`UNIT TESTED`)

**Satisfied?** `VERIFIED`. The arms differ in what the receiver observes, not in obs dimension or
physics (F1/F2 confirm identical dynamics).

**Remaining limitations.** `resource_only` is a **broad** zeroing (A/M/D/B/S), so an
Arm-A-vs-Arm-B difference is attributable to "direct-M present" *or* "other substrate fields
present". `m_ablation` (M-only zeroing) is the sharp M isolation and is used in the secondary
observability probe.

---

## Q6 `[RECON]` — Receiver architecture: which receiver heads/checkpoints exist (5-action frozen Gate-2 vs 6-action P-B), and which does B5.1 use?

**What the implementation does.**
Two receiver identities exist. The **frozen Gate-2 actor** is a 5-action head with
`ACT_MAP=[REST,N,S,E,W]` — HARVEST is **structurally unreachable**. The **P-B receiver**
(`make_pb_receiver`) is a six-action transfer-and-extend variant whose HARVEST row is independently
initialised; B5.1 trains/loads **the P-B six-action receiver** for both arms.

**Relevant source files / functions.**
- [ma_sender.py](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/multi_agent/ma_sender.py#L112-L200) — `load_frozen_receiver`, `make_six_action_receiver`,
  `make_pb_receiver`, `PB_INIT_BASE=400000`, `ACT_MAP`.
- [b51_train.py](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/multi_agent/b5_1_direct_m/b51_train.py#L110-L113) — `_build_receiver` → `make_pb_receiver(policy_seed=seed, init_seed=seed)`.
- [b51_eval.py](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/multi_agent/b5_1_direct_m/b51_eval.py#L81-L86) — `_load_policy`.

**Observed evidence.**
- `b51_preflight.json → PF2`: all 12 Rev 3.2 checkpoints (`pb_seed{500..505}.pt`,
  `ctr_seed{500..505}.pt`) hash-match. (`LIVE OBSERVED`)
- B5 preflight (`TELEMETRY CORROBORATED`): P-B receiver loads with `n_actions=6`,
  `action_map=None`, identity `ma_six_action_receiver_pb_v1`; HARVEST reachable (20/20 applied,
  `harvest_fraction=0.967`).

**Satisfied?** `VERIFIED`. The P-B six-action receiver is used; the 5-action Gate-2 head is treated
as a reference only (per the frozen B5 "Gate 2 structural blocker" finding).

**Remaining limitations.** The frozen Gate-2 5-action head cannot harvest, so it can never test
productive exploitation (R2); B5.1 correctly avoids it for the receiver. This inherits the B5
structural-blocker constraint rather than resolving it.

---

## Q7 `[RECON]` — Reward structure: how are harvest and recovery rewards defined, and are they kept separate in the endpoints?

**What the implementation does.**
Per-step records expose `harvest`, `recovery`, `total`, `yield`. R2 uses **productive-harvest
reward** (`r_harvest`) only; `r_recovery` is reported **separately** and never folded into R2.

**Relevant source files / functions.**
- [b51_train.py](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/multi_agent/b5_1_direct_m/b51_train.py#L168-L196) — `_rollout` reads `r["harvest"]`, `r["recovery"]`, separately.
- [b51_eval.py](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/multi_agent/b5_1_direct_m/b51_eval.py#L126-L131) — same separation in `_eval_rollout`.
- [b51_stats.py](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/multi_agent/b5_1_direct_m/b51_stats.py#L175-L190) — R2 on `h_*`; `recovery_*` reported separately.

**Observed evidence.** Source-level: R2 inputs are `r_harvest`; `recovery_with/control_mean` are
separate keys. (`LIVE OBSERVED`, code reading)

**Satisfied?** `VERIFIED` at the implementation level — the separation invariant holds in code.

**Remaining limitations.** `NOT VERIFIED` end-to-end under Stage I: no trained receiver exists, so
the numeric R2/R1 separation has not been exercised on real rollouts (PF6 exercises it on synthetic
vectors only).

---

## Q8 `[RECON]` — Runner / episode restore: how is a deterministic matched episode restored, and is paired-seed matching exact?

**What the implementation does.**
Every rollout restores the same frozen snapshot via `F.build_snapshot` then
`R.restore_episode_two(env, snap, positions, seed, ep_key)`, with roles assigned by
`R.assign_roles`. Arms share the snapshot, target, and seed mapping, so per-seed states are matched.

**Relevant source files / functions.**
- [ma_runner.py](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/multi_agent/ma_runner.py) — `configure_runtime`, `restore_episode_two`, `assign_roles`.
- [stage2b_b_ppo.py](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/diagnostics/stage2b_b_ppo.py) — `build_snapshot`, `_env_state_hash`, `_resource_hash`.
- [b51_fidelity.py](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/multi_agent/b5_1_direct_m/b51_fidelity.py#L58-L80) — F1 uses the same restore path.

**Observed evidence.**
- `b51_fidelity.json → F1`: two constructions restored from the same snapshot produce
  `init_obs_identical=true`, `first_mismatch_step=null` over 200 steps, identical final state and
  resource hashes. (`UNIT TESTED`)
- `b51_preflight.json → snapshot_hash = "5889ebc7e3ee20b5"` recorded for both the probe and
  fidelity sections (same snapshot). (`LIVE OBSERVED`)

**Satisfied?** `VERIFIED`. Restore is deterministic and matched; paired-seed states are exact.

**Remaining limitations.** The registered per-direction convention `0->1` is primary; `1->0` is a
descriptive replication. No per-direction state separation was needed because restore re-inits from
the same snapshot each episode.

---

## Q9 `[RECON]` — Scramble / controls: what controls exist (A/B/C/D2/D1) and how are they constructed?

**What the implementation does.**
- **A** shared real coupling (`substrate_mode="shared"`, `coupling_input="real"`).
- **B** private substrates (`substrate_mode="private"`).
- **C** shared + M scramble — B5.1 primary is the **observation** scramble (`C_scramble`);
  B5's exact **coupling-only** shuffle is kept as the secondary `C_coupling_shuffle`.
- **D2** sender impulse withheld (`suppress_agents=(sender,)`, "withheld" sender mode).
- **D1** sender-only shadow (diagnostic) — retained in B5 as a cross-check, not used in B5.1's
  registered family.

**Relevant source files / functions.**
- [ma_env.py](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/multi_agent/ma_env.py#L83-L87) — `ARM_SPECS`.
- [b51_eval.py](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/multi_agent/b5_1_direct_m/b51_eval.py#L68-L77) — `EVAL_RUNS` (8 conditions).
- [b51_eval.py](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/multi_agent/b5_1_direct_m/b51_eval.py#L150-L155) — `_condition_env` (withheld → `suppress_agents=(sender,)`).

**Observed evidence.**
- `b51_preflight.json → PF7`: `eval_conditions` = the 8 registered conditions; `conditions_ok=true`.
  (`UNIT TESTED`)
- B5 preflight arm-validation table (`TELEMETRY CORROBORATED`): Arm B private → peer grid unchanged,
  owner written; Arm D2 suppressed M-hash == no-deposit control hash; Arm C multiset preserved.

**Satisfied?** `VERIFIED`. The controls are constructed by wiring the frozen `ARM_SPECS`/suppression
mechanisms, not by new logic.

**Remaining limitations.** D1 is diagnostic only and *not* an exact nonlinear decomposition; D2
removes the sender's full footprint, not the substrate channel alone. Both are reported explicitly,
not as pure substrate-only effects.

---

## Q10 `[RECON]` — G4/G5 denominator check: how is the sign-flip p-value computed (exact k/B vs plus-one), and what is the smallest attainable corrected p over the family?

**What the implementation does.**
The analysis enumerates **all `2^N`** sign assignments (`_sign_matrix`), computes the observed
statistic, counts the upper-tail `k`, and reports the **exact** `p_exact = k/B` as the registered
p-value. The plus-one `(k+1)/(B+1)` value is emitted **for transparency only** and is explicitly
labelled non-registered. Holm–Bonferroni is applied over `{R1_behaviour, R2_productive}` (m = 2).

**Relevant source files / functions.**
- [b51_stats.py](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/multi_agent/b5_1_direct_m/b51_stats.py#L73-L140) — `_sign_matrix`, `signflip_scalar_exact`, `signflip_tshift_exact`.
- [b51_stats.py](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/multi_agent/b5_1_direct_m/b51_stats.py#L192-L217) — Holm family `{R1,R2}`.
- [b51_preflight.py](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/multi_agent/b5_1_direct_m/b51_preflight.py#L158-L194) — PF6.

**Observed evidence.**
- `b51_preflight.json → PF6`: `sign_matrix(3).shape == (8,3)`, values ±1; all-positive
  `d=[0.4,0.3,0.5]` → `p_exact = 0.125 = 1/2^3` (min attainable) with `k=1`;
  `p_plus_one = 0.2222` reported separately; symmetric `d` (mean≈0) → `p_exact = 0.5625 > 0.5`;
  `T_shift` exact tail `B=16`. (`UNIT TESTED`)

**Satisfied?** `VERIFIED`. The exact `k/B` discipline the B5 G4/G5 audit finding demanded is
implemented and unit-tested; the plus-one value is present but labelled transparency-only.

**Remaining limitations.** For `N=6`, min attainable `p = 1/64 = 0.015625`; Holm over m = 2 gives a
smallest attainable corrected p of `2·2⁻⁶ = 0.03125`. This is a genuine granularity floor of a
6-seed design and must be disclosed in any future confirmatory report (it is a design property, not
a bug).

---

## Q11 `[RECON]` — Checkpoints / frozen integrity: which sources and checkpoints are frozen, and how is their integrity verified?

**What the implementation does.**
`protected_hash_manifest()` hashes three groups — 7 frozen sources, 7 protected B5 modules, 7 B5
artifacts — and the Gate-2 checkpoint is pinned to a constant. The preflight re-verifies every hash
against the established B5 records on each run and writes the manifest as a before/after anchor.

**Relevant source files / functions.**
- [b51_common.py](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/multi_agent/b5_1_direct_m/b51_common.py#L160-L208) — `PROTECTED_SOURCES`, `PROTECTED_B5_MODULES`, `PROTECTED_B5_ARTIFACTS`, `protected_hash_manifest`.
- [b51_preflight.py](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/multi_agent/b5_1_direct_m/b51_preflight.py#L83-L138) — PF1–PF4.
- [b51_protected_manifest.json](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/multi_agent/b5_1_direct_m/b51_protected_manifest.json) — the written anchor.

**Observed evidence.**
- `b51_preflight.json → PF1`: 7/7 frozen sources match (`changed={}`).
- `PF2`: 12/12 receiver checkpoints match.
- `PF3`: Gate-2 checkpoint = `8760b4ff…63261be` (match).
- `PF4`: 7/7 modules + 7/7 artifacts present and hashed.
  (all `LIVE OBSERVED`)

**Satisfied?** `VERIFIED`. Integrity discipline is complete and re-runnable.

**Remaining limitations.** Integrity is a **point-in-time** check; it does not prevent a future
Stage II run from writing new (but non-protected) artifacts. `b51_train_runs/` is intentionally
outside the protected set.

---

## Q12 `[RECON]` — Campaign artifacts / verify: what did B5 record, and how does B5.1 avoid touching it?

**What the implementation does.**
B5's records (`stage_b5_campaign.json`, `multi_agent_decision.json`, `stage_b5_thresholds.json`,
`stage_b5_greedy_companion.json`, `stage_b5_receiver_learning.json`, and the receiver checkpoints)
are frozen. B5.1 writes exclusively under `multi_agent/b5_1_direct_m/` and imports B5 modules
read-only — no shared output path, no overwrite.

**Relevant source files / functions.**
- [b51_common.py](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/multi_agent/b5_1_direct_m/b51_common.py#L184-L192) — `PROTECTED_B5_ARTIFACTS`.
- [b51_common.py](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/multi_agent/b5_1_direct_m/b51_common.py#L212-L215) — `out_dir` (all outputs under the package).
- [b51_preflight.py](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/multi_agent/b5_1_direct_m/b51_preflight.py#L131-L138) — PF4 presence + hash.

**Observed evidence.**
- `b51_preflight.json → PF4`: all 7 B5 artifacts + 7 modules present with recorded SHA-256;
  `all_present=true`. (`LIVE OBSERVED`)
- `b51_protected_manifest.json`: the manifest stores each artifact's hash (e.g.
  `stage_b5_campaign.json = 5591c1a2…`).

**Satisfied?** `VERIFIED`. B5 records are frozen, hashed, and untouched; all B5.1 output paths are
package-local.

**Remaining limitations.** B5.1 inherits B5's *negative* result as background: the B5 receiver was
resource-only and M-blind, which is exactly the confound B5.1 addresses. B5.1 does **not** re-derive
or revise B5's statistics; the historical B5 numbers are left as-is.

---

## Cross-question synthesis

| Question | Topic | Verdict |
|---|---|---|
| Q1 | M-observability | `VERIFIED` |
| Q2 | Spatial geometry / scramble | `VERIFIED` |
| Q3 | Sender impulse / deposition | `VERIFIED` |
| Q4 | Coupling M→resource (W2) | `VERIFIED` |
| Q5 | Observation modes | `VERIFIED` |
| Q6 | Receiver architecture / heads | `VERIFIED` |
| Q7 | Reward separation | `VERIFIED` (code) / `NOT VERIFIED` (real rollouts, Stage II) |
| Q8 | Runner / paired-seed restore | `VERIFIED` |
| Q9 | Scramble / controls | `VERIFIED` |
| Q10 | G4/G5 denominator check | `VERIFIED` |
| Q11 | Checkpoint / frozen integrity | `VERIFIED` |
| Q12 | Campaign artifacts / verify | `VERIFIED` |

**Aggregate:** all twelve reconstructed audit questions are satisfied on repository evidence, with
the explicitly-scoped limitations above (Q6 inherits the Gate-2 structural blocker; Q7's numeric
separation awaits Stage II; Q10's corrected-p floor is a disclosed design property).

**Boundary statement.** This audit establishes that the *implementation is correct and well-wired*;
it does **not** establish any scientific claim (no receiver was trained). Any scientific verdict is
a Stage II deliverable and is **not authorized**.
