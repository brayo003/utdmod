# Phase 6 production-source contract update

**Status:** explicit, reviewed refresh (not a silent hash replacement)
**Date:** 2026-11-15
**Old manifest SHA-256:** `2f1ce0ed639a0d921ca08792f447d4d7e5c3bc83ac5ce9d611c096ada5e58725`
**Old manifest preserved at:** `simulation_lab/reference/phase6/baseline/source_hashes_before_phase6.txt`

## Why the contract changed

Four curated contract sources were modified by Phase 6 corrections. No equation coefficients,
defaults or thresholds were changed.

| File | Old SHA-256 | New SHA-256 | Phase 6 issue | Change | Equation effect |
|---|---|---|---|---|---|
| `src/main/java/com/utdmod/core/Region.java` | `680cc93c161626e99071c81d1c0fbb055c95e9be08080c4cf5018ba1fefe45a6` | `9a32747bbd52cd493c0aa7d4245c519adca4f9724cf38dedab54276f92e9407e` | P1-1 | Adds additive `identityId` field, overloaded constructor and `getIdentityId()`. Legacy constructor delegates with `identityId = id`. | None — region identity is orchestration metadata, not a field equation. |
| `src/main/java/com/utdmod/core/RegionManager.java` | `ef62757a596cbf02cef0ae3feff5cf7811897c46c221351825dfa39bac80496a` | `eff977257ffc3ff574cb0818696a2114cda01763b2770ebee4cadf76f45a68c3` | P1-1 | Allocates monotonic `identityId`, inherits it from best-overlap predecessor, keys lifecycle diagnostics on identity, tracks cumulative created identities. Ephemeral `id` remains 1..N. | None — region aggregation maths unchanged. |
| `src/main/java/com/utdmod/core/TensionServerTick.java` | `63bebaf2171d39857bb44c29e4aaec7ed189037181a4f4821096712ccec5f034` | `24a775f1f201bebc8246e14380dbd6ce275d5ecd7907e4a56c1b125c686ea12d` | P1-1 | Player enter/exit region diagnostics key on `getIdentityId()` instead of the ephemeral `getId()`. | None — diagnostics only. |
| `src/main/java/com/utdmod/tension/ParameterSet.java` | `b8d4ea1fdec622cbaf5276d9c947396bf96e4f0167e175ebab00c3c405e844af` | `e63565009d4010c10262d40e81deb4adf9bda39d93b480929e4236dc25d0dc39` | P1-2 | `applyConfigOverrides()` additionally maps `substrateMemoryGain → memoryFormationGain` and `substrateMemoryDecay → memoryDecayRate`. Inert legacy mappings retained and documented. | Behaviour-neutral at defaults: production defaults are already `0.02` / `0.0002`, identical to the config defaults. Only active when `substrateGameplayTuningEnabled=true`. |

`src/main/java/com/utdmod/experiment/ExperimentLogger.java` was also modified (P1-3, P1-4,
P1-5) but is intentionally **not** a curated equation/orchestration contract source, so its
hash is not part of this manifest. It is recorded in the Phase 6 changelog instead.

## Refresh procedure used

```
cp simulation_lab/reference/contract/source_hashes.txt \
   simulation_lab/reference/phase6/baseline/source_hashes_before_phase6.txt
./gradlew refreshReferenceContract -PconfirmContractRefresh=true --offline
```

`ContractRefresh` prints every changed entry before rewriting the manifest. No hashes were
hand-edited. New manifest SHA-256: recorded in `PHASE_6_CHANGELOG.md` and
`PHASE_6_REGRESSION_REPORT.md` after the refresh.

## Reviewer checklist

- [x] Diff reviewed: only additive identity plumbing and config mapping.
- [x] No change to `FieldDerivative`, `SubstrateState` equations, `SpatialStencil`,
      `SubstrateTransport`, `RegionalBaseline`, `TensionThresholds`.
- [x] Memory mapping is numerically identical at defaults.
- [x] Reference parity re-run after refresh (see `PHASE_6_REGRESSION_REPORT.md`).
