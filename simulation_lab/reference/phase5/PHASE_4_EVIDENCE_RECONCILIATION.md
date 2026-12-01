# Phase 4 Evidence Reconciliation — Phase 5

> **Final deliverable.** Authoritative top-level copy; working copy at
> `phase4_reconciliation/PHASE_4_EVIDENCE_RECONCILIATION.md`. The reported totals were
> re-confirmed independently from `phase4/manifests/run_index.csv` and the Phase 4 analysis CSVs:
> 153 runs, 61 arm groups, CLASS A/A-baseline/B = 147/3/3, acceptance 56 = 40 PASS / 2 FAIL /
> 10 INCONCLUSIVE / 4 NOT_TESTED, family verdicts 7 PASS / 5 CONDITIONAL_RESULT / 2 INCONCLUSIVE,
> determinism 50 BYTE_IDENTICAL / 11 SINGLE_RUN. No Phase 4 artifact was modified.

## 1. Objective

Independently verify the Phase 4 totals, acceptance counts, family verdicts, determinism and
provenance against raw artifacts, and identify any inconsistency between raw outputs, acceptance
records and reports. Original Phase 4 artifacts are not modified.

## 2. Scope

- `phase4/manifests/run_index.csv` (153 rows)
- 149 standard run directories + 4 F09/F10 fixture-suite directories
- 14 family specs, 14 family reports, consolidated report
- `phase4/analysis/{acceptance,determinism,family_verdicts,metrics_all,provenance}.csv`
- `phase4/baseline/BASELINE_MANIFEST.sha256` (19 files)
- Production contract and root `build.gradle`

## 3. Source and Configuration Provenance

| Item | Value |
|---|---|
| Phase 4 baseline manifest SHA-256 | `4b3e5be4085d8c827df968517787416d08e38a6ddd2c37f603b271690ac2b2a8` |
| Phase 4 contract hash | `2f1ce0ed…e58725`, 30 entries |
| Phase 4 parameter hash | `19c3e762…ec97` |
| Phase 5 reconciliation script | `phase5/phase4_reconciliation/reconcile_phase4.py`, SHA-256 `0eb0eeaf…0c31` |
| Independent checks | `phase5/phase4_reconciliation/reconciliation_checks.csv` (42 rows) |
| Independent summary | `phase5/phase4_reconciliation/reconciliation_summary.txt` |

## 4. Method

1. Parsed `run_index.csv` and recomputed run, arm, class and status totals.
2. For each of the 149 standard runs: checked directory completeness, `trajectory.csv` SHA-256,
   record count, config SHA-256, parameter snapshot hash, contract hash, and recomputed initial
   and schedule section hashes from the config file.
3. For the 4 F09/F10 fixture-suite rows: checked `run_info.properties`, comparison counts,
   fixture counts, refresh counts, zero failures, and deterministic tree hashes for both
   replicates.
4. Recomputed determinism groups from run hashes and compared with `determinism.csv`.
5. Counted acceptance verdicts and family verdicts; checked that family verdicts are consistent
   with their criterion counts.
6. Re-verified `provenance.csv`, record metrics, contract and `build.gradle`.
7. Verified the Phase 4 baseline manifest with `sha256sum -c`.
8. Spot-checked numerical claims in the consolidated report against raw trajectories.

## 5. Actual Execution Evidence

```
python3 simulation_lab/reference/phase5/phase4_reconciliation/reconcile_phase4.py
...
checks=42 passed=42 failed=0
```

Baseline manifest:

```
cd simulation_lab/reference/phase4/baseline
sha256sum -c BASELINE_MANIFEST.sha256
# 19/19 OK
```

Contract and root Gradle were unchanged at reconciliation time:
`2f1ce0ed…e58725` and `f7529a01…b9e50`.

## 6. Quantitative Results

### 6.1 Reported vs recomputed totals

| Quantity | Reported | Recomputed | Status |
|---|---:|---:|---|
| Experiment runs | 153 | 153 | match |
| Arm groups | 61 | 61 | match |
| CLASS A runs | 147 | 147 | match |
| CLASS A baseline runs | 3 | 3 | match |
| CLASS B runs | 3 | 3 | match |
| BYTE_IDENTICAL arm groups | 50 | 50 | match |
| SINGLE_RUN arm groups | 11 | 11 | match |
| Acceptance checks | 56 | 56 | match |
| PASS | 40 | 40 | match |
| FAIL | 2 | 2 | match |
| INCONCLUSIVE | 10 | 10 | match |
| NOT_TESTED | 4 | 4 | match |
| Family PASS | 7 | 7 | match |
| Family CONDITIONAL_RESULT | 5 | 5 | match |
| Family INCONCLUSIVE | 2 | 2 | match |

