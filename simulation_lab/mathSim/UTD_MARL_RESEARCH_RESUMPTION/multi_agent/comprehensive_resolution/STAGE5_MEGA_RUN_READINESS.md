# Stage 5 Mega-Run Readiness

**Workstream:** `simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/multi_agent/comprehensive_resolution/`
**Pilot version:** `stage5_pilot_v2.1`
**Decision:** **NOT READY - do not authorize a Stage 5 mega-run.**

## 1. Readiness checklist

| Requirement for mega-run authorization | Status | Evidence |
|---|---|---|
| Original Stage 5 evidence preserved and independently reconstructed | PASS | `STAGE5_DIAGNOSTIC_RESULTS.md`; 1,024 raw episodes reconstructed; original report/manifest hashes unchanged |
| Root causes diagnosed (not audit-only) | PASS | `STAGE5_FAILURE_DIAGNOSIS.md`; confirmed reward and normalization defects; four investigations A-D |
| Corrective implementation versioned and tested | PASS | `stage5_pilot_v2.1`; `scripts/stage5_pilot_v2_tests.py`; `STAGE5_PILOT_STATISTICS.json` |
| Observation contains target-relevant information | PASS (for raw UTD/scalar) | Raw UTD A gradient sign 100%, scalar P 97.46% across 8,184 cells |
| Corrected preprocessing preserves information | PASS (diagnostic) | Log transform preserves gradient sign; original normalizer collapsed to ~33% |
| Policy uses UTD information for target-directed movement | **NOT ESTABLISHED / FAIL** | Pilot 3 matched run: see final table; UTD_RAW did not meet discovery/harvest/control-separation criteria |
| Target discovery/arrival reproducible across independent runs | **FAIL** | See `STAGE5_PILOT_STATISTICS.json` final seed breakdown |
| Actual harvest at target | **FAIL for UTD_RAW** | See final validation table |
| Meaningful UTD advantage over SCALAR/BLIND/SCRAMBLED/SCRAMBLED_RANDOM | **NOT ESTABLISHED** | UTD_RAW did not outperform controls under matched budget |
| No unresolved implementation defects | **NOT YET** | Policy-utilization/credit-assignment bottleneck for UTD-specific learning remains; sparse target-only reward fails without shaping; shaping is a pilot intervention not yet frozen as confirmatory protocol |
| Frozen configuration and evaluation protocol on data not used for tuning | **NOT YET** | Pilot used dev C1-C8 and held-out C1v-C8v, but a confirmatory protocol with pre-registered target-specific threshold has not been frozen after the UTD policy-utilization failure |
| Improvements survive evaluation on data not used for tuning | **NOT YET** | PRIVILEGED and partial 48-episode SCALAR show learning capability, but UTD_RAW does not show reproducible held-out target exploitation |

## 2. Why the mega-run is not authorized

The corrective pilots succeeded in isolating and removing two original defects:

1. Target-only harvest reward removes the off-target harvesting local optimum (Pilot 1: in-place harvest objective 88.0 -> 8.0).
2. Frozen log preprocessing restores the local spatial gradient that the original per-block normalizer destroyed (Investigation A; Pilot 1 scripted SCALAR/UTD gradient navigation).

They also confirmed that the PPO path can learn target-directed movement when target information is explicit and dense shaping is present (PRIVILEGED in Pilot 2), and SCALAR shows partial target-directed harvesting with a doubled 48-episode budget. However, under the matched 24-episode pilot budget on held-out validation configs, **UTD_RAW does not reproducibly discover the target, does not earn harvest at the target, and does not show a meaningful advantage over scalar/blind/scrambled controls**. Running a full Stage 5 mega-run now would spend large compute on a configuration whose behavioral chain has not been demonstrated.


### Matched final pilot validation evidence (3 seeds x 8 held-out configs, 24 training episodes)

| Condition | Seeds | Validation objective | Harvest credited | Recovery | Discovery rate | Discovered configs (of 8) | At-target steps | Harvest-at-target steps | Harvest-at-target reward | Toward | Away | Toward fraction |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| UTD_RAW | 3 | 7.81 | 0.01 | 0.00 | 0.000 | 0.00 | 0.42 | 0.08 | 0.01 | 115.50 | 117.46 | 0.664 |
| SCALAR | 3 | 8.25 | 0.00 | 0.78 | 0.000 | 0.00 | 0.08 | 0.00 | 0.00 | 100.88 | 106.17 | 0.215 |
| BLIND | 3 | 11.28 | 3.23 | 0.00 | 0.000 | 0.00 | 33.17 | 33.08 | 3.23 | 17.42 | 16.79 | 0.170 |
| SCRAMBLED | 3 | 8.00 | 0.00 | 0.00 | 0.000 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.000 |
| SCRAMBLED_RANDOM | 3 | 7.35 | 0.00 | 0.14 | 0.083 | 0.67 | 0.58 | 0.00 | 0.00 | 273.46 | 281.29 | 0.493 |
| PRIVILEGED | 3 | 34.02 | 0.00 | 25.71 | 0.208 | 1.67 | 99.71 | 0.00 | 0.00 | 318.58 | 315.50 | 0.502 |

### Per-seed evidence

