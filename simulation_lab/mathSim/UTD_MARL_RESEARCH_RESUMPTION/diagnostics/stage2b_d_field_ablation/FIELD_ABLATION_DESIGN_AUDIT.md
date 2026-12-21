# Stage 2b-D Per-Field Observation Ablation — Design and Implementation Audit

**Date:** 2026-12-21
**Branch / HEAD:** `defect-correction-baseline` @ `bc5075f938be6c08142aa390a388cd81bc448405`
**Audit mode:** read-only. No source, checkpoint, result, ledger, or protected artifact was modified.

---

## 1. Repository facts verified before design

### 1.1 Existing Gate-2 artifacts (historical, unchanged)

* `diagnostics/stage2b_d_gate2_runs/gate2_decision.json`: `NO EVIDENCE`; 4 arms × seeds 0–5 × 500 eps = 24 runs / 12,000 episodes; `n_seeds = 6`; contrasts B−A = +49.314 (6/6, p = 0.015625, Holm reject), B−C = +50.461 (6/6, p = 0.015625, Holm reject), B−D = −4.075 (2/6, p = 0.75, not rejected). Conjunctive gate failed. Historical verdict remains unchanged.
* `diagnostics/stage2b_d_gate2_runs/gate2_per_seed_final.json` exists; arm-B `E_prim.sampled.recovery_mean` per seed exactly equals the `BASE` values in the field-ablation units (mean 50.9635, SD 10.4728), confirming the `BASE` condition reproduces the registered arm-B evaluation.
* Pilot seed 6 exists only as a 250-episode diagnostic (`stage2b_d_gate2_pilot_seed6/`), not a registered 500-episode run; therefore seed 6 is not a clean member of a new confirmatory seed set.
* All six arm-C checkpoints store `env_state.episode_index = 501` and `progress.episodes_done = 500`.

### 1.2 Existing field-ablation artifacts and completeness

* Code present: `field_ablation_lib.py`, `field_ablation_run.py`, `field_ablation_stats.py`, `field_ablation_integrity.py`, `field_ablation_report.py`.
* Pre-flight present and passing: `FIELD_ABLATION_INTEGRITY_PREFLIGHT.json` (`adapter_assertions.all_pass = true`, observation intervention, substrate invariance, reward integrity all pass at probe seed 0).
* Completed units: 9/48 = `BASE_seed0..5` and `A_ZERO_seed0..2`. No M/D/B/S/RESOURCE_ONLY/SPATIAL_SHAM units; no decision/report JSON or markdown; no `FIELD_ABLATION_RUNS.jsonl` present.
* Existing 9 units' metadata verified compatible: arm B, checkpoint path `stage2b_d_gate2_runs/armB_seed{s}/latest.ckpt.pt`, snapshot `5889ebc7e3ee20b5`, config fingerprint `937f907e61...`, 32 E_prim + 8 E_gen geometries, probe grid hash `644302a76aa77e9b`.
* `A_ZERO` seed 0–2 descriptive paired differences: 0.0, +0.2504, 0.0 recovery units (mean 0.0835). Entropy differences ≤ 0.003. n = 3 only — recorded as descriptive observation, not an effect estimate or evidence of irrelevance.

---

## 2. What the implementation actually does (correctness audit)

### 2.1 Observation adapter — correct separation of observation vs substrate/reward

* `FieldAblationEnv.__init__` forces `obs_mode="full"` and stores `_zero_fields`; `_block` calls `super()._block(x,y)` (which returns `[A,M,D,B,S,res_norm]` from `self.grid.states[(x,y)]` and `self.resource[y,x]`) and then sets `b[i] = 0.0` for each selected field index. It does **not** mutate `grid.states` or `resource`.
* `FaithfulMARLEnv._obs_single` builds 32-vector from own + 4 neighbour blocks and appends position. Therefore masking affects every occurrence of the field (5 blocks), never resource index 5 or position 30–31.
* `M_ZERO` uses the registered `m_ablation` branch in `FaithfulMARLEnv._block` (`b[1]=0`); `RESOURCE_ONLY` uses registered `resource_only` (`b[0..4]=0`); both equivalent to the adapter's masking of (1,) and (0..4) respectively.
* `SPATIAL_SHAM` uses registered `ShamMARLEnv`: per-episode shared cell permutation `_pi` derived from `np.random.default_rng([sham_seed, _episode_index])`; `_block` samples the entire stored tuple at the permuted cell for all five fields, while `res_norm` is read from the true cell `(x,y)` and position untouched. Reward/step are inherited from `FaithfulMARLEnv` and read true grid cells, so sham is observation-only as intended.
* Reward accumulator `_RewardAccumMixin` reads `self.last_records` for agent 1 and accumulates components without altering returned values.
* Integrity pre-flight mechanically confirms (a) intended indices zeroed, all other indices identical to BASE; (b) substrate/resource/agent-cell fields identical across conditions; (c) forced-action sequence produces identical post-state/resource hashes and reward components across all conditions. This is strong evidence the observation/substrate/reward distinction is implemented correctly.

