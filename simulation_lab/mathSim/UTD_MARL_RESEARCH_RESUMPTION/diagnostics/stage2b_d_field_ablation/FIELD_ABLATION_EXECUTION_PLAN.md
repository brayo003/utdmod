# Stage 2b-D Per-Field Observation Ablation — Execution Plan (Proposed)

**Date:** 2026-12-21
**Status:** PROPOSED DESIGN — not executed. Requires explicit authorization and a registration commit before any run.
**Companion documents:** `FIELD_ABLATION_STATISTICAL_REDESIGN.md`, `FIELD_ABLATION_DESIGN_AUDIT.md`.

---

## 1. Scientific scope (unchanged)

Evaluate **already-trained full-substrate arm-B Gate-2 policies** under observation-level field ablations that hide selected substrate fields from the policy's observation only. The underlying substrate state, reward calculation, resource bookkeeping, action mapping, episode schedule, geometry/evaluation sets, and policy architecture remain the registered Gate-2 ones. No retraining of existing policies, no reward or environment changes.

Conditions (unchanged names and implementations verified in `field_ablation_lib.py`):

| ID | Intervention | Implementation |
|---|---|---|
| `BASE` | none | `FaithfulMARLEnv(obs_mode="full")` |
| `A_ZERO` | zero activation in every block | `FieldAblationEnv(zero_fields=(0,))` |
| `M_ZERO` | zero memory in every block | `FaithfulMARLEnv(obs_mode="m_ablation")` (registered) |
| `D_ZERO` | zero fieldDepth in every block | `FieldAblationEnv(zero_fields=(2,))` |
| `B_ZERO` | zero baseline in every block | `FieldAblationEnv(zero_fields=(3,))` |
| `S_ZERO` | zero structuralResistance in every block | `FieldAblationEnv(zero_fields=(4,))` |
| `RESOURCE_ONLY` | zero all five substrate fields | `FaithfulMARLEnv(obs_mode="resource_only")` (registered) |
| `SPATIAL_SHAM` | joint 5-field cell permutation | `ShamMARLEnv(sham_seed=SHAM_BASE+seed)` (registered) |

Each block is the 6-vector `[A, M, D, B, S, res_norm]` for own cell + N/S/W/E neighbours, followed by position (32-dim total). Ablation zeros the field in **every** occurrence; resource and position are untouched. `SPATIAL_SHAM` permutes all five substrate fields by one shared cell permutation; resource and position are untouched; marginals are preserved exactly.

---

## 2. Seed set and training requirements

### 2.1 Seeds

* **Legacy registered seeds:** `{0,1,2,3,4,5}` — arm-B checkpoints exist at `diagnostics/stage2b_d_gate2_runs/armB_seed{s}/latest.ckpt.pt`.
* **Fresh seeds:** `{7,8,9}`.
* **Excluded:** seed `6` — already consumed by the non-registered 250-episode Gate-2 pilot (`diagnostics/stage2b_d_gate2_pilot_seed6/`) and is not a 500-episode registered training run. It must not be relabeled or mixed into the n = 9 set.
* **Total registered redesign seeds:** `[0,1,2,3,4,5,7,8,9]` (n = 9).

### 2.2 Training runs required for fresh seeds

Three new arm-B training runs are required (`armB_seed7`, `armB_seed8`, `armB_seed9`), each:

* driven by the existing, unmodified `stage2b_d_gate2_runner.py` + `stage2b_d_gate2_campaign.py` using the registered Gate-2 randomized-location schedule and **500 episodes** (`G2.TARGET_EPS`), same snapshot, same config fingerprint;
* written to a new output root, e.g. `diagnostics/stage2b_d_gate2_extension_runs/` (never into the protected `stage2b_d_gate2_runs/`);
* validated after training: `stage2b_d_ckpt.latest_valid(..., expect_arm="B", expect_seed=s)`, snapshot hash `5889ebc7e3ee20b5` (computed from current sources), config fingerprint equal to `937f907e6175fdc2ff875179fe1378d9cc6a34600b991b84b7fd3f03e116b57e`, `progress.episodes_done == 500`.

No arm-A/C/D training is required for the science of field ablation. The only dependency on arm C is the spatial-sham schedule anchor (next section).

### 2.3 Spatial-sham schedule anchor for fresh seeds

`registered_sham_start_index(seed)` reads `env_state.episode_index` from the arm-C checkpoint so that the sham permutation sequence matches the registered Gate-2 arm-C evaluation. All six existing arm-C checkpoints (seeds 0–5) store `episode_index = 501` with `episodes_done = 500`.

For fresh seeds, two options exist:

