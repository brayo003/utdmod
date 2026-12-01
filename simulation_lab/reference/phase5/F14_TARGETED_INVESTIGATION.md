# F14 — Active-parameter sensitivity and interaction

**Phase 5 targeted family report.** Resolves the Phase 4 concern that `v2ActivationDecay` is
dynamically inert and that only one parameter factor was declared. Production defaults, equations
and the frozen contract were not modified; the non-default values are declared CLASS B overrides.

## 1. Objective

The Phase 5 questions are:

> Do dynamically active production parameters produce reproducible, sign-consistent responses? Is
> there a measurable interaction between memory formation and memory decay? Is the CLASS A /
> CLASS B separation actually enforced?

The factors are declared only after a source read path is identified. A factor that is stored and
hashed but never read is excluded rather than tested.

## 2. Scope

- Family `F14_parameter_sensitivity`; thirteen arms, twenty-five runs:
  - three `CLASS_A_BASELINE` arms × 3 reps = 9 runs;
  - three factors × low/high × 2 reps = 12 CLASS B runs;
  - four 2×2 factorial arms × 1 rep = 4 CLASS B runs.
- 1×1 grids; the question is parameter response, not spatial.
- **Out of scope:** production-default behaviour of the CLASS B arms (they are overrides), region
  lifecycle, paths, actuators, live events, save-file I/O, world mutation.

## 3. Source and Configuration Provenance

| Item | Value |
|---|---|
| Repository / branch / HEAD | `/home/lenovo/Git/new_world` / `main` / `6a997755b235f5bd84590bc8d583b8cd8560973e` |
| Contract | `2f1ce0ed639a0d921ca08792f447d4d7e5c3bc83ac5ce9d611c096ada5e58725` (30 entries) |
| Default parameter hash | `19c3e762c6807329891f37787b27dba0ca225f9fa139fe23f0073c575036ec97` |
| Runner / class | `phase5-runner-v1`; `CLASS_A_BASELINE` and `CLASS_B` |
| Configs / runs / analysis | `phase5/configs/F14/`, `phase5/runs/F14/`, `phase5/analysis/F14/` |
| Drift check | `NO DRIFT` (84/84 trajectories re-hashed) |

Source read paths:

| Factor | Production read site | Predicted response |
|---|---|---|
| `memoryFormationGain` | `FieldDerivative.computeMemoryFormation` (line 242) | higher → higher M |
| `memoryDecayRate` | `FieldDerivative.computeMemoryDecayRate` (line 247) | higher → lower M |
| `v3FieldDepthDecay` | `FieldDerivative` depth decay (line 156) | higher → lower D |
| `v2ActivationDecay` | **no read** (declared, defaulted, copied, assigned only) | excluded |

## 4. Method

- `F14_baseline_memform`: `CLASS_A_BASELINE`, 1×1, `0.3,0,0.1,0,0.5`, `CUSTOM 0.039` every 5
  ticks, 4 800 ticks (240 s), 3 reps.
- `F14_memFormationGain_low/high`: `CLASS_B` `memoryFormationGain=0.01` / `0.03`, same schedule,
  2 reps each.
- `F14_baseline_memdecay`: `CLASS_A_BASELINE`, `0,0.8,0.1,0,0.5`, zero input, 24 000 ticks
  (1 200 s), 3 reps.
- `F14_memoryDecayRate_low/high`: `CLASS_B` `memoryDecayRate=0.0001` / `0.0004`, zero input, 2 reps.
- `F14_baseline_depthdecay`: `CLASS_A_BASELINE`, `0,0,0.8,0,0.5`, zero input, 24 000 ticks, 3 reps.
- `F14_v3FieldDepthDecay_low/high`: `CLASS_B` `v3FieldDepthDecay=0.00001` / `0.00004`, zero input,
  2 reps.
- `F14_fact_lo_lo/lo_hi/hi_lo/hi_hi`: `CLASS_B` formation × decay 2×2, formation schedule, 1 rep.

Criteria: F14-1 source read path; F14-2 `|high−low| > 1e-6` and correct sign; F14-3 baseline
between low/high; F14-4 byte-identical replicates; F14-5 interaction
`I = (hi_hi − hi_lo) − (lo_hi − lo_lo)`; F14-6 CLASS separation; F14-7 no inert factor.

## 5. Actual Execution Evidence

All twenty-five runs returned code 0 and passed the internal contract check. Every multi-replicate
arm is byte-identical.

## 6. Quantitative Results

### 6.1 One-factor responses

| Factor | Observable | Baseline | Low | High | `|high−low|` | Sign |
|---|---|---:|---:|---:|---:|---|
| `memoryFormationGain` | final M at 240 s | 0.687311 | 0.356940 | 0.964510 | `6.076e-01` | increase (predicted) |
| `memoryDecayRate` | final M at 1 200 s zero input | 0.144915 | 0.348857 | 0.024188 | `3.247e-01` | decrease (predicted) |
| `v3FieldDepthDecay` | final D at 1 200 s zero input | 0.449698 | 0.471813 | 0.408530 | `6.328e-02` | decrease (predicted) |