### 2.2 Policy/checkpoint loading

* `load_b_policy(seed)` validates via `CKPT.latest_valid(path, expect_arm="B", expect_seed=seed)`, loads actor/critic/optimizers, restores RNG states; `run_condition_seed` additionally checks checkpoint `snapshot_hash` against the rebuilt snapshot. No checkpoint is written.
* For `SPATIAL_SHAM`, `registered_sham_start_index(seed)` requires the arm-C checkpoint's `env_state.episode_index`; this creates a hidden dependency on arm-C artifacts for any new seed.

### 2.3 Statistical code

* `stage2b_d_gate2_stats.sign_flip_pvalue` enumerates all `2^n` sign patterns and computes exact one-sided p-value; correct.
* `holm_bonferroni` implements step-down Holm correctly.
* `field_ablation_stats.py` computes paired `BASE − condition` contrasts for recovery (primary), plus secondary reward components/entropy/discovery; exact one-sided and two-sided p; fixed-seed percentile bootstrap CI (descriptive); Holm over five fields; contextual RESOURCE_ONLY/SPATIAL_SHAM.
* `resolution_limit()` correctly computes and reports `holm_can_ever_reject = false` at n = 6, m = 5.
* `field_ablation_report.py` explicitly labels field inferences as descriptive at n = 6 and protects Gate-2 verdict from being re-decided.

---

## 3. Methodological weaknesses identified

### 3.1 Confirmed statistical resolution limitation (primary flaw)

At n = 6 with m = 5 Holm comparisons, p_min = 0.015625 > 0.01, so no field can ever be rejected. Completing the remaining 39 units at n = 6 would add descriptive information only; it cannot yield confirmatory field attribution under the current procedure. This is documented in code but not corrected.

### 3.2 Fixed seed list / hard-coded control flow

* `field_ablation_report.py` defines `SEEDS = list(L.G2.SEEDS)` (0–5); `field_ablation_run.py` defaults to `L.G2.SEEDS`; `field_ablation_integrity.py` `checkpoint_hashes` defaults to seeds 0–5. Extending the design currently requires either modifying these or adding a new configuration layer. Protected `stage2b_d_gate2_common.py` must not be edited to change `SEEDS`.
* `load_b_policy` hardcodes a single gate-2 runs root (`stage2b_d_gate2_runs`); fresh seeds trained into a new root are not loadable without a config/root mapping.
* `field_ablation_report.py` `compose_integrity` and report text hardcode "six-seed design cannot attain Holm significance"; `_verdict` text says "All field-level inferences are DESCRIPTIVE because the six-seed design cannot attain Holm significance". These must be superseded by n = 9 config-driven text, not patched in place without a versioned output path.

### 3.3 Hidden arm-C dependency for SPATIAL_SHAM on fresh seeds

`registered_sham_start_index(seed)` raises `FileNotFoundError` if arm-C ckpt seed is absent. For fresh seeds 7–9, either train arm-C (3 extra training runs) or pre-register a constant anchor. All six legacy C ckpts show `episode_index = 501` at `episodes_done = 500`, so a constant rule is empirically consistent, but the exact origin of the +1 offset (possibly one additional reset in the training/eval protocol) is not fully traced in this audit and should be verified before freezing it as registration.

### 3.4 Integrity pre-flight gap: two protected source hashes null

`FIELD_ABLATION_INTEGRITY_PREFLIGHT.json` records `protected_sources.stage2b_d_gate2_runner` and `...campaign` with `"path": null, "sha256": null, "match": null, "reason": "module not imported"`. I independently computed their SHA-256 and both match the expected anchors (`736a1b09...` and `c24251a5...`), so the files are the expected ones, but the pre-flight mechanism did not hash them because `protected_source_hashes()` only hashes modules present in `sys.modules` and the guarded import did not register them. This should be fixed in V2: hash by explicit file path, not via `sys.modules`, and fail pre-flight if any anchor is null/mismatched.

### 3.5 Pre-flight probe seed coverage

