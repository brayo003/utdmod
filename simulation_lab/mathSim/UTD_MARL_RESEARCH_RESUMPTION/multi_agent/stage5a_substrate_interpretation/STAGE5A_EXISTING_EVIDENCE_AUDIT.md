# STAGE 5A — Existing Evidence Audit

**Task:** Stage 5A Phase I/III (evidence traceability). **Kind:** read-only. **Date:** 2026-12-13.
Every finding is traced to its raw artifact. Nothing was regenerated; no existing artifact modified.

Evidence tags: **OBSERVED** / **RECOMPUTED** / **INFERRED** / **NOT FOUND**.

---

## 0. Datasets / trajectories available

| Source | What it contains | Path |
|---|---|---|
| N1 estimator data | recorded substrate conditions + labels for state-count and `dM` prediction | `scripts/n1_estimator.json`; report `PHASE_N1_INFORMATION_INTERPRETATION_REPORT.md`; spec `PHASE_N1_INFORMATION_INTERPRETATION_SPEC.md` |
| Stage 2b-D field ablation | per-arm evaluation dumps for a single-agent frozen policy | `diagnostics/stage2b_d_field_ablation/runs/` |
| B5 / B5.1 eval dumps | multi-agent receiver evaluation JSON per condition/seed | `multi_agent/campaign_runs/`, `campaign_greedy_runs/`, `b5_1_direct_m/b51_eval_report*.json` |
| B6 gate artifacts | privileged oracle feasibility numbers | `multi_agent/b6_trace_transfer_v1/gate_e_corrected.json` |
| Oracle V2 | dwell-then-rest calibration | `multi_agent/pre_b6_oracle_v2/ORACLE_V2_CALIBRATION.json` |

---

## 1. N1 evidence — substrate information is present (OBSERVED)

### N1-B — joint fields carry information beyond M alone
- **Verdict: PASS.** Forward selection on 24 held-out conditions (8 per count class {1,2,3}):
  **M-alone = 0.375 accuracy**, adding `transport` → **0.750**; paired increment **Δ = +0.375**,
  95% CI **[0.083, 0.625]** (excludes 0).
- Leave-one-out from the full set: removing `transport` → 0.542 (Δ = +0.208, CI [0.042, 0.375]);
  removing `A`/`D`/`B`/`S` changes accuracy by exactly **0.0**.
- **`S ≡ 0.5` (std = 0.0)** — structurally constant in this data.

**Establishes:** the substrate *state* contains more count-class information than M alone, but the
surviving signal is **`transport`** (a readout), not the accumulator fields A/D/B/S.
**Does NOT establish:** agent usability, learning, or MARL authorization. Absolute accuracy 0.750 is
**below** the trivial aggregate baseline of 0.958.

### N1-C — neighbourhood context predicts subsequent M increments
- **Verdict: PASS (amplitude-qualified).**
- Low band (14 held-out): R² local-M **0.518** → R² context **0.760**, Δ **+0.242**, CI [0.2415, 0.2428].
- High band (14 held-out): R² local-M **0.280** → R² context **0.424**, Δ **+0.144**, CI [0.1435, 0.1442].
- **Intermediate band: INCONCLUSIVE** (no held-out cells).

**Establishes:** *neighbourhood context* improves prediction of future M change — i.e. the substrate is
spatially predictive.
**Does NOT establish:** that a *policy* reads or exploits this; the increment is a property of a
hand-built estimator on recorded states.

---

## 2. Stage 2b-D evidence — partially executed (OBSERVED)

- Directory: `diagnostics/stage2b_d_field_ablation/`. **Decision/report files NOT generated**
  (`FIELD_ABLATION_DECISION.json`, `FIELD_ABLATION_REPORT.md`, `FIELD_ABLATION_INTEGRITY.json` absent).
- Raw units present: **BASE seeds 0–5 (6/6)** and **A_ZERO seeds 0–2 (3/6)** = **9 of 48** planned.
  `M_ZERO, D_ZERO, B_ZERO, S_ZERO, RESOURCE_ONLY, SPATIAL_SHAM` **NOT FOUND**.
- Spot values (E_prim `recovery_mean`): BASE {45.905, 62.570, 55.709, …}; BASE−A_ZERO = {0.000, +0.251, 0.000}.
- **Design resolution limit:** n = 6 → min one-sided exact p = 1/64 = 0.015625 > Holm threshold
  α/5 = 0.01 ⇒ **the five-field Holm procedure can never reject at n = 6**; field-level results are
  descriptive only.

**Establishes:** no full-substrate vs resource-only vs scrambled W2 comparison exists.
**Does NOT establish:** anything at field level (incomplete; underpowered by construction).

---

## 3. B5.1 evidence — no productive or behavioural M-use (OBSERVED)

Report: `diagnostics/MULTI_AGENT_B5_1_RESULTS.md`; raw: `b5_1_direct_m/b51_eval_report*.json`.

- Confirmatory hierarchy (fixed-sequence): **stops at C1**. C1 (M-specific productive, R2)
  **p = 0.59375**, not rejected; `n_confirmed = 0`. **Verdict NO EVIDENCE.**
- Gates: Gate 4 (behavioural) **false**; Gate 5 (productive) **false**; Gate 6 (spatial-M)
  **NOT ASSESSED** (cond1 false).
