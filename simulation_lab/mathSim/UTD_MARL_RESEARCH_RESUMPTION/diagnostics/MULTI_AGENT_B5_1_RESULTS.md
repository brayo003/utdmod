# B5.1 — Direct-M Information Channel and Receiver-Learning Correction
## Stage II Results and Decision Report (Rev 4)

**Status:** Stage II **executed and complete**. Outcome: **`NO EVIDENCE`** (confirmatory).
**Authorization:** explicit Stage II execution authorization (2026-12-12) under the Rev 4
specification (`MULTI_AGENT_B5_1_EXPERIMENT_SPEC.md`, §13 = registered fixed-sequence C1–C4).
**Frozen sources:** unchanged (`java_faithful_substrate.py` `52bacdac…`, `faithful_marl_env.py`
`e06d3878…`, `ppo_architecture.py` `24b6b1c2…`, `stage2b_b_ppo.py` `50e3cb73…`; accelerated backend
activation `3a6033ec…`). No substrate, coupling, PPO-architecture or numerical configuration changed.

---

## 1. Mission and question

B5.1 asks whether a **direct-M** information channel (the receiver observing the memory field **M**
directly, at registered global indices `1,7,13,19,25`) is **productively exploited** — i.e. whether
a receiver given M harvests a sender-created M trace **because of M**. The **primary** hypothesis
(`H_P`, Rev 4) is operationalized by the **M-specific** contrast `A_with` vs `A_m_ablation` on the
**R2** endpoint (productive harvest; recovery excluded).

## 2. Preamble — Stage-I boundary

Stage I (read-only audit, additive implementation, positive-control probe, fidelity, preflight)
established only **channel availability** — that the receiver **can** observe local M and that the
observation scramble destroys spatial autocorrelation (`Moran's I 0.69293 → −0.00815`). Stage I
established **no** learning or transfer result (§11 of the spec). Stage II consumed the registered
budget to test learned exploitation for the first time.

## 3. Compliance check performed before execution

Before any training, the Rev 4 spec, the Stage-I implementation report, `b51_preflight.json`, and the
actual training/evaluation/statistics/persistence implementations were read, and the executable
configuration was confirmed against the spec **directly from the specification**:

- budget `TRAIN_EPS=300`, `STEPS=800`; training seeds `{700..705}`; evaluation seeds `{1100..1105}`;
- nine-condition evaluation roster; registered thresholds `m_TV=0.05`, `α=0.05`;
- evaluation-seed → trained-policy pairing `1100+i ↔ 700+i`.

**One genuine implementation inconsistency was found and reported before execution** (see §14,
deviation `D-B5.1-1`) and corrected under explicit authorization before any experimental result was
produced.

## 4. Training (§4) — executed in full

- Arms **A** (`full`, M visible) and **B** (`resource_only`, M-blind control), **independently** from
  the **matched** initialization `ma_sender.make_pb_receiver(policy_seed=seed, init_seed=seed)`.
- Seed separation preserved; matched A/B randomization; HARVEST reachable; atomic per-episode
  progress; atomic episode-boundary checkpoints; **no** substitution of the frozen Gate-2 policy.
- **Budget executed: 12 / 12 runs, 3,600 / 3,600 episodes** (6 seeds × 2 arms × 300 episodes × 800
  steps). Training log ends `[b51-train] done: 12/12 ok -> b51_train_runs`.
- **0** saturation-guard trips; all 12 checkpoints written atomically.

## 5. Checkpoint identity / configuration verification (§4 requirement 8)

Every checkpoint was verified against its recorded identity/config; manifest
`b51_stage2/stage2_training_manifest.json` → **`all_verified: true`, 12/12**:

| check | expected | observed |
|---|---|---|
| `identity` | `ma_six_action_receiver_pb_v1` | 12/12 match |
| `n_actions` | 6 (HARVEST reachable) | 12/12 match |
| `train_eps` | 300 | 12/12 match |
| `arm` / `seed` | A/B and 700–705 | 12/12 match |
| `trained` | true | 12/12 true |

