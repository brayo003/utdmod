# Stage 6 — Substrate Information Production and Independent Information-Content Experiment (2026-12-27)

This directory is a new, self-contained Stage 6 experiment. It does **not** train or
evaluate a receiver policy and does **not** modify any frozen production source,
substrate equation/coefficient/threshold, Minecraft mod, Stage 5 receiver reward or
training artifact, historical result, or Git state. All new files live under
`results/stage6_substrate_information_content_20261227/`.

## Purpose

Independently test the interaction-generated UTD substrate trace along four
confirmatory axes, plus persistence:

1. **Production** — does controlled interaction produce the expected substrate state
   relative to matched controls?
2. **Persistence** — does the produced state persist after interaction stops?
3. **Information content** — can the substrate trace be decoded from the receiver's
   ordinary local observation?
4. **Incremental information** — does the substrate channel add information beyond
   ordinary environmental observations?
5. **Structural contribution** — does classification depend on spatial/temporal
   arrangement beyond preserved feature marginals?

Stage 6 is an independent information experiment, not another Stage 5
receiver-harvesting/training attempt.

## Registered verdicts

| Axis | Verdict |
|---|---|
| Production | `INTERACTION_TRACE_PRODUCTION_ESTABLISHED` |
| Persistence (supporting) | `PERSISTENCE_SUPPORTED` |
| Information content | `SUBSTRATE_INFORMATION_CONTENT_ESTABLISHED` |
| Incremental information | `INCREMENTAL_SUBSTRATE_INFORMATION_ESTABLISHED` |
| Structural attribution | `SUBSTRATE_STRUCTURE_CONTRIBUTION_NOT_ESTABLISHED` |
| Behavioural utility / awareness / biological memory / cognition | **NOT TESTED / NOT ESTABLISHED** |

## Design summary (pre-registered in `experiment_manifest.json`)

- Fixed receiver/probe at `(16,16)`; interacting agent 0 at target.
- 8 directions × radii `{2,3,4}` × dwells `{200,400}` = **48 independent seed
  configurations** (`61001..61048`), one config per seed.
- Three matched conditions per seed (144 episodes total):
  - `P`: agent 0 HARVEST at target for `dwell` steps; substrate impulse + extent
    delivered; resource depleted.
  - `S`: matched HARVEST dwell with `suppress_agents=(0,)`; substrate impulse/extent
    withheld, resource depletion still occurs.
  - `N`: agent 0 REST at target; no substrate input and no resource depletion.
- Then 400 follow-up REST steps. Full 13-field grid state, resource, and production
  32-D receiver-local observation saved at offsets `[0,25,50,100,200,400]` after
  interaction (plus initial snapshot).
- Train/test split by seed/config (never by time point): per direction, held-out
  test configs are `(radius=2,dwell=200)` and `(radius=4,dwell=400)` → 16 test
  seeds / 32 test episodes; remaining 32 seeds / 64 train episodes.
- Primary target `T1`: binary `P` (1) vs `S` (0), i.e. substrate input present vs
  withheld while ordinary local probe observation is matched.
- Feature sets at decoder offsets `[0,50,100,200,400]`:
  - `A_ordinary_only`: probe-local `resource_norm` at 5 local cells + normalised
    probe position = 35 values.
  - `B_substrate_only`: local `A,M,D,B,S` at 5 local cells × 5 times = 125 values.
  - `C_ordinary_plus_substrate`: 160 values (A ∥ B).
  - `D_matched_control`: combined model applied to matched-control substrate input.
- Primary decoder: L2 logistic regression (`C=1.0`, balanced, train-only
  StandardScaler, `lbfgs`, `max_iter=5000`). Secondary exploratory: depth-4 decision
  tree and 300-tree random forest.
- Controls: substrate ablation, spatial scrambling, temporal scrambling, matched
  `S`/`N` background inputs, 200 training-label permutations.
- Metrics: balanced accuracy (primary), accuracy, ROC AUC, log loss, Brier score,
  5-bin ECE/calibration, confusion matrix; 2000-resample paired bootstrap over
  test seeds; exact/sign-flip/permutation tests; Holm correction where registered.
- Decision rules and thresholds were fixed in `experiment_manifest.json` before
  episode execution.

## Verdict rationale (summary; full details in `FINAL_REPORT.md`)

