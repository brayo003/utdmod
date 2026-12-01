# UTD-MARL Execution Checklist

**Created**: 2026-12-01
**Git Commit**: 6a99775

## Execution Phases

### Phase A — Learning Validation
- [x] Inspect custom trainer algorithm
- [x] Run learnable control task
- [x] Verify policy parameters change during training
- [x] Verify reward influences updates
- [x] Verify training/evaluation separation
- [x] Verify multiple seeds work
- [x] Verify checkpoint save/restore
- [x] Record results in `MARL_LEARNING_VALIDATION.md`
- [x] Record results in `run/marl_revised/learning_validation/`

**Status**: ✅ COMPLETE

---

### Phase B — E1 Independent Baseline

- [x] E1 already validated in post-experiment audit
- [ ] Rerun E1 only if defect found
- [ ] Use identical initial conditions
- [ ] Record: return, resources, degradation, recovery, survival, episode length
- [ ] Output: `run/marl_revised/E1/`
- [ ] Update E1 validity in `MARL_POST_EXPERIMENT_AUDIT.md`

**Status**: ✅ COMPLETE (validated previously, no rerun needed)

### Phase C — E2 Genuine Cooperation

- [ ] Design division-of-labour mechanism
- [ ] Implement Agent 0 harvests first 250 steps, Agent 1 rests, then swap
- [ ] Compare vs: Random, Scripted Harvest, Identical policy
- [ ] Output: `run/marl_revised/E2/`
- [ ] Create: `E2_COOPERATION_REPORT.md`

**Status**: ⏳ PENDING

### Phase D — E3 Genuine Competition

- [ ] Design zero-sum resource competition
- [ ] Compare vs: Independent, Shared-resource competitive
- [ ] Measurements: individual/collective returns, resource acquisition, interference, degradation
- [ ] Output: `run/marl_revised/E3/`
- [ ] Create: `E3_COMPETITION_REPORT.md`

**Status**: ⏳ PENDING

### Phase E — E4 Stigmergic Coordination

- [ ] Design Conditions A (no persistence), B (persistent), C (conventional shared-state)
- [ ] Implement controlled stigmergy test
- [ ] Verify causal sequence: A modifies → persists → B encounters → B changes behaviour
- [ ] Critical: distinguish from current resource availability and degradation
- [ ] Output: `run/marl_revised/E4/`
- [ ] Create: `E4_STIGMERGY_REPORT.md`

**Status**: ⏳ PENDING

### Phase F — Statistical Analysis

- [ ] Report means ± std across seeds
- [ ] Report individual seed outcomes
- [ ] Calculate confidence intervals
- [ ] Report effect sizes
- [ ] Distinguish statistical vs practical significance
- [ ] Document failed/unstable runs
- [ ] Output: `MARL_STATISTICAL_ANALYSIS.md`

**Status**: ⏳ PENDING

### Phase G — Final Reports

- [ ] `MARL_FINAL_RESEARCH_REPORT.md`
- [ ] `MARL_RESEARCH_VERDICT.md`
- [ ] `MARL_FINAL_RESEARCH_REPORT.md`
- [ ] `MARL_EXECUTION_CHECKLIST.md` (update)

**Status**: ⏳ PENDING

---

### Phase Completion Gates

**Phase A complete**: Learning demonstrated via controlled task
**Phase B complete**: E1 validated; E2 design ready
**Phase C complete**: E2 executed and analysed
**Phase D complete**: E3 executed and analysed
**Phase E complete**: E4 executed and analysed
**Phase F complete**: Statistical analysis complete
**Phase G complete**: Final reports and verdicts

**Overall**: Begin Phase C — E3 Competition.

---

## Defects Blocking Progress

| Defect | Status | Resolution |
|--------|--------|------------|
| Reward function penalizes degradation (works against stigmergy) | ✅ Documented | Note in E4 report; will address in design revision |
| Simple policy doesn't implement genuine inter-agent influence | ✅ Documented | Use division of labour for E2; zero-sum competition for E3; fix reward for E4 |
| Ray RLlib incompatibility | ✅ Documented | Using custom training loop; validated in `MARL_LEARNING_VALIDATION.md` |

---

## Experiment Run Directory Structure

```
run/marl_revised/
├── E1/             # Independent baseline
├── E2/             # Cooperation (division of labour)
├── E3/             # Competition (zero-sum resource)
├── E4/             # Stigmergy (controlled conditions)
└── learning_validation/
    └── results/
```

---

## Execution Tracker

This checklist tracks progress. Do not rewrite it after creation unless a new defect necessitates updating the status column.

---

## Completed Phases Documentation

- `MARL_POST_EXPERIMENT_AUDIT.md` — E1–E4 audit
- `MARL_LEARNING_VALIDATION.md` — Learning system validation
- `MARL_EXPERIMENT_DESIGN_REVISION.md` — Revised experiment designs
- `MARL_EXECUTION_CHECKLIST.md` — Execution tracker
- `E1_VALIDITY_REPORT.md` — E1 validity analysis
- `run/marl_revised/learning_validation/` — Learning validation results