Combined SHA-256 over the 12 checkpoints: `2ce6b7373d5a6c994cb9290337b07bd3317de429f5151a4a1e52208e5b1729c3`.

## 6. Evaluation execution (§5) — all nine conditions, both directions

`b51_eval.py` ran the complete registered roster — `A_with, A_without, A_no_sender, A_m_ablation,
C_scramble, C_coupling_shuffle, B_private, B_with, B_without` — over **both** directions
(`0->1` primary, `1->0` descriptive replication) and **all six** evaluation seeds `{1100..1105}`.
Policies were resolved through the registered pairing `train_seed_for(eval_seed)`; the report records
`seed_to_checkpoint` `{1100:700 … 1105:705}` and per-condition checkpoint paths/hashes. **Zero load
errors**; all six registered contrasts `ANALYZED`.

**Sampling flavour:** `sampled` is primary (`b51_eval_report.json`); `greedy` is the companion
(`b51_eval_report_greedy.json`).

## 7. Endpoints and estimators

- **R1 — behavioural:** `T_shift = ½·Σ_a |mean_s Δ_s(a)|` (TV between **seed-averaged** action
  distributions); `Δ_s = P_Awith(s,·) − P_control(s,·)`. It is an **aggregate** distribution shift,
  **not** per-seed consistency; per-seed distributions and per-seed TVs are persisted.
- **R2 — productive:** paired per-seed `r_harvest` (recovery excluded), exact paired sign-flip.
- **Statistics:** exact `2^6` sign-flip enumeration (reported p = exact `k/64`); per-contrast Holm over
  `{R1,R2}` for the **secondary** contrasts; the **confirmatory** family `{C1..C4}` is corrected by the
  Rev 4 **fixed-sequence gatekeeping** procedure (each step at full `α=0.05`, stop at first failure).
- **Experimental unit:** the independent trained seed (six paired units); minimum attainable exact
  one-sided p = `1/64 = 0.015625`.

## 8. Registered confirmatory hierarchy (§6 / Rev 4 §13) — RESULT

**Sampled (primary):**

| Step | Hypothesis | Contrast | Endpoint | p (exact) | reject | practical | confirmed |
|---|---|---|---|---|---|---|---|
| **C1** | M-specific productive (primary) | `A_with` vs `A_m_ablation` | R2 | **0.59375** | no | no | **no** |
| C2 | M-specific behavioural | `A_with` vs `A_m_ablation` | R1 | 0.8125 | — | no | not tested |
| C3 | spatial-M productive | `A_with` vs `C_scramble` | R2 | 0.8125 | — | no | not tested |
| C4 | spatial-M behavioural | `A_with` vs `C_scramble` | R1 | 0.65625 | — | no | not tested |

**Procedure outcome:** the hierarchy **stops at C1** (`stop_step = C1`, `n_confirmed = 0`). Because C1
is **not rejected**, C2–C4 are **descriptive only** and receive no confirmatory status.
**Confirmatory verdict: `NO EVIDENCE`.**

**Greedy companion (secondary):** `C1` p = `1.0` (not rejected); C2 and C4 reach p = `0.03125` and
meet the practical criterion, but are **gated behind the failed C1** and are reported descriptively
only. **Verdict: `NO EVIDENCE`.**

## 9. Gates 4–6 (§7)

| Gate | Definition | Result |
|---|---|---|
| **Gate 4** | behavioural exploitation — `R1::reject` **and** `T_shift ≥ m_TV` | **false** |
| **Gate 5** | productive exploitation — `R2::reject` **and** advantage ≥ relative margin | **false** |
| **Gate 6** | spatial-M attribution — four-condition rule (§7.1) | **false — NOT ASSESSED** |

Gate 6 detail: `cond1` (productive advantage without scramble) = **false** → Gate 6 is **not assessed**
(no productive advantage exists to attribute). `cond2` = true; `cond3`
(`adv_scr ≤ 0.5·adv_with`: `0.5167 ≤ 0.075`) = false; `cond4` (scrambled not significant) = true.
Per §7.1, a failed/not-assessed Gate 6 is reported as *attribution not established*, never as
evidence of spatial-M attribution. **Tiered verdict: `NO EVIDENCE`.**

