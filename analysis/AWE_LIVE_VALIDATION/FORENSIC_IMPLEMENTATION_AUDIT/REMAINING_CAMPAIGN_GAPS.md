# REMAINING_CAMPAIGN_GAPS.md
## UTD Forensic Implementation Audit — Remaining Campaign Gaps

---

## S4-B: Persistence Matrix

**Classification**: Partial test coverage — not a confirmed defect

`RegionPersistentState` serializes region ecology (SuccessionState, RegionHistory, stress, low-tension ticks), the DisturbanceBus, and local ecology units (LocalEcologyState per chunk) into `utd_region_state.dat`. The Milestone 2 ecology tests include `RegionPersistentStateLocalEcologyTest` (8 tests) and `RegionPersistentStateSuccessionTest` (5 tests) — both passing.

What is missing: a full matrix test covering (a) multiple regions simultaneously, (b) region merge/split across a save/reload boundary, (c) local ecology units for chunks that were loaded then unloaded. These scenarios are not exercised in headless tests, and only a single region was demonstrated in the live campaign.

---

## S4-D: Pending Work at Server Restart

**Classification**: Established as non-defect for substrate; partial for ecology

Substrate: `ProductionEpochScheduler.abortForShutdown()` discards the active epoch, which is correct — partial epochs are never published. The last published snapshot persists.

Ecology/disturbance: The `DisturbanceBus` is embedded in `RegionPersistentState` and survives restart. `replayPending()` delivers pending packets on hydration. This is correctly implemented.

The gap is live evidence: no campaign has run a server stop mid-epoch and confirmed the restart delivers pending disturbances. The headless `RegionPersistentStateBusTest` covers persistence of bus state.

---

## S4-E: Region Split/Merge

**Classification**: Test gap — not tested, not established as defective

The `RegionManager` has split/merge logic in `defect-correction-baseline` (part of the 314 changed files). The bus key is `(world, chunkX, chunkZ)` — keyed by chunk position, not region identity. So a split/merge does not invalidate pending bus packets: they remain addressed to their chunk, not to the region that owned it. `LocalEcologyState` is similarly keyed by world+chunk, independent of region identity.

What is not tested: whether the per-identity caches (`historyByRegion`, `successionByRegion`) correctly migrate when a region identity changes due to split/merge. `restoreFromPersistence` seeds the baseline counters, but the split/merge path itself hasn't been exercised.

---

## S4-F: Scheduler Lifecycle (Epoch Commit/Backlog/Publication Evidence)

**Classification**: Observability gap

The scheduler has counters: `committedSteps()`, `backlogDepth()`, `totalWorkUnits()`, `maxBacklogDepth()`, `abortedEpochs()`. These are readable via telemetry but were not specifically tracked in the campaign evidence. No campaign record shows "N epochs committed, backlog depth was K."

---

## S4-G: Second-Dimension UTD Region

**Classification**: Test gap — not established as defective

The bus uses world registry key strings as part of `Key`. The ecology code uses `world.getRegistryKey()` throughout. `worldForKey()` resolves by dimension ID. No campaign has demonstrated a UTD region in the Nether or End. The code paths exist but are unexercised.

---

## S5-E/F: Mob Conditioning

**Classification**: Configuration problem — feature disabled in campaign

`MobConditioningService`, `MobConditioningEngine`, `MobConditioningConfig`, `SpeciesConditioning`, and `ConditioningBand` are all fully implemented (271 lines in `MobConditioningEngine` alone). The validation reports note the deployed configuration disabled the feature.

The mob conditioning tests pass: `MobConditioningEngineTest` (297 tests), `MobConditioningServiceTest` (102 tests), `ConditioningBandTest` (119 tests), `MobConditioningConfigTest` (67 tests), `SpeciesConditioningTest` (66 tests), `MobConditioningMetricsTest` (115 tests).

To test live: enable the feature in `utd-mod-config.properties` and run a campaign with mob spawning.

---

## S5-G: Event Delivery

**Classification**: Observability gap — no diagnostic subscriber verified

`UTDEventProvider.emit()` fires events (succession changed, actuator executed, etc.) with `UTDEvent`. The `DefaultUTDEventProvider` exists and the API tests pass. No campaign has deployed a diagnostic subscriber that proves every emitted event was received in order.

The bus already provides disturbance delivery accounting (accepted/applied/lost energy). The UTD event stream is a separate observability layer. Adding a subscriber that counts received events per session and comparing against emitted events would close this gap.

---

## S6: Endurance

**Classification**: Not yet assessed — no workload or acceptance criteria defined

No endurance test has been run. The campaign ran for limited tick counts. For endurance validation:
- Minimum duration needs to be defined (e.g., 20,000 ticks of continuous disturbance)
- Acceptance criteria need to be defined (memory growth bounds, no region count explosion, no scheduler lag)
- The scheduler's O(N) boundary operations would need profiling at target scale

---

## Summary Table

| Gap | Classification | Effort to close |
|-----|---------------|-----------------|
| S4-B persistence matrix | Partial coverage — not defective | Moderate: add multi-region persistence tests |
| S4-D pending-work restart | Live validation gap | Easy: run a stop-mid-session test |
| S4-E split/merge | Test gap | Moderate: exercise in headless test |
| S4-F scheduler lifecycle evidence | Observability gap | Easy: add scheduler counter logging to telemetry |
| S4-G dimension isolation | Test gap | Easy: construct a Nether region in test harness |
| S5-E/F mob conditioning | Configuration problem | Easy: enable config, run campaign |
| S5-G event delivery | Observability gap | Easy: add diagnostic subscriber |
| S6 endurance | Not assessed | High: requires defined criteria and workload |