`adapter_assertions(snap, seed=0)` verifies only probe seed 0. Per-unit records do include probes for each `(condition, seed)`, but the post-run `compose_integrity` only reads the pre-flight assertions and does not re-verify each unit's individual probe/reward-probe results against BASE or across seeds. V2 should parse every unit's `probe`/`reward_probe` and assert condition semantics and normalization (e.g., identical grid/resource hash for the same seed across conditions; note grid hash may legitimately differ across seeds due to snapshot/seed? Actually snapshot is same and probe geometry same, restore_at uses seed for RNG? `restore_at(env,... seed ...)` resets env with seed, which affects initial substrate? Need check: B.build_snapshot same; reset(seed) maybe initial grid deterministic from snapshot; likely same across seeds; verify before deciding). Also the pre-flight doesn't verify `SPATIAL_SHAM` permutations specifically per seed beyond seed0; per-unit `sham_start_episode_index` is recorded and should be checked for all.

### 3.6 Potential check on `SPATIAL_SHAM` control validity

`ShamMARLEnv` preserves each field's marginal distribution exactly and permutes all five substrate fields by the same cell permutation, destroying spatial organisation while keeping within-cell joint tuples together (a cell reads the full tuple of another cell). Resources and position are not permuted, so the sham does not destroy resource-field spatial information. This is the same registered control used in Gate 2 (arm C), so it is valid as the matched historical sham; however, it isolates "spatial arrangement of substrate fields beyond resource/position", not all spatial information. Interpretation should state this explicitly. For fresh seeds using arm-B policies, `SPATIAL_SHAM` combines the arm-B policy with the sham observation environment; this is exactly the intended observation intervention.

### 3.7 Other observations

* Report SPEC text says horizon 800 steps; this matches `B.STEPS = 800` and is consistent across conditions; no issue.
* The existing `runs/` filename convention `${cond}_seed${seed}.json` and `_unit_done` check existence/required fields only; it does not validate snapshot/config compatibility of an existing file before skipping. V2 should validate content/hash before treating a unit as done.
* The existing orchestrator's `assemble_runs_jsonl` rewrites `FIELD_ABLATION_RUNS.jsonl` in place; V2 should write to new output path so existing outputs are untouched.

---

## 4. Compatibility assessment for extension

| Element | Status | Note |
|---|---|---|
| Existing arm-B seeds 0–5 checkpoints | Compatible | Hashes and snapshot/config fingerprints recorded; can be reused read-only |
| Existing 9 units (BASE 0–5, A_ZERO 0–2) | Compatible after automated check | Metadata matches registration; must be hash-locked and never overwritten |
| Fresh seeds 7–9 | Need training | Must use unmodified Gate-2 `runner`/`campaign`, 500 eps, same snapshot/config; write to new outroot |
| Seed 6 | Excluded | 250-episode diagnostic pilot; not a registered independent 500-episode seed |
| `G2.SEEDS` in protected `stage2b_d_gate2_common.py` | Must not edit | Redesign must carry its own seed config (e.g., JSON + new wrapper) |
| Arm-C dependency for sham anchor | Resolve in registration | Option 1 constant 501 (assert legacy C all equal) or Option 2 train C 7–9 |
| Existing stats/report code | Not directly reusable unchanged | Needs config-driven seed list/n; must produce new versioned outputs |
| Existing pre-flight | Passing but incomplete | Fix null runner/campaign hashes by explicit file hashing; add per-unit probe verification |

---

## 5. Unresolved uncertainties

1. **Between-seed variability for field ablations** is unknown; power depends strongly on σ_d. Only Gate-2 between-arm contrast SDs (~10.2–10.3 recovery units) and arm-B between-seed SD (~10.5) are available as scale anchors.
2. **Normality/symmetry of paired differences** under alternatives is unknown; simulation uses Gaussian assumptions. Small n and potential outlier seeds make exact inference sensitive.
3. **True effect sizes** for A, M, D, B, S are unknown. Existing 3-seed A_ZERO data show near-zero recovery differences but cannot support a conclusion.
4. **Mechanism behind n=9 / n=12 tradeoff:** n = 9 has acceptable power only for large effects; whether to invest in 3 vs 6 fresh training runs is a resource decision. If moderate effects are scientifically important, n = 12 is preferable; this audit cannot decide budget.
5. **Origin of arm-C episode_index = 501** vs `episodes_done = 500` should be traced in runner/eval source before pre-registering the constant sham anchor.
6. **Per-seed probe hash invariance** across seeds is not yet verified (pre-flight only ran seed 0). Must be checked before using per-unit probe assertions in V2.