## 10. Secondary (descriptive) contrasts

| Contrast | Endpoint | value | p (exact) |
|---|---|---|---|
| `A_with` vs `A_without` (sender removal) | R2 mean advantage | 0.1500 | 0.50000 |
| `A_with` vs `A_without` | R1 `T_shift` | 0.0023 | 1.00000 |
| `A_with` vs `A_m_ablation` (M-specific) | R2 mean advantage | −0.0667 | 0.59375 |
| `A_with` vs `A_m_ablation` | R1 `T_shift` | 0.0025 | 0.81250 |
| `A_with` vs `C_scramble` (spatial-M) | R2 mean advantage | −0.3667 | 0.81250 |
| `A_with` vs `C_scramble` | R1 `T_shift` | 0.0046 | 0.65625 |
| `C_scramble` vs `A_without` | R2 mean advantage | 0.5167 | 0.20313 |
| `B_with` vs `B_without` | R2 / R1 | 0.0000 / 0.0000 | 1.00000 |

All secondary contrasts are null; no `T_shift` approaches the `m_TV = 0.05` meaningful-effect
threshold (largest `T_shift` = 0.0065).

## 11. Per-condition behaviour (sampled, direction `0->1`)

Mean receiver `r_harvest` / HARVEST fraction, averaged over the six evaluation seeds:

| Condition | mean `r_harvest` | mean HARVEST frac |
|---|---|---|
| `A_with` | 72.57 | 0.907 |
| `A_without` | 72.42 | 0.905 |
| `A_no_sender` | 72.42 | 0.905 |
| `A_m_ablation` | 72.63 | 0.908 |
| `C_scramble` | 72.93 | 0.912 |
| `C_coupling_shuffle` | 72.65 | 0.908 |
| `B_private` | 73.05 | 0.913 |
| `B_with` | 76.32 | 0.954 |
| `B_without` | 76.32 | 0.954 |

The receiver behaviour is **essentially identical** across the M-present / M-removed / M-scrambled
Arm-A conditions: the trained receivers saturate on local HARVEST and their harvest is **insensitive**
to the sender's M trace. (Arm B's `resource_only` receiver harvests slightly more, consistent with its
M-blind, near-greedy policy.)

## 12. Interpretation and boundary

- The **registered confirmatory result is `NO EVIDENCE`** for a direct-M productive or behavioural
  effect. The primary M-specific productive contrast (C1) is null and the confirmatory hierarchy stops
  immediately.
- This is a **bounded negative**: it applies to the **frozen configuration** (substrate, coupling,
  PPO architecture, budget `300×800`, six seeds, this reward and observation protocol). It does **not**
  refute UTD in general and does **not** address learned sender–receiver coordination (B6, not
  authorized).
- The result is **consistent with** the prior B5 finding (Revision 12 of the ledger): a
  `resource_only`, near-greedy receiver does not convert a sender-created substrate trace into a
  behavioural or utility advantage. B5.1 tested the *direct-M* variant (receiver observes M
  explicitly) and likewise finds no productive or behavioural dependence.
- The **greedy companion** shows a weak, *descriptive*, statistical hint on the **R1** behavioural
  contrasts (C2/C4, p = 0.03125), but **not** on the primary **R2** productive step (C1, p = 1.0);
  because the fixed sequence stops at C1, these are not confirmatory and cannot support any
  M-specific or spatial-M attribution claim.

## 13. Replication across directions

`0->1` is the registered primary direction; `1->0` is a descriptive replication. Both directions are
computed and stored in the report records; the confirmatory analysis uses the registered primary
direction only.

## 14. Execution integrity and deviations (operational, non-scientific)

