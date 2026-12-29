# Evaluation Guide

## What to evaluate

Separate at least these evidence levels:

1. **Production:** interaction changes substrate state relative to matched
   controls (e.g. Stage 6 P/S/N).
2. **Information content / identification:** can a decoder/policy recover the
   relevant distinction from the production observation? Report balanced
   accuracy/chance and paired seed-level tests.
3. **Persistence:** does the distinguishing state/information remain after rest
   or delay? Report delay, state metrics, and consequential recoverability.
4. **Utility / decision improvement:** does the information improve a specified
   decision task under frozen controls? State the task and scope.
5. **Transfer / coordination / generalization / superiority:** only claim these
   when the specific endpoint, controls, and seeds support them. Do not infer
   them from information content alone.

## Reference evaluation workflow

```bash
scripts/validate.sh
PYTHONPATH=src python -m utd_marl info
PYTHONPATH=src python -m utd_marl config reference
```

Tests cover canonical digest parity, reference vs accelerated bit equality,
observation/reward invariants, snapshot replay, deterministic digests, and
examples. For a new experiment, evaluate on held-out seeds/layouts not used in
training and store raw episodes plus a manifest.

## Statistical discipline from historical protocols

- Statistical unit is usually one **training seed**; layouts nested inside a
  seed are not independent replications.
- Stage 5D/5E used 8 training seeds, paired sign-flip p-values, practical
  return margin 0.5, Bonferroni alpha 0.0125 for primary channel tests and 0.025
  for later-agent/pre-registered D3 contrasts. Those constants belong to those
  historical protocols, not universal package defaults.
- Report exact counts, rate denominators, and both return and identification
  when relevant.
- Distinguish row-level vs seed-level inference. Stage 5C's n=16 row sign-flip
  gave p=0.00390625, while collapsing four translation cells gave p=0.25.
- Keep causal interventions (ablation, removal, destroy, scramble, permutation)
  and zero-shot probes explicit; do not retrain after seeing test results unless
  pre-registered.

## Stage 5E D3 evaluation warning

D3 demonstrates the difference between retained information and practical
recoverability:

| Experiment | Condition B identification | Mean returns (B vs A) | B−A / contrast status |
| --- | ---: | ---: | --- |
| decay_200 | 432/512 = 84.375% | 1.1823 vs 0.9301 | diff 0.2522 < 0.5 margin |
| decay_600 | 364/512 = 71.0938% | 0.9747 vs 0.9196 | diff 0.0552 < 0.5 margin |
| distant | 480/512 = 93.75% | 1.2827 vs 0.9339 | B−A diff 0.3488 < 0.5 margin |
| removal (distant weights) | 480/512 = 93.75% | 0.5899 | distant−removal B diff 0.6928068, p=0.00390625, margin met |

Identification rates and means were derived read-only from episode `.npz`
files; see `evidence/summaries/stage5e_derived_identification_rates.json`.
Do not present decay_200/600 as passing the practical return threshold, and do
not tune thresholds to reverse the result.

## Reproducibility checks

- Same seed/actions should produce identical observations/rewards and snapshot
  content (covered by tests).
- Backend choice should be bit-identical for unchanged math.
- Record Python/numpy/numba versions, backend SHA, config hash, and command.
- For clean-room validation use `scripts/clean_env_validate.sh`, which creates
  a temporary venv, installs the built wheel, runs tests/examples/import checks,
  and writes `clean_env_validation.json`.