---

## 6. Proposed code / configuration changes (NOT implemented)

All paths relative to `diagnostics/stage2b_d_field_ablation/` unless noted. The recommendation is to add versioned V2 modules/configs and leave existing files intact where possible; exact implementation requires approval.

| # | Exact path | Proposed change / purpose |
|---|---|---|
| 1 | `FIELD_ABLATION_DESIGN_V2.json` (new) | Frozen registration: `seeds: [0,1,2,3,4,5,7,8,9]`, condition list, primary endpoint, family, α, decision rules IDs, `legacy_seeds`, `new_seeds`, `excluded_seeds:[6]`, sham anchor option (`sham_start_episode_index: 501` or arm-C path rule), output root, protected source anchor hashes, checkpoint manifest. |
| 2 | `field_ablation_config_v2.py` (new) | Loads the design JSON; exposes `SEEDS`, `NEW_SEEDS`, `LEGACY_RUNS_DIR`, `NEW_RUNS_DIR`, `EXTENSION_RUNS_ROOT`, `SHAM_START_EPISODE_INDEX`, and compatibility predicates. Avoids editing protected `G2.SEEDS`. |
| 3 | `field_ablation_lib.py` | Add optional `runs_root`/seed config support in `load_b_policy` / `b_ckpt_path` so fresh seeds resolve to `diagnostics/stage2b_d_gate2_extension_runs/armB_seed{s}/latest.ckpt.pt`; allow `registered_sham_start_index` to fall back to registered constant for fresh seeds; no changes to env/condition semantics. |
| 4 | `field_ablation_run.py` | Accept design config path; default seeds from V2 config; write new units to `redesign/runs/` (or approved path) with atomic writes; never rewrite existing `register`/`runs/` files; add pre-run hash manifest; validate existing unit metadata before treating done; avoid overwriting legacy `FIELD_ABLATION_EXECUTION.log`/`RUNS.jsonl` (use V2 paths). |
| 5 | `field_ablation_stats.py` | Make `SEEDS`/n config-driven (not hard-coded); add explicit validation that all contrasts use exactly n = 9 unique seeds and complete condition × seed coverage; keep same exact test/Holm code; add optional power/sensitivity summary reporting; compute n = 9 resolution limit dynamically. |
| 6 | `field_ablation_integrity.py` | Hash protected sources by explicit filesystem paths (fix null runner/campaign anchors; fail if any anchor null/mismatch); accept seed list/config; verify per-unit `probe` and `reward_probe` assertions across all conditions/seeds; verify legacy unit hashes unchanged; include extension checkpoints in manifest. |
| 7 | `field_ablation_report.py` | Produce versioned V2 decision/report/spec outputs under `redesign/`; use config n/seed list and dynamic resolution text; implement decision rules from `FIELD_ABLATION_STATISTICAL_REDESIGN.md` §5 (contribution / non-rejection caveat / multi-field / contextual / inconclusive); never emit "descriptive only" text based on n = 6; keep Gate-2 verdict untouched. |
| 8 | `field_ablation_integrity.py` (CLI) | Add `--config FIELD_ABLATION_DESIGN_V2.json --out redesign/FIELD_ABLATION_INTEGRITY_PREFLIGHT_V2.json`; default output unchanged for backwards compatibility. |
| 9 | Optional new `REDESIGN_RUNBOOK.md` (new) | Documents authorization/registration commit, exact commands (not run here), and post-run acceptance gates. |
| 10 | No changes | Do not modify `diagnostics/stage2b_d_gate2_common.py`, `stage2b_d_gate2_runner.py` (except optionally an unchanged wrapper invocation), `stage2b_d_gate2_runs/`, `gate2_decision.json`, `UTD_MASTER_EVIDENCE_AND_EXECUTION_LEDGER.md`, `multi_agent/stage5a_substrate_interpretation/`, existing `runs/` files, existing `FIELD_ABLATION_INTEGRITY_PREFLIGHT.json`, existing execution log. |

---

## 7. Compliance statement

* No training, evaluation, or Minecraft process was launched.
* No existing experimental outputs, trained policies, Gate-2 results/decisions, protected ledgers, or Stage-5A artifacts were modified, deleted, renamed, regenerated, or committed.
* Git history was not modified; no commits were made.
* The only files created in this task are the three design/audit markdown documents in `diagnostics/stage2b_d_field_ablation/`. This directory contains no repository protection contract prohibiting new design documents; the protected artifacts outside it (Gate-2 results, master ledger, Stage-5A) were left untouched.