| Condition | Seed | Obj | Harvest credited | Discoveries | At-target steps | Harvest-at-target reward | Toward | Away | Toward fraction |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| UTD_RAW | 952001 | 7.79 | 0.00 | 0/8 | 0.50 | 0.00 | 162.25 | 164.25 | 0.497 |
| UTD_RAW | 952002 | 7.62 | 0.03 | 0/8 | 0.75 | 0.03 | 184.12 | 188.12 | 0.495 |
| UTD_RAW | 952003 | 8.01 | 0.00 | 0/8 | 0.00 | 0.00 | 0.12 | 0.00 | 1.000 |
| SCALAR | 952001 | 7.69 | 0.00 | 0/8 | 0.25 | 0.00 | 300.12 | 304.12 | 0.497 |
| SCALAR | 952002 | 10.25 | 0.00 | 0/8 | 0.00 | 0.00 | 0.00 | 0.00 | 0.000 |
| SCALAR | 952003 | 6.81 | 0.00 | 0/8 | 0.00 | 0.00 | 2.50 | 14.38 | 0.148 |
| BLIND | 952001 | 8.00 | 0.00 | 0/8 | 0.00 | 0.00 | 0.00 | 0.00 | 0.000 |
| BLIND | 952002 | 17.86 | 9.68 | 0/8 | 99.50 | 9.68 | 52.25 | 50.38 | 0.509 |
| BLIND | 952003 | 8.00 | 0.00 | 0/8 | 0.00 | 0.00 | 0.00 | 0.00 | 0.000 |
| SCRAMBLED | 952001 | 8.00 | 0.00 | 0/8 | 0.00 | 0.00 | 0.00 | 0.00 | 0.000 |
| SCRAMBLED | 952002 | 8.00 | 0.00 | 0/8 | 0.00 | 0.00 | 0.00 | 0.00 | 0.000 |
| SCRAMBLED | 952003 | 8.00 | 0.00 | 0/8 | 0.00 | 0.00 | 0.00 | 0.00 | 0.000 |
| SCRAMBLED_RANDOM | 952001 | 7.10 | 0.00 | 0/8 | 0.25 | 0.00 | 241.75 | 250.75 | 0.491 |
| SCRAMBLED_RANDOM | 952002 | 6.86 | 0.00 | 0/8 | 0.12 | 0.00 | 370.38 | 381.75 | 0.492 |
| SCRAMBLED_RANDOM | 952003 | 8.09 | 0.00 | 2/8 | 1.38 | 0.00 | 208.25 | 211.38 | 0.496 |
| PRIVILEGED | 952001 | 35.93 | 0.00 | 2/8 | 99.75 | 0.00 | 402.12 | 397.88 | 0.503 |
| PRIVILEGED | 952002 | 32.26 | 0.00 | 2/8 | 99.88 | 0.00 | 401.75 | 398.25 | 0.502 |
| PRIVILEGED | 952003 | 33.87 | 0.00 | 1/8 | 99.50 | 0.00 | 151.88 | 150.38 | 0.502 |

Pilot gate result: **NOT_READY** - UTD_RAW does not satisfy reproducible target discovery, harvest-at-target, target-directed movement, and control-separation criteria under matched 24-episode budget.


## 3. Remaining blockers

1. **UTD policy-utilization bottleneck.** Raw UTD observations contain exact local target direction, and corrected log preprocessing preserves it, yet PPO does not convert that information into target-directed movement/harvest at the matched budget. This is now the central scientific/engineering blocker.
2. **Credit assignment and exploration.** Target-only harvest reward is too sparse for 24-episode PPO; potential-based target-distance shaping enables learning for PRIVILEGED but is not sufficient for UTD_RAW. The shaping intervention (V2-I3) needs to be frozen and tested as part of a pre-registered confirmatory protocol, not silently adopted.
3. **No reproducible UTD advantage.** UTD_RAW must exceed SCALAR, BLIND, SCRAMBLED, and SCRAMBLED_RANDOM on target discovery, harvest-at-target, and target-directed movement on held-out configurations across independent seeds.
4. **Confirmatory threshold and protocol.** A new target-specific threshold and evaluation protocol must be pre-registered before confirmatory evaluation; original Gate C must not be silently rewritten. The pilot criterion in `STAGE5_PILOT_EXECUTION_REPORT.md` is a proposal, not a passed gate.
5. **Control validity.** Fixed SCRAMBLED is a relabeling control (unpermuting recovers UTD information). Future confirmatory work must include per-decision random spatial permutation and/or temporal shuffle controls where relevant, with matched budgets.
6. **No leakage/privilege shortcut.** PRIVILEGED is a diagnostic upper bound only; it must never be used as the learned receiver input or as evidence that UTD is being used.

## 4. Recommended next steps (before any mega-run)

1. Diagnose UTD policy utilization under corrected preprocessing and shaping: test whether a policy can learn the local-gradient mapping with the same PPO infrastructure and matched budget (e.g. controlled architecture/representation/learning-budget study without privileged inputs, evaluated on held-out configs). Do not assume "more training" is the answer; isolate whether the bottleneck is observation representation, credit assignment, optimization, or exploration.
2. Only after target-directed UTD behavior is reproducible across seeds, freeze a confirmatory protocol with a pre-registered target-specific threshold, held-out validation data, and matched SCALAR/BLIND/SCRAMBLED_RANDOM controls (and temporal shuffle where relevant).
3. Re-run Pilot 3-style matched confirmatory evaluation; authorize a mega-run only if UTD_RAW satisfies the frozen behavioral-chain and control-separation criteria with no unresolved implementation defects.
4. Keep all original Stage 3/4/5 evidence, Stage 4 oracle, Stage 5 harvest oracle/calibration, substrate equations, and protected artifacts unchanged.

## 5. Bottom line

**NOT READY.** The diagnosis and corrective pilots are complete and versioned; the original Stage 5 failure is understood and two confirmed defects are corrected, but the learned UTD receiver has not yet demonstrated reproducible target-directed navigation and target harvest on held-out data with meaningful UTD advantage over controls. A Stage 5 mega-run is not authorized.
