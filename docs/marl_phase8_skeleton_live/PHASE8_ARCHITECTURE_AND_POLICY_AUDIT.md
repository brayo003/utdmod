# Phase 8 — Architecture and Policy Audit (updated)

**Branch:** `defect-correction-baseline`
**HEAD:** `23b5e2e88e19e622fe5faca124e8e732402efdef` (no commits/pushes made; working tree has uncommitted Phase 8 changes)
**Campaign date:** 2027-01-01 (supersedes the 2026-12-31 pre-implementation draft)
**Artifact:** `build/libs/utdmod-1.4.0-road-ecology.jar` SHA-256 `7601450ab65cd73aaef0fa94a56eed661b59098e7de8ab094a1751841a37ee19` (deployed to both repo-local server and client mods)
**Live evidence root:** `simulation_lab/marl_phase8_skeleton_live/results/`


## 1. Implemented skeleton environmental communication architecture

```
Skeleton A observed state / action decision
  → SkeletonContributionService.maybeContribute(...)
    → immutable SkeletonContributionPayload(category, magnitude, expiry, provenance...)
    → SubstrateEvent(type="utdmod:skeleton_contribution", sourceId="utdmod:skeleton_<uuid-no-hyphens>", ...)
    → SubstrateEventValidator.validateSkeletonContribution(...)  [strict category mapping/provenance]
    → SubstrateEventSink.apply(...)  [authoritative sink; updates working SkeletonContributionLedger attached to ChunkTensionData]
      → disturbance impulse feeds real substrate (ChunkTensionData)
Skeleton observer in same or neighboring chunk
  → ChunkTensionData publication boundary (epoch snapshot atomic replacement; decay/expiry/propagation)
  → MarlSkeletonService reads published substrate + published ledger
  → MarlSkeletonController policy inference (55-D observation contract preserved; policy requested action + probabilities recorded)
  → SkeletonCoordinationLayer reads ONLY published ledger + published substrate activation
      salience = rawLedgerSalience * (1 + min(1, activation))
      excludes self; threshold; records reason/recommended action/salience/observed IDs
  → SkeletonDecision effective action (override metadata recorded; requested action/probabilities preserved)
  → VanillaSkeletonActionExecutor.apply(effective action)
  → MarlPhase8Telemetry JSONL records observation, contribution, decision, execution
```

## 2. Authoritative-substrate compliance

- Contributions enter through `SubstrateEventSink.apply()`; per-UUID source IDs prevent same-tick collisions and preserve contributor provenance.
- Supported categories: `THREAT_DETECTED`, `TARGET_INFORMATION`, `ENGAGEMENT_ACTIVE`, `LOCAL_DANGER`, `ENGAGEMENT_RELEASED`; deterministic category→disturbance mapping validated in tests.
- Ledger has lifecycle (`PROCESSED`/`PUBLISHED`/expired), TTL decay, per-contributor rate limiting, cardinal neighbor propagation with hop/magnitude decay and origin provenance.
- Working ledger is mutated only by the sink/integration path; published ledger is an immutable snapshot replaced atomically on substrate epoch publication; controller itself does not write published data.
- Persistence/NBT round-trip and integration-boundary advance are implemented and unit-tested in `SkeletonContributionTest`.

## 3. Policy vs deterministic coordination layer

- Learned policy inference is unchanged in its observation contract (55-D) and emits 7-action probabilities; telemetry records `requested_action` and `action_probabilities`.
- Coordination is a separate inspectable deterministic layer; bundled config defaults:
  - `marl_skeleton_contribution_enabled=false`
  - `marl_skeleton_coordination_enabled=false`
- Live sessions enabled features via disposable overlay `config/utd-mod-config.properties` applied at startup (`-Dutd.config=<path>` or cwd overlay supported by `UTDMod.loadConfig()`).
- Ablations: `E5_coord_off` (contributions yes/coordination no) produced ledger entries but zero overrides; `E5_contribution_off` (coordination yes/contributions no) produced zero ledger entries and zero overrides; `E6_no_propagation_r2` (propagation off) removed cross-chunk coordination until same-chunk co-location.

## 4. Command/status fix

`/utdmarl status` previously reported the phase1 compatibility object even for phase2 controllers. Fixed in `MarlSkeletonAuditCommands` to use `phase2Compatibility()` when `controller.isPhase2()`. Live logs now report `policy=phase2_B_seed2001_mlp_tanh_softmax_v1:phase2-v1, compatible=true, reason=OK`. Added audit commands `/utdmarl ledger <x> <z>` and `/utdmarl snapshot <x> <z>`; status includes contribution/coordination/telemetry counters.
