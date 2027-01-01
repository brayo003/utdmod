# Phase 9 Initial Repository Audit (completed before code modification)

Audit timestamp (UTC): see `audit_timestamp_utc.txt`
Branch / HEAD: `defect-correction-baseline` / `e49458c377b00bf5eeb89556b3357782803586a4`
Working tree at audit start: clean (Phase 9 directory created for this document only).
Current artifact: `build/libs/utdmod-1.4.0-road-ecology.jar`
SHA-256: `7601450ab65cd73aaef0fa94a56eed661b59098e7de8ab094a1751841a37ee19`
Phase 8 preserved evidence: `simulation_lab/marl_phase8_skeleton_live/results/` (not modified by Phase 9).

## 1. Existing architecture relevant to Phase 9

### 1.1 Learned policy path (existing Phase 2)
- `MarlSkeletonService.actuateChunk()` runs only when `MarlSkeletonConfig.enabled` is true and
  iterates live skeletons in a loaded chunk in deterministic UUID order.
- If `marl_skeleton_policy_mode=phase2`, it samples:
  1. `Phase2CombatFeatures.sample()` -> 18 ordinary/combat features.
  2. `Phase2ObservationAdapter.sample()` -> layers the Phase 1 32-D published-substrate
     observation (`MinecraftObservationAdapter`) plus 5 presence bits, producing the exact
     55-D `utd-minecraft-skeleton-phase2-full-obs-v1` vector.
  3. Calls `MarlSkeletonController.decidePhase2Coordinated(...)`, which evaluates the
     learned `Phase2MlpSkeletonPolicy` (bundled `phase2_B_seed2001_mlp_tanh_softmax_v1:phase2-v1`,
     55-D input, 32 hidden tanh units, float64, 7-action softmax) and then optionally applies
     the deterministic Phase 8 coordination override.
  4. If `DecisionStatus.APPLIED`, calls `VanillaSkeletonActionExecutor.apply()`. A `true`
     return only means the vanilla navigation/look/shoot API accepted the call; it does NOT
     prove physical displacement, hit, or task outcome. Existing telemetry records an
     `action_execution` event with before/after coordinates but no decision/execution
     correlation ID, no fixed-interval physical classification, and no task outcome record.
- `MarlSkeletonController` owns per-UUID cooldown state only; the policy itself is stateless.
  The Phase 2 model schema gate requires an exact observation schema/dimension match and
  `Phase2PolicyModel` currently only accepts the 55-D schemas. Extending the 55-D schema
  in place would invalidate the bundled Phase 2 checkpoint, so Phase 9 must use a new
  versioned schema and model artifact.

### 1.2 Observation contract and published substrate
- `MinecraftObservationContract` (`utd-minecraft-skeleton-obs-v1`, 32-D) contains 5 chunks
  SELF,N,S,W,E × [activation, memory, field_depth, baseline, structural_resistance,
  resource sentinel 0.0], then local x,z.
- `MinecraftObservationAdapter.sample()` reads `ChunkTensionData.getPublishedSubstrateView()`
  and metadata `getPublishedEpochId()/getPublishedTick()`. If no epoch has ever been
  published, `getPublishedSubstrateView()` deliberately falls back to the working view
  (documented in Phase 2 parity fixture `startup_fallback_working_state`). A Phase 9
  consumer must not mistake this fallback for a committed published epoch; the new
  observation carries explicit provenance and fails closed when no published epoch exists.
- `ChunkTensionData.publishEpochSnapshot()` / `publishEpochSnapshotFromScheduler()` publish
  the substrate snapshot and the contribution ledger atomically with an epoch ID and tick.
- Core substrate variables and equations (`SubstrateState`, `ParameterSet`,
  `ChunkTensionData` integration math) are frozen: Phase 9 will not modify them.

### 1.3 Contribution / substrate-mediated communication (Phase 8)
- `SkeletonContributionService.maybeContribute()` derives a category from the skeleton's
  own state/action and submits an immutable `SkeletonContributionPayload` as a versioned
  `SubstrateEvent` through `SubstrateEventSink.apply()`. Per-UUID source registration and
  validation live at the sink boundary. Accepted contributions are stored in the working
  `SkeletonContributionLedger` attached to `ChunkTensionData`; lifecycle decay/expiry and
  cardinal 1-hop propagation run at integration boundaries; publication is atomic with the
  substrate epoch.
- `SkeletonCoordinationLayer.evaluate()` reads ONLY published ledger/publication and
  published substrate activation, excludes the receiver's own entries, computes salience,
  and deterministically recommends actions (`THREAT_DETECTED→RETREAT`, etc.). This is the
  Phase 8 baseline/control, explicitly NOT an emergent Phase 9 mechanism. In Phase 9 it
  must stay selectable but be disabled for the primary learned-policy test.
- No direct skeleton-to-skeleton message objects exist; the ledger/event pathway is the only
  shared carrier.

### 1.4 Action/execution layer
- `SkeletonAction` IDs are fixed: 0 HOLD, 1 APPROACH, 2 RETREAT, 3 REPOSITION, 4 AIM,
  5 FIRE, 6 EVADE. `SkeletonActionContract` validates requested actions against observed
  context and per-UUID cooldown. Phase 9 will preserve IDs/validation unchanged.