Every baseline lies between its low and high response. The responses span a factor of 2.7
(formation), 14.4 (decay) and 1.15 (depth decay), so the depth-decay contrast is the weakest.

### 6.2 Interaction

| Cell | final M |
|---|---:|
| `lo_lo` (f=0.01, d=0.0001) | 0.379296 |
| `lo_hi` (f=0.01, d=0.0004) | 0.317235 |
| `hi_lo` (f=0.03, d=0.0001) | 1.012105 |
| `hi_hi` (f=0.03, d=0.0004) | 0.876546 |

`I = (0.876546 − 1.012105) − (0.317235 − 0.379296) = −7.349767e-02`, classified non-additive.

### 6.3 Class separation

| Arm | Parameter hash | Override | Default? |
|---|---|---|---|
| `F14_baseline_memform` | `19c3e762…ec97` | none | yes |
| `F14_memFormationGain_low` | `671c731c…4071` | `memoryFormationGain=0.01` | no |
| `F14_memFormationGain_high` | `b090ae4a…4534` | `memoryFormationGain=0.03` | no |

All CLASS B runs carry a recorded override and a distinct parameter hash; all CLASS_A_BASELINE
runs carry the default hash and no override.

### 6.4 Acceptance criteria (literal)

| # | Pre-registered criterion | Observed | Verdict |
|---|---|---|---|
| F14-1 | Each factor read by an executed derivative | source read confirmed for the three factors; **cited `FACTOR_READ_SITES.md` does not exist** | **PASS** (documentation defect) |
| F14-2 | `|high−low| > 1e-6` and correct sign | three factors, all correct | **PASS** |
| F14-3 | Baseline lies between low and high | three factors | **PASS** |
| F14-4 | Multi-replicate arms byte-identical | 9/9 multi-rep arms | **PASS** |
| F14-5 | Formation × decay interaction | `I = −7.35e-02` (non-additive) | **PASS** |
| F14-6 | Baseline default/no override; CLASS B distinct/override | confirmed | **PASS** |
| F14-7 | No declared factor inert | all three declared factors respond | **PASS** |

## 7. Findings

1. **Three dynamically active factors respond with the predicted signs.** `memoryFormationGain`,
   `memoryDecayRate` and `v3FieldDepthDecay` all produce contrasts far above `1e-6`, and the
   baseline lies between the low and high responses.
2. **`v2ActivationDecay` is inert and correctly excluded.** A source search finds only declaration
   (`ParameterSet.java:35`), default assignment (`:214`), copy (`:307`) and config assignment
   (`:433`); no derivative or integration method reads it. It is stored and hashed but has no
   dynamic effect.
3. **The formation × decay interaction is non-additive.** `I = −7.35e-02`: the decay effect is
   smaller when formation is high, consistent with the memory pool being refilled faster than it
   decays.
4. **CLASS separation is real.** Baseline arms use the default hash and no override; CLASS B arms
   use distinct hashes and a recorded override string. The override session restores the runtime
   hash (independently verified).
5. **F14-1 has a documentation defect.** The check cites `FACTOR_READ_SITES.md`, which does not
   exist in the Phase 5 tree. The source read paths were confirmed directly in
   `FieldDerivative.java` for this report, so the finding stands, but the cited evidence file is
   missing and must be created or the citation corrected.
6. **The CLASS B responses are override behaviour, not production-default behaviour.** The
   baseline arms represent production defaults; the low/high arms represent declared deviations.
   No report may cite the CLASS B values as default gameplay.

## 8. Limitations

- 1×1 grids; no spatial dependency.
- The formation arm is 240 s; the decay/depth arms are 1 200 s. The observables are final values,
  not full response curves.
- Only three active factors were tested; the parameter registry has many more.
- The 2×2 factorial arms are single-replicate diagnostics; the interaction is not a confidence
  interval.
- The depth-decay contrast is the weakest (`6.3e-02`); a smaller override would not be separable
  from numerical noise.
- `FACTOR_READ_SITES.md` is missing; the read-path evidence is reproduced here from source.

## 9. Verdict

**SUPPORTED for the three declared active factors.**

- **Response and sign:** SUPPORTED.
- **Baseline ordering:** SUPPORTED.
- **Reproducibility:** SUPPORTED.
- **Interaction:** SUPPORTED (non-additive, `−7.35e-02`).
- **Class separation:** SUPPORTED.
- **`v2ActivationDecay`:** excluded as dynamically inert; this is a design exclusion, not a
  failed test.
- **Documentation:** PARTIAL — `FACTOR_READ_SITES.md` is missing.

The Phase 4 `INCONCLUSIVE` on F14 is resolved for the three active factors. The inert parameter
remains inert and must not be described as dynamically active.

## 10. Outstanding Dependencies

- Create or correct `FACTOR_READ_SITES.md`, or replace the citation with the source lines used here.
- A response-curve sweep (not only final values) would characterise the factors more fully.
- A multi-replicate factorial (≥ 3 reps) would put an interval on the interaction.
- Any claim about production-default sensitivity must use the baseline arms only.
