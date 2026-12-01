# Phase E Delta Accounting

## Files touched by Phase E

| File | Status | Role |
|------|--------|------|
| `src/main/java/com/utdmod/api/SubstrateEvent.java` | modified | D1: drop `burstMagnitude`/`MAX_BURST` |
| `src/main/java/com/utdmod/api/SubstrateEventValidator.java` | modified | D1 + D5/D6 reject reasons |
| `src/main/java/com/utdmod/api/SubstrateEventSink.java` | modified | D5 dimension check, D6 thread check |
| `src/main/java/com/utdmod/api/UTDEnvironmentApi.java` | modified | D3 `UNINITIALIZED`, D4 targeted lookup, D6 thread check, D7 `clearListeners()` |
| `src/main/java/com/utdmod/UTDMod.java` | modified | D7 wiring into `SERVER_STOPPING` |
| `src/main/java/com/utdmod/core/RegionManager.java` | modified | D2 publish-before-notify |
| `simulation_lab/reference/java/com/utdmod/reference/event/EventPathwayVerifier.java` | modified | D1: track 8-argument `SubstrateEvent` (not contract-pinned) |
| `src/test/java/com/utdmod/tension/MultiAspectApiTest.java` | modified | D1: 8-argument construction |
| `src/test/java/com/utdmod/ecology/RegionHistoryCounterTest.java` | modified | D4 targeted/defensive lookup test |
| `src/test/java/com/utdmod/api/SubstrateEventContractTest.java` | added | D1 regression tests |
| `src/test/java/com/utdmod/api/ApiBoundaryRegressionTest.java` | added | D2/D3/D5/D6/D7 regression tests |
| `docs/release/API_AND_INTEGRATION.md` | modified | public API doc sync |
| `analysis/PHASE_E_API_DEFECT_REMEDIATION/` | added | this evidence package |

No other production or test source file was modified by Phase E.

## Unchanged prior-phase sources

- `analysis/PHASE_A2_INTEGRATION_EPOCH/POST_A2_SOURCE_HASHES.sha256` — **10/10 OK** after Phase E.
  Phase E's D1/D3–D7 edits do not touch any A2-pinned source.
- `analysis/PHASE_A4_BOUNDED_SPATIAL_SELECTION/POST_A4_SOURCE_HASHES.sha256` — **4/4 OK**.
- `analysis/PHASE_A3_RESUMABLE_REGION_CONNECTIVITY/POST_A3_SOURCE_HASHES.sha256` — **3/4 OK**;
  `RegionManager.java` differs because Phase E's D2 fix changed it. The A3 pin is a point-in-time
  record from Phase A3; Phase E legitimately advances it for that one file under the owner's
  directive (`blaac` Stage 1 / line 1072: "publish the new region collection before notifying
  listeners"). The A3 evidence file itself was **not** modified.

`POST_E_SOURCE_HASHES.sha256` records the twelve Phase E-touched source/doc files.

## Baseline caveat

Several Phase E-touched files already carried pre-existing uncommitted changes before this session
(notably `RegionManager.java`, which was `M` from the A3 work). There is no clean pre-Phase-E
baseline hash for those files, so Phase E does **not** claim a reverse-edit hash against them.

Phase E's behavioural delta is instead bounded by:

1. the per-defect contract in `API_CONTRACT_CHANGES.md`;
2. the 12 new tests in §4.2 of `PHASE_E_REPORT.md`;
3. the unchanged AWE-7 deterministic digest and byte-identical `numerical.csv`/`SUMMARY.txt`;
4. the full suite passing with only Phase E's 12 new tests added (1,194 → 1,206);
5. the A2 and A4 post-source pins verifying unchanged.

## Behavioural delta summary

Unchanged:

- all coefficients, thresholds, equations and ecological/substrate semantics;
- A1 boundary, A2 epoch/queue, A3 discovery job, A4 selection cursor behaviour;
- persistence schema and cadence; region-step settings and scheduling;
- AWE-7/AWE-8/AWE-9 verdicts.

Changed (structural, no simulation effect):

- `SubstrateEvent` external shape (burst removed);
- availability reporting for missing substrate (`UNINITIALIZED`);
- `historyFor` lookup cost (targeted, not whole-map);
- write-boundary guards (dimension, thread);
- region publish/notify ordering;
- listener lifecycle on server stop.

## Historical work not claimed

AWE-7/AWE-8/AWE-9 campaigns and Phases A1/A2/A3/A4 are not Phase E work. Their evidence directories
and manifests were read-only for this phase. Pre-existing dirty files elsewhere in the working tree
are also not Phase E work. The reference contract drift is pre-existing (see
`REFERENCE_CONTRACT_STATUS.md`) and is **not** attributed to Phase E except for the one
`RegionManager.java` content change that D2 itself made.