- `VanillaSkeletonActionExecutor` starts vanilla navigation/look/shoot calls. It has no
  outcome confirmation, collision/immobilization detection, or physical interval telemetry.
- `MarlPhase8Telemetry` is JSONL, flushed per line, disabled by default; it emits
  `skeleton_observed`, `contribution_accepted/rejected`, `policy_decision`, and
  `action_execution`. Phase 9 needs additive linked lifecycle/outcome events and separate
  raw evidence files.

### 1.5 Configuration / runtime wiring
- `UTDMod.loadConfig()` loads bundled `utd-mod-config.properties`, then an external overlay
  (`-Dutd.config=...` or cwd `config/utd-mod-config.properties`), key by key. Phase 9 config
  will use this same mechanism with independent keys and safe defaults.
- `MarlSkeletonConfig` controls enablement, policy mode (`recovered`/`phase2`), cooldown,
  per-chunk limit. `SkeletonContributionConfig` controls contributions, TTL/decay/impulse,
  propagation, and deterministic coordination enablement/threshold (defaults OFF).
- `/utdmarl status|ledger|snapshot|probe` exposes live status and bounded actuation.
- Existing shared infrastructure:
  - `Phase2SubstrateBridge` / `Phase4BridgeCli` / Phase 4c JSON-lines Java bridge use a
    constructor-bypassed fake `ServerWorld` + real `ChunkTensionData` headless (no
    Minecraft process), ideal for deterministic Java-authoritative training/eval substrate.
  - `simulation_lab/marl_phase2/scripts/` implements PPO-style actor-critic MLP training,
    model export, exact schema validation, and Java/Python parity.
  - `simulation_lab/mathSim/.../java_faithful_substrate.py` is a Python port; Phase 9 will
    prefer a Java-authoritative bridge for zero substrate divergence, justified by the
    existing Phase 4/4c pattern.
  - Live runtime: `analysis/AWE_LIVE_VALIDATION/runtime/` with Fabric server/client, RCON
    25575 (`awelive`), and Phase 8 harness for disposable worlds/overlays/screenshots.

## 2. Missing Phase 9 capabilities (gaps to implement)

1. **9A**: No versioned Phase 9 observation schema; no published-ledger/contribution channels
   in the policy input; no independent channel configuration/ablation; no strict provenance
   for published-epoch availability; no spatial scramble/freeze/swap hook at observation or
   substrate-publication level.
2. **9B**: No `phase9` policy mode/controller entry point; deterministic coordination cannot
   yet be force-disabled while contributions/substrate remain operational; no explicit
   `coordination_override_disabled` provenance on decisions; no Phase 9 policy model
   artifact/loader bundled separately from Phase 2.
3. **9C**: No shared multi-agent training/evaluation environment where each agent's actions
   produce contributions that update the same Java-authoritative substrate and other agents'
   learned observations depend on that published substrate; no Phase 9 trainer/exporter.
4. **9D**: No ablation suite (ordinary-only/no substrate, full substrate, substrate disabled,
   ledger-only, spatial scramble, frozen substrate, decay/expiry, spatial reversal/swap,
   changed layouts, independent eval seeds) with causal receiver-response measurements.
5. **9E**: No unique decision/execution IDs linking decision→command→physical interval
   observation→task outcome; no `DECISION_SELECTED`, `COMMAND_ACCEPTED`,
   `PHYSICAL_RESPONSE_OBSERVED`, `PHYSICAL_RESPONSE_BLOCKED`, `NO_PHYSICAL_RESPONSE`,
   `ACTION_TIMEOUT`, `TASK_OUTCOME_RECORDED` lifecycle; no measured before/after pose,
   displacement, immobilization, collision/navigation/attack/task result classification.
6. **9F**: Phase 8 evidence used slowness-frozen skeletons on uneven terrain and only claimed
   command acceptance. No separate flat controlled mobile-agent live validation with
   substrate enabled vs disabled (and optional Phase 8 coordination baseline), no screenshots/
   telemetry under a new Phase 9 world.
7. **Evidence layout/reporting**: No Phase 9 experiment metadata manifests, raw per-seed
   telemetry separation, failed-run preservation, analysis scripts, or final 15-item report.

## 3. Risks / constraints recorded before implementation

- Do not alter `SubstrateState`/field equations or redefine UTD variable semantics.
- Preserve Phase 2 55-D checkpoints and Phase 8 tests/evidence; any extended schema must be
  a new schema ID with its own model schema.
- Preserve action IDs 0–6 and existing action contract; no deterministic action mapping or
  hidden salience override may drive Phase 9 learned behavior.
- Contributions must continue to flow through `SubstrateEventSink.apply()` and published
  state must be read only after epoch publication; keep Phase 8 coordination independently
  switchable.
- Live runs must use a new disposable Phase 9 world and overlays; preserve Phase 8 worlds,
  checkpoints, configs, and raw evidence; never delete/reset worlds or switch/commit branches.
- Command acceptance is not physical execution; all physical/task claims must be backed by
  measured post-interval state or explicit outcome records.
