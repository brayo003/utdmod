# Phase F Delta Accounting

## Files added or touched by Phase F

| File | Status | Role |
|------|--------|------|
| `src/main/java/com/utdmod/api/SnapshotAvailability.java` | added | availability vocabulary for the snapshots |
| `src/main/java/com/utdmod/api/CapabilityDescriptor.java` | added | capability id/version record with validation |
| `src/main/java/com/utdmod/api/SemanticSnapshot.java` | added | interpretation-layer snapshot DTO |
| `src/main/java/com/utdmod/api/EcologySnapshot.java` | added | succession/environment snapshot DTO |
| `src/main/java/com/utdmod/api/RegionSnapshot.java` | added | region snapshot DTO |
| `src/main/java/com/utdmod/api/GlobalSnapshot.java` | added | world/global snapshot DTO |
| `src/main/java/com/utdmod/api/UTDStateProvider.java` | added | read-only provider interface |
| `src/main/java/com/utdmod/api/DefaultUTDStateProvider.java` | added | package-private singleton implementation |
| `src/main/java/com/utdmod/ecology/RegionEcologyManager.java` | modified | added `localEcologyStateFor(...)` read helper |
| `src/test/java/com/utdmod/api/UTDStateProviderTest.java` | added | 11 regression tests |
| `analysis/PHASE_F_STATE_PROVIDER/` | added | this evidence package |

No other production or test source file was modified by Phase F.

## Contract-pinned files

None of the Phase F-touched files appears in
`simulation_lab/reference/contract/source_hashes.txt` (35 entries). The eight new DTO/provider files
are additions; `RegionEcologyManager.java` is not a pinned file. Phase F therefore adds no new drift
file and changes no already-drifted pinned file.

## Unchanged prior-phase pins

- `analysis/PHASE_A2_INTEGRATION_EPOCH/POST_A2_SOURCE_HASHES.sha256` — **10/10 OK** after Phase F.
- `analysis/PHASE_A4_BOUNDED_SPATIAL_SELECTION/POST_A4_SOURCE_HASHES.sha256` — **3/4 OK**;
  `RegionEcologyManager.java` differs because Phase F's additive `localEcologyStateFor(...)` read
  helper changed it (the pin verified 4/4 after Phase E). Phase F legitimately advances that one pin
  entry under the Stage-2 directive; the A4 evidence file itself was **not** modified.
- `analysis/PHASE_A3_RESUMABLE_REGION_CONNECTIVITY/POST_A3_SOURCE_HASHES.sha256` — **3/4 OK**;
  `RegionManager.java` differs because of the Phase E D2 fix. Phase F did not touch it.

`POST_F_SOURCE_HASHES.sha256` records the ten Phase F-touched source/test files.

## Baseline caveat

The working tree was already heavily dirty before Phase F (many unrelated `M`/`??` entries). The
eight new provider/DTO files are new additions, so there is no prior baseline for them; the only
modified pre-existing file is `RegionEcologyManager.java`, which already carried uncommitted changes
from earlier phases. Phase F does **not** claim a reverse-edit hash against it.

Phase F's behavioural delta is instead bounded by:

1. the DTO/provider contract in `PHASE_F_REPORT.md` §2;
2. the 11 new tests in §4.2 of `PHASE_F_REPORT.md`;
3. the unchanged AWE-7 deterministic digest and byte-identical `numerical.csv`/`SUMMARY.txt`;
4. the full suite passing with only Phase F's 11 new tests added (1,206 → 1,217);
5. the A2 post-source pin verifying unchanged and no new reference-contract drift.

## Behavioural delta summary

Unchanged:

- all coefficients, thresholds, equations and ecological/substrate semantics;
- A1 boundary, A2 epoch/queue, A3 discovery job, A4 selection cursor behaviour;
- persistence schema and cadence; region-step settings and scheduling;
- the existing `UTDEnvironmentApi` surface (Phase E D1–D7 stand as-is);
- AWE-7/AWE-8/AWE-9 verdicts.

Changed (additive, read-only, no simulation effect):

- new read-only `UTDStateProvider` interface and default implementation;
- four immutable snapshot DTOs plus `SnapshotAvailability` and `CapabilityDescriptor`;
- one additive read helper on `RegionEcologyManager`.

## Historical work not claimed

AWE-7/AWE-8/AWE-9 campaigns and Phases A1/A2/A3/A4/E are not Phase F work. Their evidence
directories and manifests were read-only for this phase. Pre-existing dirty files elsewhere in the
working tree are also not Phase F work. The reference contract drift is pre-existing (see
`REFERENCE_CONTRACT_STATUS.md`) and is **not** attributed to Phase F.