- **Production:** P creates strong local substrate state at the interaction cell
  (mean target `M = 0.6454`, range `0.3766..0.9142`, vs `0.0` in N and S; 48/48 seeds
  positive; paired P−N 95% CI `[0.5670, 0.7238]`, p `9.999e-05`; P−S identical;
  N and S states exactly unchanged from initial). Established.
- **Persistence:** At +400 steps mean target `M = 0.5024` vs `0.0` in N/S; retention
  `78.45%` of offset-0 value; paired P−N p `9.999e-05`; supported.
- **Information content:** Substrate-only logistic decoder test BA `1.0` (16/16 P
  and 16/16 S correct; 95% bootstrap CI `[1.0, 1.0]`, AUC `1.0`, log loss `0.0257`,
  Brier `0.00122`, ECE `0.0251`); label-permutation p `0.004975`; ordinary-only BA
  `0.5`; matched-control/background BA `0.5`. Established.
- **Incremental information:** Combined minus ordinary BA `+0.5` (95% CI `[0.5,0.5]`,
  sign-flip p `0.0002`, label-permutation p `0.004975`, log-loss reduction
  `0.6674`); zeroing substrate returns BA to `0.5`; matched controls `0.5`.
  Established.
- **Structural attribution:** Spatial scrambling (permute 5 local cells per field
  and time) preserves BA `1.0` (`delta = 0.0`, Holm p `1.0`). Temporal scrambling
  reduces BA to `0.875` (`delta = 0.125`, bootstrap 95% CI `[0.03125, 0.21875]`,
  raw seed sign-flip p `0.0658`, Holm p `0.1316`, AUC remains `1.0`). Under the
  pre-registered rule neither scramble yields a positive drop significant after
  Holm correction, so structural contribution is **NOT ESTABLISHED**. The temporal
  drop is suggestive but not confirmatory; spatial arrangement of the 5-cell local
  window is not required for T1 because per-field magnitude alone separates P/S.

## Directory contents

- `experiment_manifest.json` — pre-registered design, endpoints, rules, seeds.
- `source_inventory.json` — authoritative file/line references and historical refs.
- `production_results.json`, `persistence_results.json` — production/persistence
  aggregates and per-seed records.
- `dataset_manifest.json` — T1 dataset construction, split and feature definitions.
- `decoder_results.json` — all decoder metrics/predictions summary, T2/T3 exploratory.
- `ablation_results.json`, `scrambling_results.json`, `permutation_results.json`,
  `statistical_analysis.json` — controls, nulls, contrast tests.
- `integrity_manifest.json` — SHA-256 of every file in this directory except itself.
- `FINAL_REPORT.md` — full scientific report with nine required questions, split
  into implementation facts, statistical evidence, limitations, conclusions.
- `raw_results/` — `run_log.json`, `baseline_repo_state.json`, `episodes/` (144 npz +
  144 json), derived `dataset_T1.npz`, `decoder_predictions.json`,
  `permutation_null_distributions.json`, `verification_report.json`,
  `test_results.json`.
- `scripts/` — baseline capture, manifest, source inventory, episode runner,
  analysis library/script, independent verification, integrity check.
- `tests/` — unit/integration tests for raw integrity, controls, separation,
  scrambling marginals, dataset/metric recomputation and deliverables.

## Reproduction (all commands from `scripts/`)

Use `PYTHONDONTWRITEBYTECODE=1` and single-threaded BLAS/Numba as in execution:

```bash
cd scripts
export PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 \
       MKL_NUM_THREADS=1 NUMBA_NUM_THREADS=1 \
       NUMBA_CACHE_DIR=/tmp/opencode/numba_cache
export PYTHONPATH=.
python stage6_capture_baseline.py     # pre-execution baseline (already captured)
python stage6_write_manifest.py       # pre-registered manifest
python stage6_source_inventory.py     # source references
python stage6_run_episodes.py --workers 2   # ~370 s; writes all 144 raw episodes
python stage6_analyze.py              # writes all analysis JSONs + raw artifacts
python stage6_verify.py               # independent recomputation checks
python -m unittest discover -s ../tests -v   # tests
python stage6_integrity.py            # integrity manifest + hash verification
```

Note: `stage6_capture_baseline.py` must not be rerun after analysis without also
restoring/rechecking the baseline; its pre-execution result is preserved in
`raw_results/baseline_repo_state.json`. Re-running `stage6_analyze.py` after final
`integrity_manifest.json` would change hashes; rerun `stage6_integrity.py` afterwards
if any file is regenerated.
