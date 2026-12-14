# Phase 12A execution

This directory contains the Phase 12A characterization, fixed-policy benchmark, and
PPO-readiness audit for the comparative-stigmergy backends. It imports the validated
`comparative_stigmergy` implementation read-only; it does not modify production UTD
physics, rewards, regeneration, coefficients, frozen sources, or adapters.

Run order (from this directory):

```bash
python stage1_characterization.py
python stage2_fixed_policy.py
python stage3_ppo_readiness.py
python make_evidence_manifest.py
```

Artifacts:

- `results/stage1/` — headline JSON, per-scenario raw records, config/run manifests, failure log.
- `results/stage2/` — aggregates, per-run episode JSON, attribution rows, failure log.
- `results/stage3/` — PPO-readiness checks/matrix/blockers and checkpoint probes. No training.
- `reports/` — Stage 1/2/3 reports and the consolidated Phase 12A report.
- `plots/` — reproducible figures for Stages 1 and 2.
- `logs/` — execution and test logs.
- `PHASE12A_EVIDENCE_MANIFEST.{json,md}` — relative paths, sizes and SHA-256 hashes.

Tier 1 (common: A1/A2/B/C/D, neutral regeneration, common reward) and Tier 2
(UTD-native C only) are kept separate and are never pooled or ranked together.