* **Option 1 (recommended unless exact arm-C parity is demanded):** pre-register the constant `SHAM_START_EPISODE_INDEX = 501` for seeds 7–9, and assert in pre-flight that all six legacy arm-C checkpoints equal this constant. This avoids three unnecessary arm-C training runs and is deterministic (the counter advances per reset independently of policy actions).
* **Option 2:** also train arm-C seeds 7–9 for 500 episodes and read each `episode_index` from its checkpoint as the anchor. Costs three extra training runs.

Either option must be frozen in the registration document before execution.

---

## 3. Evaluation matrix

### 3.1 Total units and coverage

| Condition \ Seed | 0 | 1 | 2 | 3 | 4 | 5 | 7 | 8 | 9 | Units per condition |
|---|---|---|---|---|---|---|---|---|---|---|
| BASE | done | done | done | done | done | done | todo | todo | todo | 9 |
| A_ZERO | done | done | done | todo | todo | todo | todo | todo | todo | 9 |
| M_ZERO | todo | todo | todo | todo | todo | todo | todo | todo | todo | 9 |
| D_ZERO | todo | todo | todo | todo | todo | todo | todo | todo | todo | 9 |
| B_ZERO | todo | todo | todo | todo | todo | todo | todo | todo | todo | 9 |
| S_ZERO | todo | todo | todo | todo | todo | todo | todo | todo | todo | 9 |
| RESOURCE_ONLY | todo | todo | todo | todo | todo | todo | todo | todo | todo | 9 |
| SPATIAL_SHAM | todo | todo | todo | todo | todo | todo | todo | todo | todo | 9 |

* **Total required:** 8 conditions × 9 seeds = **72 units**.
* **Already present and reusable (9):** `BASE_seed{0..5}` (6), `A_ZERO_seed{0,1,2}` (3).
* **New evaluation units required:** **63**.
  * Legacy seeds 0–5: `A_ZERO` seeds 3–5 (3) + other six conditions × 6 seeds (36) = **39**.
  * Fresh seeds 7–9: all eight conditions × 3 seeds = **24**.
* Paired design: every condition is paired within the same policy seed (same checkpoint, same evaluation geometries, same RNG bases).

### 3.2 Per-unit evaluation content (unchanged from existing orchestrator)

For each `(condition, seed)`:

* `E_prim` = 4 training centres × 8 `D4_ODD` offsets = 32 geometries; sampled (primary) and greedy (secondary); `ep_key_base = 3000`.
* `E_gen` = held-out centre (19,19) × 8 `D4_EVEN` offsets = 8 geometries; sampled and greedy; `ep_key_base = 4000`.
* Deterministic evaluation RNG (`EVAL_BASE = 600000`); horizon `B.STEPS = 800`; snapshot translated per centre via `G2.translate_snapshot`.
* Probe reset (`ep_key=3000`) and forced-action reward probe recorded per unit to assert observation/substrate/reward integrity.

Evaluation geometries/seeds are **not** independent training seeds and must never enter the sign-flip test as independent units.

### 3.3 Compatibility of the 9 reusable legacy units

Before accepting the 9 legacy units into the n = 9 dataset, an automated compatibility check must verify every field below matches the redesign registration and fresh units:

* `arm_policy == "B"`, `seed` matches, `condition` matches filename;
* `snapshot_hash == "5889ebc7e3ee20b5"`;
* `config_fingerprint == "937f907e6175fdc2ff875179fe1378d9cc6a34600b991b84b7fd3f03e116b57e"`;
* `checkpoint_actor_hash` equals the hash recorded for that seed's arm-B checkpoint in the current run metadata / Gate-2 per-seed artifact;
* `E_prim.geometries` has 32 entries equal to `G2.eval_sets()[0]`, `E_gen.geometries` has 8 entries equal to `G2.eval_sets()[1]`;
* evaluation protocol fields/keys present and consistent (sampled/greedy records, `mode`, geometry ordering, zeroed indices for the condition);
* pre-run SHA-256 of the 9 files recorded and re-checked unchanged at report time.

If any check fails, that unit is **not** reused; it is re-executed into the new run set and the discrepancy reported. Existing files are never overwritten even on failure (rerun writes to a new path or a backup-safe mechanism per approval).

### 3.4 Output files (proposed new paths)

To avoid any overwrite of the 9 existing outputs while retaining a single flat unit layout, either of these is acceptable if fixed in registration; recommended:

* New unit output root: `diagnostics/stage2b_d_field_ablation/redesign/runs/{CONDITION}_seed{SEED}.json` containing the **63 newly executed units**.
* Legacy compatible units referenced read-only from `diagnostics/stage2b_d_field_ablation/runs/` (or copied byte-identically into `redesign/legacy_reused/` with hashes recorded). The analysis loader must read exactly the registered n = 9 seed set and reject extra/missing units.
* New training outputs: `diagnostics/stage2b_d_gate2_extension_runs/armB_seed{7,8,9}/` (all training artifacts, checkpoints, per-seed evaluations).
* New pre-flight/integrity outputs under `redesign/`: `FIELD_ABLATION_INTEGRITY_PREFLIGHT_V2.json`, `FIELD_ABLATION_INTEGRITY_V2.json`.
* New analysis outputs under `redesign/`: `FIELD_ABLATION_DECISION_N9.json`, `FIELD_ABLATION_REPORT_N9.md`, `FIELD_ABLATION_SPEC_N9.md`, `FIELD_ABLATION_RUNS_N9.jsonl`, `FIELD_ABLATION_EXECUTION_N9.log`, statistical configuration JSON (`FIELD_ABLATION_DESIGN_V2.json`) recording seed list, α, family, order, code/source hashes.
* Existing original 9 unit files, `FIELD_ABLATION_INTEGRITY_PREFLIGHT.json`, `FIELD_ABLATION_EXECUTION.log`, `gate2_decision.json`, Gate-2 runs, configured checkpoints, ledger, and Stage-5A artifacts remain byte-identical.

### 3.5 Expected resource scale (planning only)

Based on the actual recorded field-ablation unit wall times (≈ 838–1245 s per unit) and 3 workers, the 63 new units are roughly 6–7 worker-hours; the 3 new 500-episode arm-B training runs are estimated from the Gate-2 campaign wall time (110,650 s for 24 runs) at roughly 1–1.5 h per run. These are planning estimates from existing logs, not guarantees, and must be confirmed by a runtime gate.

---

## 4. Ordered execution steps (after authorization)

1. **Registration commit (new docs/config only):** freeze seed list `[0,1,2,3,4,5,7,8,9]`, condition definitions, endpoint, test, Holm family, decision rules, sham anchor option, file paths. No execution yet.
2. **Pre-flight on current code:** recompute and record protected source hashes (all 12 anchors, explicitly importing runner/campaign so their hashes are non-null), N9 checkpoint manifest (6 legacy + expected 3 new paths), snapshot hash, adapter assertions at seed 0 and at least one fresh-seed compatibility check; run dry.
3. **Train fresh arm-B seeds 7–9** with unmodified Gate-2 runner/campaign, 500 episodes, new outroot; validate checkpoints; record SHA-256 and config/snapshot fingerprints; do not touch `stage2b_d_gate2_runs/`.
4. **Re-verify compatibility of the 9 legacy units** (§3.3); if all pass, register them as reusable; else mark them for re-run into new output tree.
5. **Run the 63 missing evaluation units** via resumable orchestrator (new config-driven seed list and conditions), deterministic order, single- or multi-worker as approved, atomic write per unit, logging each unit.
6. **Run post-flight integrity:** all 72 units present and valid; protected sources unchanged; all legacy and new B checkpoints byte-identical; every unit's observation/substrate/reward probe assertions match expected condition semantics; legacy reused files hashes match pre-run manifest; evaluation geometries and RNG metadata match registration.
7. **Run analysis** exactly per `FIELD_ABLATION_STATISTICAL_REDESIGN.md` (§5 decision rules) on the frozen n = 9 seed set only.
8. **Report** with per-seed, per-condition and aggregate results, primary and secondary endpoints, contextual contrasts, Holm decisions, effect sizes/CIs, power caveat, and explicit `INCONCLUSIVE` handling.

---

## 5. Integrity checks (mandatory gates)

* **Observation intervention:** for every condition at probe seed(s), intended absolute indices are zero and all other 32-dim indices are byte-identical to `BASE`; resource (5,11,17,23,29) and position (30,31) never modified; `SPATIAL_SHAM` has res/position identical to BASE and exact marginals preserved.
* **Substrate invariance:** grid-state hash, resource hash, and agent-cell fields identical across all eight conditions at the same seed/geometry.
* **Reward integrity:** fixed-action sequence from fixed geometry produces identical post-state hash, resource hash, and reward components across all conditions.
* **Checkpoint integrity:** each evaluated seed's arm-B checkpoint hash recorded before/after; policy loading validates arm/seed/snapshot; no checkpoint is modified or regenerated.
* **Source protection:** all 12 protected source SHA-256 anchors match expected values before and after (and the two previously-null anchors, runner and campaign, must be explicitly hashed and non-null in V2).
* **Coverage:** exactly 72 valid units = 8 conditions × the 9 registered seeds; no missing, no extra seed (notably no seed 6), no duplicate condition–seed.
* **Pairing:** every contrast uses the same seed's arm-B policy and identical evaluation geometry/RNG configuration across conditions.
* **No silent substitution:** evaluation geometries/units are never counted as independent seeds; non-completeness forces `INCONCLUSIVE`.

---

## 6. What this plan does not authorize

No training, evaluation, code edit, or artifact creation beyond the design documents in this task. Execution requires separate explicit sign-off and the registration steps in §4.1.