### 6.2 Artifact integrity

- 149 standard runs: all directories complete; all trajectory hashes match; all record counts
  match; all config hashes match; all parameter snapshots match the registry hash; all contract
  hashes match; all recomputed initial and schedule section hashes match.
- 4 fixture-suite runs: F09 `13 fixtures / 21 refreshes / 441 comparisons / 0 failures` in both
  replicates; F10 `16 fixtures / 631 comparisons / 0 failures` in both replicates. Both replicate
  trees are byte-identical and match the determinism registry hash.
- 153/153 provenance rows have `contract_ok`, `hashes_present`, `classB_has_override`,
  `classA_no_override`, `unique_run_id` set.
- `metrics_all.csv` record metrics match `run_index.csv` for every standard run.
- Root `build.gradle` and contract manifest unchanged.

### 6.3 Acceptance-to-verdict mapping

| Family | PASS | FAIL | INCONCLUSIVE | NOT_TESTED | Verdict |
|---|---:|---:|---:|---:|---|
| F01 | 4 | 0 | 1 | 1 | CONDITIONAL_RESULT |
| F02 | 4 | 0 | 0 | 0 | PASS |
| F03 | 4 | 0 | 0 | 0 | PASS |
| F04 | 3 | 1 | 1 | 0 | CONDITIONAL_RESULT |
| F05 | 3 | 0 | 0 | 1 | CONDITIONAL_RESULT |
| F06 | 3 | 0 | 0 | 0 | PASS |
| F07 | 5 | 0 | 0 | 0 | PASS |
| F08 | 4 | 0 | 0 | 0 | PASS |
| F09 | 2 | 0 | 0 | 1 | PASS (scoped) |
| F10 | 2 | 0 | 0 | 1 | PASS (scoped) |
| F11 | 2 | 0 | 2 | 0 | CONDITIONAL_RESULT |
| F12 | 2 | 0 | 2 | 0 | INCONCLUSIVE |
| F13 | 2 | 1 | 1 | 0 | CONDITIONAL_RESULT |
| F14 | 0 | 0 | 3 | 0 | INCONCLUSIVE |

The family verdicts are consistent with the criterion counts: no family is PASS with a FAIL or
INCONCLUSIVE criterion; every CONDITIONAL_RESULT has at least one non-PASS criterion; the two
INCONCLUSIVE families have no passing hypothesis criterion.

### 6.4 Numerical spot checks

| Claim | Report | Raw recomputation | Status |
|---|---|---|---|
| F01 canonical stability timer peak | `2.5 s` | `2.5 s` (max over records) | match |
| F01 smallest loss-bearing impulse | `0.06117` | `0.0611719592064` | match |
| F01 clustered − spread loss | `1.3242` | `1.3242293080966165` | match |
| F01 recenter rate fit | `1.157407e-05` | `1.1574208e-05` | match within fit tolerance |
| F02 activation half-life | `10.37 s` | `10.370177 s` | match |
| F03 memory half-life | `451.0 s` | `451.024 s` | match |
| F04 growth peak / steady / overshoot | `0.008608 / 0.005639 / 0.002969` | same | match |
| F04 erosion half-life | `1444 s` | `1443.96998 s` | match |
| F08 local tension residual | `9.71e-17` | `9.71445e-17` | match |
| F12 dwell | `4.5 s` | `4.5 s` | match |
| F12 residual D over ramp | `0.3241` | `0.324097` | match |
| F14 numeric trajectory columns | identical | 0 differing numeric cells across 1089 × 75 records | match |

## 7. Acceptance Criteria

- Every reported total must be recomputable exactly from raw artifacts.
- Every standard run must have an intact trajectory, config, parameters and contract hash.
- Every record count must match the trajectory.
- Every initial and schedule section hash must recompute from the config.
- Every determinism group must have consistent replicate hashes.
- Every family verdict must be consistent with its acceptance rows.
- Fixture-suite rows must be validated by their own comparison/fixture counts.
- The baseline manifest must verify 19/19.
- No Phase 4 artifact may be modified.

All 42 independent checks passed.

## 8. Findings

### 8.1 Totals are reliable

All 14 reported totals recompute exactly. All 149 standard runs pass artifact and hash checks.
All 4 fixture-suite rows pass their own summary checks. The historical counts are not
overstated.

### 8.2 Inconsistency 1 — F04 spatial range is misstated

