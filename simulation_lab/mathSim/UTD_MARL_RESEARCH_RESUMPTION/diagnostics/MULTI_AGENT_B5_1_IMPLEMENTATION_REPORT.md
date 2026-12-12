# B5.1 — Direct-M Information Channel and Receiver-Learning Correction
## Implementation Report (Stage I)

**Project:** UTD / SXC-IGC — UTD-MARL research resumption
**Governing preregistration:** `MULTI_AGENT_B5_PREREGISTRATION.md` (Rev 3.2, + PE-1)
**Companion documents:** `MULTI_AGENT_B5_1_EXPERIMENT_SPEC.md`, `MULTI_AGENT_B5_1_AUDIT.md`
**Package:** `multi_agent/b5_1_direct_m/`
**Machine-readable result:** `b51_preflight.json` (11/11 pass, wall 46.84 s),
`b51_fidelity.json` (all_pass), `b51_positive_control.json` (POSITIVE CONTROL PASS),
`b51_protected_manifest.json`
**Date (UTC):** 2026-12-12
**Status:** Stage I implementation **complete & verified**; Rev 2 deltas D1–D4 **implemented**.
Stage II **NOT authorized**.

> **Reconstruction note.** The original B5.1 task prompt was **not retained** (`check.txt` holds the
> transcript). The **11 implementation-report questions below are reconstructed** from the preserved
> task scope (check.txt ln 1195, 1198: *"Additive implementation under `multi_agent/b5_1_direct_m/`
> … Unit tests, fidelity tests, positive-control probe, and preflight runner (Stage I, no training
> campaign)"*, and the explicit report requirement to *"report F1–F4 fidelity results [and]
> positive-control results"*). Every answer uses the **actual implementation** and **preflight
> outputs**. Questions are tagged `[RECON]`.

---

## Executive summary

B5.1 is delivered as **9 additive modules** under `multi_agent/b5_1_direct_m/`. Nothing in the
frozen harness, the accelerated substrate, the numerics, the reverence checkpoints, or the B5
campaign records was modified — verified by SHA-256 (`PF1`–`PF4`). The Stage-I preflight runs 11
bounded checks and returns **`all_pass = true`**; the Gate-0 fidelity suite returns **`all_pass`**;
the §5 positive-control probe returns **`POSITIVE CONTROL PASS`** (6/6 checks). **No training and
no confirmatory evaluation were performed** (`PF11`).

The implementation makes one architectural decision that should be read explicitly:
**Arm C's spatial control is applied to the M *observation* channel** (the direct channel B5.1
tests), while B5's exact **coupling-only** shuffle is retained as a **secondary** condition — so the
two are always reported side by side and never conflated.

---

## Q1 `[RECON]` — What was implemented? Give the module inventory and each module's purpose.

**Answer.** A purely additive, read-only-importing package of 9 modules:

| Module | Responsibility |
|---|---|
| [b51_common.py](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/multi_agent/b5_1_direct_m/b51_common.py) | Paths; registered constants; seeds/RNG bases; atomic JSON I/O; hashing; protected manifest; `out_dir` |
| [b51_obs_adapter.py](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/multi_agent/b5_1_direct_m/b51_obs_adapter.py) | Direct-M channel helpers; `B51DirectMEnv` additive subclass (obs-only M scramble); `make_b51_env` factory; `arm_spec` |
| [b51_sender.py](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/multi_agent/b5_1_direct_m/b51_sender.py) | Frozen scripted-sender configuration; role constants; `sender_config()` |
| [b51_stats.py](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/multi_agent/b5_1_direct_m/b51_stats.py) | `T_shift`/`tv`; exact paired sign-flip enumeration; Holm over `{R1,R2}`; `analyze_endpoints`; `tiered_verdict` |
| [b51_train.py](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/multi_agent/b5_1_direct_m/b51_train.py) | **Stage II** receiver training driver (Arms A/B matched); saturation guard; atomic persistence |
| [b51_eval.py](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/multi_agent/b5_1_direct_m/b51_eval.py) | **Stage II** evaluation driver (**9** conditions incl. `A_m_ablation`, Rev 2) + `analyze` (Gates 4–6; Gate 6 = the four-condition rule §7.1); emits the registered per-contrast multiplicity block |
| [b51_probe.py](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/multi_agent/b5_1_direct_m/b51_probe.py) | §5 positive-control probe (6 checks) |
| [b51_fidelity.py](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/multi_agent/b5_1_direct_m/b51_fidelity.py) | Gate-0 fidelity suite (F1–F4) |
| [b51_preflight.py](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/multi_agent/b5_1_direct_m/b51_preflight.py) | Stage-I preflight runner (PF1–PF11); writes readiness + manifest artifacts |

