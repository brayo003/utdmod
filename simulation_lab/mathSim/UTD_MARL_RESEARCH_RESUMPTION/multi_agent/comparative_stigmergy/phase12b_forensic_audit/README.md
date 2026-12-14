# Phase 12B — Forensic Audit, Sensitivity Validation, and PPO Repair

Isolated workspace for the Phase 12B investigation of the Phase 12A identical Tier‑1 rewards.
**Nothing here modifies Phase 12A, production physics, rewards, regeneration, coefficients, or historical results.**

## Read first
- `PHASE12B_FINAL_RESEARCH_REPORT.md` — consolidated conclusions and answers.
- `PHASE12B_FORENSIC_AUDIT_REPORT.md` — Stage‑A forensic audit.
- `PHASE12B_FORENSIC_AUDIT.json` — machine‑readable synthesis.

## Reports
`OBSERVATION_PIPELINE_AUDIT.md`, `REWARD_PIPELINE_AUDIT.md`, `POLICY_SENSITIVITY_REPORT.md`,
`COUNTERFACTUAL_VALIDATION_REPORT.md`, `PPO_INFRASTRUCTURE_REPAIR_REPORT.md`.

## Layout
- `scripts/` — reproducible audit scripts (`p12b_common.py`, `stage_a_forensic.py`, `stage_b_sensitivity.py`, `stage_d_ppo_repair_test.py`, `synthesize.py`, `make_manifest.py`).
- `results/` — machine‑readable diagnostics per stage + synthesis.
- `logs/` — execution logs and the consolidated test log.
- `ppo_repair/ppo_architecture_repaired.py` — isolated corrected PPO module (original untouched).
- `PHASE12B_EVIDENCE_MANIFEST.json` / `.md` — SHA‑256 manifest + Phase 12A integrity check.

## Reproduce
```
python scripts/stage_a_forensic.py
python scripts/stage_b_sensitivity.py
python scripts/stage_d_ppo_repair_test.py
python scripts/synthesize.py
python scripts/make_manifest.py
```

## Headline
The identical rewards are real and reproduced exactly at every timestep, but arise from
**policy insensitivity + Tier‑1 design limitation** (and a B‑specific `T+−T−` signal‑collapse),
**not** from a reward, observation, or substrate‑integration defect. The null result is valid only
for these fixed policies/task and does **not** establish substrate equivalence. Both PPO blockers
are repaired and verified with no training.