- **`D-B5.1-1` (pre-execution, corrected under authorization).** `b51_eval.py` resolved the policy
  checkpoint by the **evaluation** seed (`b51_{arm}_seed{1100..1105}.pt`) while training writes
  `b51_{arm}_seed{700..705}.pt`; `train_seed_for` existed but was unused, so every policy load would
  have raised `FileNotFoundError` → `MISSING_RECORDS` → `INCONCLUSIVE`. This was reported before the
  affected run; the fix (resolve paths via `train_seed_for(eval_seed)`, plus an explicit pairing
  assertion `1100→700 … 1105→705`) touched **only `b51_eval.py`**. No threshold, sample size, endpoint,
  roster, statistical rule, substrate equation, PPO architecture or numerical config was changed; the
  registered seeds `{700..705}` and `{1100..1105}` were preserved. Post-fix `b51_eval.py` SHA-256:
  `439dd022436d2dad1f3ef981b4e26f0dbb2e75d508b0c75f8c1cb7c76cc501d3`.
- **`D-B5.1-2` (reporting).** To satisfy spec §6 (“`sampled` is primary; `greedy` is a companion —
  both reported”), the greedy companion was executed as a **supplementary, non-gating** pass over the
  **same** registered units/conditions and written to a **separate** artifact
  (`b51_eval_report_greedy.json`); the sampled dataset (`b51_eval_report.json`) is untouched. Greedy
  carries no confirmatory status.
- **`D-B5.1-3` (provenance/manifest, non-scientific).** The first ad-hoc training-manifest script read
  the checkpoint metadata under the wrong key (`"metadata"` instead of the stored `"meta"`), yielding
  `all_verified: false` and a `NoneType` error. This was a **reporting-script** defect, not a
  checkpoint defect; the regenerated manifest reads the correct key and reports `all_verified: true`
  (12/12). No checkpoint was modified.

## 15. Artifacts

| Artifact | SHA-256 |
|---|---|
| `b51_train_runs/b51_{A,B}_seed{700..705}.pt` (12) | combined `2ce6b737…` |
| `b51_stage2/stage2_training_manifest.json` | `259ed8277cd110199f4f173592f9534d9b4f908d51d5a40ea59b9dd8e0042b79` |
| `b51_stage2/stage2_provenance.json` | `fc7d686bf9dc07e9b102bf701ae9096c11f458e81a7966e8b10c98dede762abf` |
| `b51_stage2/stage2_train.log` | training log (`12/12 ok`) |
| `b51_stage2/stage2_eval.log` | evaluation log (sampled + greedy) |
| `b51_eval_report.json` (sampled primary) | `163e9a7bcc959c53008417ce20dc55fe2c8819744827d3fdf75ff472064db3df` |
| `b51_eval_report_greedy.json` (greedy companion) | `7ea9986cf35b0f1baf701d193452221da97b1a994df554377a89fa7c26c3acc8` |
| `b51_eval.py` (post-fix) | `439dd022436d2dad1f3ef981b4e26f0dbb2e75d508b0c75f8c1cb7c76cc501d3` |
| `b51_train.py` | `641bd04ae4db62f4a950642600f987a12dc89b369dfd3ad9e19d62975eb9d3bf` |
| `b51_common.py` | `129f9bcf79f758389f29f4e783ca6be8eb3ba2b7c76b63a6c125e64233ba1216` |
| `b51_stats.py` | `3d57328db43ba7bdac078a7c27579bcca23425af24acd24ec7f99544b15e74a9` |

Provenance (`stage2_provenance.json`): `git_head = 9da09b21419662b057ca8eadf9b8523f9baaafc8`,
`git_branch = defect-correction-baseline`, Python 3.10.12, Linux-6.17.4; protected manifest SHA-256
`825e47398e8c3daaa2ad25d3ff950166e7cff7939428abe6ce9b6539f40b25d9`.

## 16. Conclusion

Under the Rev 4 registered design, the **direct-M channel is not productively or behaviourally
exploited** by the trained receiver: the primary M-specific productive contrast (C1) is null
(p = 0.594), the fixed-sequence confirmatory hierarchy stops at C1, Gates 4/5/6 all fail, and the
registered confirmatory verdict is **`NO EVIDENCE`**. All protected sources are unchanged; every
checkpoint is identity-verified; all nine evaluation conditions ran in both directions over all six
evaluation seeds with zero execution errors. The result is a bounded negative for the frozen
configuration and does not address B6 (learned sender–receiver coordination, not authorized).