`[IMPL]` `b51_common` also exposes `train_seed_for(eval_seed)` fixing the receiver↔eval-seed pairing
`1100+i ↔ 700+i` (the analogue of B5's A1 ambiguity), asserted by `PF7`.

**Satisfied?** `VERIFIED`. Inventory matches `__init__.py.__all__`.

**Limitations.** `b51_train`/`b51_eval` are **Stage-II-only**; under Stage I they are wired and
unit-checked (`PF7`) but not executed.

---

## Q2 `[RECON]` — Which files were added, and was any protected file modified?

**Answer.**
- **Added (9 modules + 4 JSON artifacts):** the package above, plus
  `b51_fidelity.json`, `b51_positive_control.json`, `b51_preflight.json`,
  `b51_protected_manifest.json`.
- **Protected-file confirmation:** `PF1`–`PF4` show **no protected file changed** (`changed={}` for
  sources; all 12 receiver checkpoints match; Gate-2 pinned; all 7 B5 modules + 7 artifacts
  unchanged). The only pre-existing tracked edit in the tree is the prior-session ledger update,
  which is outside this task.

**Satisfied?** `VERIFIED`. Purely additive; zero protected-file modification.

**Limitations.** Integrity is verified per-run; it is not a filesystem lock.

---

## Q3 `[RECON]` — Frozen-source integrity results?

**Answer.** `PF1_frozen_source_integrity` = **7/7 match**, `pass=true`:

| File | SHA-256 | Match |
|---|---|---|
| `faithful_marl_env.py` | `e06d3878…77377` | ✅ |
| `java_faithful_substrate.py` | `52bacdac…3a9a5` | ✅ |
| `phase8_stage3_env.py` | `6bb4f5f1…dbaca7` | ✅ |
| `accelerated_substrate.py` | `3a6033ec…aad13` | ✅ |
| `stagec_backend.py` | `39b1481d…cbe5e` | ✅ |
| `ppo_architecture.py` | `24b6b1c2…9a4b9` | ✅ |
| `stage2b_b_ppo.py` | `50e3cb73…dd0da` | ✅ |

**Satisfied?** `VERIFIED` (`LIVE OBSERVED`).

**Limitations.** None material; hashes are compared against the established
`stage_b5_campaign_preflight.json` records.

---

## Q4 `[RECON]` — Receiver-checkpoint and Gate-2 integrity results?

**Answer.**
- `PF2_receiver_checkpoint_integrity` = **12/12 match** (`pb_seed{500..505}.pt`,
  `ctr_seed{500..505}.pt`), `pass=true`.
- `PF3_gate2_checkpoint_integrity` = match:
  `diagnostics/stage2b_d_gate2_runs/armA_seed0/latest.ckpt.pt`
  = `8760b4ff041ea0da0a5c80375575ad2a2f209723a9c92e30be7a7c75663261be`, `pass=true`.
- `PF4` = all 7 protected B5 modules + 7 B5 artifacts present and hashed, `pass=true`.

**Satisfied?** `VERIFIED` (`LIVE OBSERVED`).

**Limitations.** These are the **frozen B5 / Rev 3.2** checkpoints. B5.1's own trained receiver
checkpoints do not yet exist (Stage II).

---

## Q5 `[RECON]` — F1 fidelity result (subclass vs base bit-identity)?

**Answer.** `F1_subclass_identity` = **pass**:
`init_obs_identical=true`, `steps=200`, `first_mismatch_step=null`,
`final_state_hash_identical=true`, `final_resource_hash_identical=true`,
`final_state_hash="1cfbdf0997493759"`.

`B51DirectMEnv(scramble_m_obs=False)` and `ma_env.MATwoAgentEnv`, restored from the same snapshot with
the same positions and driven by an identical random action sequence, produce **identical per-step
observations, rewards, dones, env-state hashes, and final resource hash** over 200 steps. Scramble
OFF is a strict no-op.

**Satisfied?** `VERIFIED` (`UNIT TESTED`).

**Limitations.** 200 steps (bounded). The identity is structural — scramble OFF defers `_block_on`
to the base — so the horizon is representative, not exhaustive.

---

## Q6 `[RECON]` — F2 fidelity result (scramble is observation-only)?

**Answer.** `F2_scramble_observation_only` = **pass**:
`substrate_initial_identical=true`, `substrate_final_identical=true`,
`resource_hash_identical=true`, `state_hash_identical=true`, `observations_differ=true`, `steps=120`.

With `scramble_m_obs=True`, the receiver's observations change, but the **real** substrate
(`real_M_field`) and the env/resource hashes are identical to the non-scrambled run — the scramble
is pure observation post-processing and cannot alter the physics.

**Satisfied?** `VERIFIED` (`UNIT TESTED`).

**Limitations.** The scramble's scientific validity as a *sham* is separately established by the
§5 probe check 5 (multiset preserved, Moran's I destroyed) — see Q9.

---

## Q7 `[RECON]` — F3 fidelity result (observation modes)?

**Answer.** `F3_observation_modes` = **pass**:

| Mode | obs_len | M_channel_absmax |
|---|---|---|
| `full` | 32 | **3.5578e-3** |
| `resource_only` | 32 | 0.0 |
| `m_ablation` | 32 | 0.0 |

`full_exposes_M=true`, `resource_only_zeros_M=true`, `m_ablation_zeros_M=true`.

**Satisfied?** `VERIFIED` (`UNIT TESTED`).

**Limitations.** `resource_only` zeroes all substrate fields (A/M/D/B/S), not M alone; the M-only
isolation is `m_ablation`. Both are used according to role (Arm B uses `resource_only`; the
secondary observability probe uses `m_ablation`).

---

## Q8 `[RECON]` — F4 fidelity result (observation layout)?

**Answer.** `F4_layout` = **pass**:
`obs_dim=32`, `blocks=[self, neighbour_N, neighbour_S, neighbour_W, neighbour_E]`,
`block_width=6`, `per_block_fields=[activation, memory(M), fieldDepth, baseline,
structuralResistance, resource_normalised]`, `M_indices_per_block=1`,
`M_global_indices=[1,7,13,19,25]`, `position_indices=[30,31]`, `sender_state_present=false`.

**Satisfied?** `VERIFIED` (`UNIT TESTED`). The documented channel/pos indices match the live tensor,
and **no sender state** is ever encoded.

**Limitations.** None material.

---

## Q9 `[RECON]` — §5 positive-control results?

**Answer.** `b51_positive_control.json` → `all_pass=true`, `verdict="POSITIVE CONTROL PASS"`,
`snapshot_hash="5889ebc7e3ee20b5"`, `steps=120`. All **6/6** checks pass:

| # | Check | Key evidence | Pass |
|---|---|---|---|
| 1 | Deposition | `dM_target=0.18823`; control cell `1.60e-47`; `localised_to_target=true` | ✅ |
| 2 | M obs tensor changes | `intersecting_M_diff=0.20088` | ✅ |
| 3 | Distinguish deposit vs no-deposit | `intersecting_obs_max_abs_diff=0.32387` | ✅ |
| 4 | Local obs changes when footprint intersects | intersecting `0.32387` ≥ neighbouring `0.08015` ≥ outside `0.00482` | ✅ |
| 5 | Scramble validity | multiset preserved; Moran's I `0.69293 → −0.00815` (null `−0.00098`); `substrate_untouched=true` | ✅ |
| 6 | No coordinate leak | `receiver_obs_invariant_to_sender_position=true`; `sender_state_present=false` | ✅ |

**Interpretation.** The channel is *present and usable*: the sender builds a localised M trace, the
receiver's observation changes when its footprint intersects the trace and returns to baseline when
it does not, the spatial scramble destroys the real spatial structure while preserving the M
multiset and the substrate, and the receiver cannot infer the sender's position.

**Satisfied?** `VERIFIED` (`LIVE OBSERVED`). Per §5, training is permitted to proceed **only** on
this PASS; it is a *measurement/reachability* control, **not** proof of learning.

**Limitations.** The probe uses a bounded horizon (120 steps) and a single seed (0); it establishes
channel presence, not any learning outcome.

---

## Q10 `[RECON]` — Unit-test results for the observation adapter and the statistics layer?

**Answer.**
- `PF5_obs_adapter_unit` = **pass**: `obs_M_channel(arange(32)) == [1,7,13,19,25]`,
  `layout_ok=true`, `sender_state_present=false`.
- `PF6_stats_unit` = **pass**: `sign_matrix(3).shape==(8,3)` & ±1;
  all-positive `d=[0.4,0.3,0.5]` → `p_exact=0.125=1/2^3` (`k=1`), plus-one `0.2222` reported
  transparency-only; symmetric `d` (mean≈0) → `p_exact=0.5625`; `T_shift` exact tail `B=16`;
  `analyze_endpoints` returns `status=ANALYZED` with the registered family `[R1_behaviour,
  R2_productive]`.
- `PF7_train_eval_wiring` = **pass**: `ARMS=={"A":"full","B":"resource_only"}`; the **9**
  `eval_conditions` of the complete Rev 2 set are present (`A_with`, `A_without`, `A_no_sender`,
  `A_m_ablation`, `C_scramble`, `C_coupling_shuffle`, `B_private`, `B_with`, `B_without`);
  `contrast_roster_ok=true` (every registered contrast condition is a real eval condition; the
  M-specific `R_Awith_vs_mablation` and spatial-M `R_Awith_vs_Cscramble` are registered);
  `holm_scope="per_contrast"`; train/eval seeds disjoint from B5 `{500..505}`/`{1000..1005}`;
  `n_train_checkpoints_found=0`.

**Satisfied?** `VERIFIED` (`UNIT TESTED`).

**Limitations.** Statistical checks use synthetic vectors (no real R2/R1 data yet). Smallest
attainable corrected p over `m=2` at `N=6` is `0.03125` — a disclosed design floor.

---

## Q11 `[RECON]` — Preflight aggregate result, and the Stage-I / Stage-II boundary status?

**Answer.**

| Section | Pass |
|---|---|
| PF1 frozen-source integrity | ✅ |
| PF2 receiver-checkpoint integrity | ✅ |
| PF3 Gate-2 checkpoint integrity | ✅ |
| PF4 protected B5 modules/artifacts | ✅ |
| PF5 observation-adapter unit | ✅ |
| PF6 statistics unit | ✅ |
| PF7 train/eval wiring | ✅ |
| PF8 §5 positive control | ✅ |
| PF9 Gate-0 fidelity | ✅ |
| PF10 manifest written | ✅ |
| PF11 stage boundary | ✅ |

**`all_pass = true`**, `wall_seconds = 46.84`, `errors = {}`, `snapshot_hash="5889ebc7e3ee20b5"`
(re-run after the Rev 2 implementation pass; see the dedicated section below).

**Stage boundary.** `PF11_stage_boundary`: `train_checkpoints_before=0`,
`train_checkpoints_after=0`, `no_training_performed=true`. No receiver was trained, no confirmatory
evaluation was run, no threshold was changed, and the registered budget was not consumed. **Stage II
(full training + confirmatory campaign + B6) remains NOT authorized.**

**Satisfied?** `VERIFIED` (`LIVE OBSERVED`).

**Limitations.** The preflight is **bounded** and must not become an unregistered campaign; its
outcomes may not alter scientific thresholds.

---

## Rev 2 implementation pass — deltas D1–D4 (implemented at Stage I)

Per the Rev 2 corrections (`MULTI_AGENT_B5_1_EXPERIMENT_SPEC.md` §2.1, §6, §7.1, §12) the registered
deltas D1–D4 were **implemented at Stage I**, so the executable package now conforms to the design
before any confirmatory work. All edits are confined to `multi_agent/b5_1_direct_m/`; **no** frozen
source, B5 module, B5 artifact, or Gate‑2/Rev 3.2 checkpoint was touched (`PF1`–`PF4` unchanged).

| # | Delta | What changed | Where |
|---|-------|--------------|-------|
| D1 | M‑specific condition + contrast | Added `A_m_ablation` (Arm‑A policy, `obs_mode="m_ablation"`, sender depositing) to `EVAL_RUNS`, and the registered `A_with` vs `A_m_ablation` R1/R2 contrast | `b51_eval.EVAL_RUNS`, `b51_common.CONFIRMATORY_CONTRASTS` |
| D2 | Complete Rev 2 condition set | PF7 now asserts the **9**‑condition registered set **and** the contrast roster / per‑contrast scope | `b51_preflight.pf7_train_eval_wiring` |
| D3 | Completed Gate 6 | `analyze` now evaluates the **four‑condition** §7.1 rule (not the ratio alone) and reports each condition individually | `b51_eval.analyze` |
| D4 | Per‑seed persistence | R1 now stores per‑seed action distributions (with/control), per‑seed delta, and per‑seed TV alongside the aggregate `T_shift` | `b51_stats.analyze_endpoints` |

### Multiplicity family (explicit — no ambiguous scope)

The registered endpoint family is `HOLM_FAMILY = (R1_behaviour, R2_productive)` (m = 2, α = 0.05),
applied **per contrast** (`HOLM_SCOPE = "per_contrast"`) — it is **not** pooled across contrasts, so
adding a contrast never silently widens a shared family. The new `A_with` vs `A_m_ablation`
(M‑specific) and `A_with` vs `C_scramble` (spatial‑M) contrasts are registered members of
`CONFIRMATORY_CONTRASTS`; each passes the family **explicitly**
(`analyze_endpoints(..., family=HOLM_FAMILY)`, which validates it is exactly the two registered
endpoints) rather than inheriting an implicit default. `analyze` emits a `multiplicity` block
recording the scope, the family, and the confirmatory/secondary roster; every contrast result records
its own `family` and `family_scope`.

### Gate 6 — four conditions, reported individually (§7.1)

1. **Productive advantage *without* scramble** — Gate 5 on `A_with` vs `A_without` **or** on
   `A_with` vs `A_m_ablation` (`cond1`).
2. **Registered `A_with` vs `C_scramble` comparison** computed on the same exact sign‑flip + Holm
   machinery (`cond2`).
3. **Meaningful reduction**: `adv_scr ≤ 0.5·adv_with` (`cond3`).
4. **Defined uncertainty treatment**: the scrambled condition does **not** show a significant
   positive advantage — the `C_scramble` vs `A_without` R2 contrast does not reject the null
   (`cond4`).

If condition 1 fails, Gate 6 is reported `NOT_ASSESSED` (no advantage to attribute); otherwise it is
`PASS`/`FAIL`. The four conditions and `adv_with`/`adv_scr` are always emitted in `Gate6_detail`.

### Re‑run preflight result (bounded; no campaign)

`b51_preflight.json` re‑run after the Rev 2 implementation pass:

| Section | Pass |
|---|---|
| PF1 frozen-source integrity | ✅ (`changed={}` — all 7 sources match the established records) |
| PF2 receiver-checkpoint integrity | ✅ (12/12) |
| PF3 Gate-2 checkpoint integrity | ✅ |
| PF4 protected B5 modules/artifacts | ✅ |
| PF5 observation-adapter unit | ✅ |
| PF6 statistics unit | ✅ |
| PF7 train/eval wiring | ✅ (`conditions_ok=true`, `contrast_roster_ok=true`, `holm_scope="per_contrast"`) |
| PF8 §5 positive control | ✅ |
| PF9 Gate-0 fidelity | ✅ |
| PF10 manifest written | ✅ |
| PF11 stage boundary | ✅ (`no_training_performed=true`) |

**`all_pass = true`**, `errors = {}`. **All protected hashes unchanged** (`PF1.changed = {}`;
`PF2.all_match = true`; `PF3.match = true`; `PF4.all_present = true`). A bounded synthetic smoke test
of `analyze` (no training) confirmed the six registered contrasts, the per‑contrast multiplicity
block, the four‑condition `Gate6_detail`, and the per‑seed R1 fields
(`per_seed_action_distribution_with/_control`, `per_seed_delta`, `per_seed_TV`). No receiver was
trained, no confirmatory evaluation was run, no threshold was changed. **Stage II remains NOT
authorized.**

---

## Deliverable checklist

| Item | Status |
|---|---|
| Additive implementation `multi_agent/b5_1_direct_m/` (obs adapter, env wrapper, sender config, train/eval drivers, stats, probe, fidelity, preflight) | ✅ complete |
| Protected-source + frozen-checkpoint SHA-256 manifest written to disk | ✅ (`b51_protected_manifest.json`) |
| Unit tests (obs adapter, statistics, wiring) | ✅ (`PF5`–`PF7`) |
| Gate-0 fidelity tests F1–F4 | ✅ `all_pass` |
| §5 positive-control probe | ✅ `POSITIVE CONTROL PASS` (6/6) |
| Preflight runner (Stage I, no campaign) | ✅ 11/11 pass |
| Protected hashes unchanged | ✅ `PF1`–`PF4` |
| Experiment spec / audit report / implementation report | ✅ this trio |

---

### Scientific interpretation boundary (binding on all B5.1 reporting)

**What Stage I actually establishes** (bounded — none of these is a learning/transfer result):

| Component | Reported result | Interpretation |
|---|---|---|
| Direct-M channel | M present at indices 1, 7, 13, 19, 25 | The receiver **can observe** local M |
| Spatial geometry | Moran's I 0.69293 → −0.00815 | The observation scramble **destroys spatial autocorrelation** |
| Substrate integrity | State and resource hashes unchanged under scramble | Scrambling is **observation-only** |
| Sender deposition | `ΔM` target = 0.18823 | Scripted sender produces a **localized M trace** |
| Positive control | 6/6 checks pass | **Channel presence and usability** demonstrated |
| Fidelity | F1–F4 pass | Wrapper and observation behaviour pass the reported tests |
| Preflight | 11/11 pass | Stage-I **readiness** checks pass |
| Training | Not performed | **No learning result exists** |

- A **positive control PASS** demonstrates the channel is *present and usable* — it is **not** a
  learning result and **not** evidence of information transfer.
- **Attribution note (Rev 2).** Arm A vs Arm B (`full` vs `resource_only`) removes **A/M/D/B/S
  together**, so it is a *broad substrate-observation* contrast and **cannot by itself attribute an
  effect to M**. M-specific attribution requires the `A vs m_ablation` contrast; spatial-M
  attribution requires `A vs C` under the completed Gate-6 rule (`MULTI_AGENT_B5_1_EXPERIMENT_SPEC.md`
  §2.1, §7.1).
- The implementation being correct does **not** establish any B5.1 scientific claim; that requires
  Stage II receiver training and the registered confirmatory analysis, which is **not authorized**.
- **Direct-M observation** ≠ **resource-mediated reception**; **disposal of an M trace** ≠
  **exploitation of it**; a **shared-substrate effect** ≠ **M spatial attribution**.
- A **scripted sender + learned receiver** is **not** learned coordination (that is B6).

**Hard stop.** Stage I is complete and preflight-verified. **Awaiting explicit authorization before
any Stage II training or confirmatory campaign.** B6 remains out of scope.