- Behaviour near-constant across conditions: HARVEST fraction ≈ 0.905–0.913 (e.g. A_with 0.907,
  A_m_ablation 0.908, C_scramble 0.912). 12/12 checkpoints identity-verified.

**Establishes:** under the frozen config, *direct-M observation did not change receiver behaviour or
productivity* — an **observation-sensitivity/policy-dependence** negative for that trained receiver.
**Does NOT establish:** that the substrate is uninterpretable in general, nor anything about learned
sender–receiver coordination.

---

## 4. B6 evidence — sender attribution negligible (OBSERVED)

`gate_e_corrected.json`, `B6_TRACE_TRANSFER_DECISION.json`.

- Gate E corrected: mean sender-caused delta **+0.002826** (8/8 configs positive) vs threshold **5.0**
  → **FAIL**. H1 (formation) **SUPPORTED** (target M_final 0.7041, A_final 2.8e-5, eligible ~316 steps;
  grid-wide eligible cells up to 10). H2 (economic feasibility) **REJECTED**.
- Ancillary: **self-trace dominance** — a lone receiver that HARVESTs ~500 steps then rests earns
  **+36.87** with no sender. Collectable sender-trace neighbours yield ~0.0409/step < harvest 0.1/step.

**Establishes:** sender-created substrate does **not** yield meaningful *productive* (reward) advantage;
the receiver's own trace dominates.
**Does NOT establish:** that the receiver *could not interpret* a trace — B6 is a reward
(environmental-attribution) result, silent on interpretation.

---

## 5. Oracle V2 evidence — spatial viability constraint (OBSERVED)

`ORACLE_V2_DECISION.json`, `ORACLE_V2_REPORT.md`, `ORACLE_V2_CALIBRATION.json`.

| T_dwell | max eligible cells | viable configs | M_field_max |
|---|---|---|---|
| 100 | 0 | 0/8 | 0.080443 |
| 200 | 0 | 0/8 | 0.257761 |
| 300 | 1 | 0/8 | 0.472742 |
| 400 | 1 | 0/8 | 0.708342 |

Criterion (t_ready ≤ 500, ≥4 radius-3 cells with `A<0.01 ∧ M≥0.5`, ≥7/8 configs) **NOT met**.
`T_dwell_star = null`. Outcome **O0**; `b6_justified = false`.

**Establishes:** the useful M footprint is **≈1 cell**; widening is **diffusion/decay-limited**, not
dwell-limited.
**Does NOT establish:** that no single-cell trace can ever be informative.

---

## 6. Available policy checkpoints (OBSERVED inventory; not loaded)

| Group | Files | Schema |
|---|---|---|
| `multi_agent/receiver_train_runs/` | `ctr_seed500-505.pt`, `pb_seed500-505.pt` (12) | `{"actor": sd, "meta": {...}}` + `.progress.json` |
| `multi_agent/b5_1_direct_m/b51_train_runs/` | `b51_A_seed700-705.pt`, `b51_B_seed700-705.pt` (12) | `{"actor", "meta":{identity:"ma_six_action_receiver_v1", arm, obs_mode, seed, snapshot_hash, saturation}}` |
| `diagnostics/stage2b_d_gate1_runs/` | `seed_0-4/latest.ckpt.pt` (5) | full snapshot (`schema_version`, `identity`, `progress`, `env_state`, `agents[actor,critic,opt]`, rng hashes) |
| `diagnostics/stage2b_d_gate2_runs/` | `arm{A,B,C,D}_seed0-5` (24) | same full snapshot |
| `diagnostics/stage2b_d_gate2_pilot_seed6/` | 4 | same |
| `diagnostics/stage2b_d_checkpoint_validation/` | test fixtures incl. deliberate corruptions | same |

`multi_agent/pre_b6_oracle_*` contain **no** `.pt` (oracle/feasibility only).

**Establishes:** existing **evaluation-time** evidence (B5.1, Stage 2b-D) *used* checkpoints to test
observation sensitivity, and found none (B5.1) or could not resolve (2b-D).
**Does NOT establish:** that any checkpoint learned an interpretable representation — no probe/interp
analysis of these checkpoints exists (see Phase IV).

---

## 7. What each artifact establishes vs does not (summary)

| Artifact | Establishes | Does NOT establish |
|---|---|---|
| N1-B | substrate **state** carries info beyond M (via `transport`) | agent usability; absolute performance |
| N1-C | **neighbourhood context** predicts future M | policy interpretation |
| Stage 2b-D | (incomplete) a design exists | any field-level result (9/48 units; n=6 cannot reject) |
| B5.1 | trained receiver is **insensitive** to direct-M | substrate uninterpretable in general |
| B6 | sender trace gives **no productive** advantage | interpretation (silent) |
| Oracle V2 | footprint ≈1 cell; diffusion-limited | that single-cell traces are useless |
| Checkpoints | evaluation used them | any representation-level interpretation claim |

**Cross-cutting gap:** every existing *policy* result measures **reward or action frequency**, never a
**representation/interpretation probe**. The interpretation question is therefore **open**, and the
existing evidence is **insufficient** to answer it (consistent with the memo's three-claims separation).