`F04_REPORT.md` and the consolidated report state that canonical-arm depth "ranges from
`0.20000` to `0.18899` with a final mean of `0.19210`". The raw final-step values are:

- minimum `0.18898684032558685`
- maximum `0.1934736218554776`
- mean `0.19210278448158183`

`0.20000` is the uniform initial depth, not a final spatial value. The correct final spatial
range is `0.188987–0.193474`. The qualitative conclusion (spatially non-uniform, confounded with
the mining footprint) is unchanged, but the quoted range conflates initial and final states.
This Phase 5 report corrects the interpretation; the Phase 4 file is not edited.

### 8.3 Inconsistency 2 — F09/F10 are not standard trajectory runs

The consolidated report says "each run preserves … raw trajectory". F09 and F10 are
fixture-suite runs: they contain per-fixture CSVs and `run_info.properties`, not
`trajectory.csv` or `parameters.txt`. Their `run_index.csv` `records` field means 441
comparisons (F09) and 16 fixtures (F10), not trajectory rows. Their provenance uses a fixture
hash in place of separate initial/schedule hashes, as the report's caveat states. The artifact
integrity result is still positive, but the registry semantics differ and must not be treated as
trajectory runs.

### 8.4 Inconsistency 3 — F09/F10 PASS is scope-limited

Both families have one `NOT_TESTED` criterion (world diagnostics for F09; block mutation/path
wear for F10) yet receive PASS. This is defensible only because both reports explicitly scope
the PASS to headless aggregation/decision layers and leave CLASS D excluded. It must not be
cited as a world-level PASS.

### 8.5 Inconsistency 4 — ambiguous provenance flag name

`classA_no_override=153/153` counts CLASS_B rows too. The override separation itself is correct
(only CLASS_B rows carry overrides), but the flag name is misleading. Phase 5 treats it as
"non-CLASS_B rows have no override" and also checks CLASS_B rows do have one.

### 8.6 Inconsistency 5 — F13 "accepted" D half-life is horizon-dependent

The consolidated report uses `2064.5 s` as the accepted D half-life and computes the canonical
horizon ratio from it. Raw F13 fits are:

- canonical 100 s arm: `9535.9 s`
- long 1200 s zero-input arm: `2064.5 s`
- long 1200 s input arm: `2688.2 s`

`2064.5 s` is a long-arm estimate, not a converged physical constant. The conclusion that the
horizon is too short is unchanged and is actually strengthened by the dispersion.

### 8.7 Inconsistency 6 — F01 gate arm reached 23.75 s, not 2.5 s

The consolidated report says the canonical timer peaks at `2.5 s`. The dedicated
`F01_stable_gate` arm reaches `23.75 s`, still only `19.8%` of the `120 s` qualification gate.
The conclusion (gate never qualifies) is unchanged; the report should distinguish the canonical
arm from the deliberate gate arm.

### 8.8 No numerical, implementation or provenance failure

The reconciliation found no altered hash, missing artifact, record-count mismatch, override leak,
duplicate run ID or inconsistent family/acceptance relation. The Phase 4 failures (F04 growth,
F13 M/D monotonicity) are genuine result-level failures, not computational defects.

## 9. Limitations

- Reconciliation checks structure, hashes and counts; it does not re-run the Phase 4 experiments.
- Numerical spot checks cover representative claims, not every metric row.
- F09/F10 fixture suites have a different artifact schema and cannot be validated with the
  standard trajectory checks.
- The reconciliation relies on the Phase 4 analysis CSVs for acceptance and verdict text; it
  verifies their internal consistency but not the underlying analysis code line by line.
- The `generated.at.utc` metadata timestamp prevents byte-identical metadata across replicates;
  determinism is claimed for trajectories/trees, which were checked.

## 10. Verdict

**CONDITIONAL_RESULT — the Phase 4 totals and provenance are reliable; several interpreted
claims require correction or scope qualification.**

The 153/61/147/3/3/50/11/56/40/2/10/4 and 7/5/2 totals are independently confirmed. The
historical evidence record is sound at the artifact level. The F04 range wording, the F09/F10
trajectory semantics and the scope of their PASS verdicts, and the F13 half-life selection must
be read with the corrections in this report. No Phase 4 artifact was modified.

## 11. Outstanding Dependencies

- Phase 5 targeted reports must cite the corrected F04 range and the scoped F09/F10 verdicts.
- Cross-family coherence must treat F13 half-lives as horizon-dependent.
- Any future claim about F09/F10 world behavior remains BLOCKED/CLASS D.
