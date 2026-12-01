import hashlib
import sys

PATH = 'src/main/java/com/utdmod/tension/ChunkTensionData.java'
A1_HASH = 'bddac3afaa69b1234e2eea432f7514f7997fe9fda47198bb83f27f21e932ec01'

s = open(PATH, encoding='utf-8').read()
original_len = len(s)

# --- 1. Field block -------------------------------------------------------
post_field = '''    private final SubstrateMutationBoundary substrateBoundary = new SubstrateMutationBoundary();
    // Change-driven candidate set fed by the boundary (Phase A2). Observability/design only:
    // production integration still consumes the full loaded candidate list.
    private final DirtyIntegrationQueue dirtyIntegrationQueue =
        new DirtyIntegrationQueue(substrateBoundary);
    private long nextIntegrationEpochId = 1L;
    private IntegrationEpoch activeIntegrationEpoch;
    private IntegrationEpoch lastIntegrationEpoch;'''

pre_field = '''    private final SubstrateMutationBoundary substrateBoundary = new SubstrateMutationBoundary();'''

if s.count(post_field) != 1:
    print('FIELD block count =', s.count(post_field)); sys.exit(2)
s = s.replace(post_field, pre_field, 1)

# --- 2. Remove A2 accessor block -----------------------------------------
start_marker = '\n    // ---- Phase A2: dirty candidate queue and integration epochs ----'
end_marker = '    /**\n     * Persisted TTL access timestamp for diagnostics/tests, without touching it.'

start = s.find(start_marker)
end = s.find(end_marker)
if start < 0 or end < 0 or end <= start:
    print('ACCESSOR markers not found', start, end); sys.exit(3)
s = s[:start] + '\n' + s[end:]

# --- 3. Restore the pre-A2 integration method, dropping the helpers -------
pre_method = '''    /**
     * Synchronous gather/apply substrate integration for all scheduled chunks.
     * Reads neighbor state from a tick-start snapshot; writes all updates after every
     * derivative has been computed (laboratory-style double-buffer semantics).
     */
    public void integrateAllSubstrateStates(ServerWorld world, Iterable<ChunkPos> positions) {
        ParameterSet parameters = ParameterSet.runtime();
        Map<ChunkPos, SubstrateState> snapshot = new HashMap<>();
        for (Map.Entry<ChunkPos, SubstrateState> entry : substrateBoundary.readOnlyView().entrySet()) {
            snapshot.put(entry.getKey(), entry.getValue().snapshotCopy());
        }
        for (ChunkPos pos : positions) {
            snapshot.computeIfAbsent(pos, ignored -> new SubstrateState());
        }

        // Decay recentMiningRate for all chunks (every integration step = every 5 ticks).
        // Exponential decay with half-life ~35 steps (175 ticks \u2248 8.75 s at 20 TPS).
        // This prevents the rate multiplier from growing unboundedly \u2014 a miner who
        // pauses briefly gets no lasting escalation. Sustained rapid mining still builds
        // a meaningful multiplier while active.
        // Decay factor per step: exp(-ln2/35) \u2248 0.980.
        final double MINING_RATE_DECAY = 0.980;
        recentMiningRate.replaceAll((pos, rate) -> rate * MINING_RATE_DECAY);
        recentMiningRate.entrySet().removeIf(e -> e.getValue() < 0.01);

        // Traversal exposure relaxes on the same integration cadence as substrate.
        decayTraversalExposure();

        Map<ChunkPos, SubstrateState> nextStates = new HashMap<>();
        for (ChunkPos pos : positions) {
            if (!world.isChunkLoaded(pos.x, pos.z)) {
                continue;
            }
            SubstrateState current = snapshot.get(pos);
            if (current == null) {
                current = new SubstrateState();
            }
            SpatialStencil stencil = SpatialStencil.fromChunkNeighbors(pos, current, snapshot);
            double incomingTransport = SubstrateTransport.computeIncoming(pos, current, parameters, snapshot);
            double absoluteThroughput = SubstrateTransport.computeAbsoluteThroughput(
                pos, current, parameters, snapshot);
            RegionalBaseline.AspectHistoryLookup aspectLookup = samplePos -> {
                ModalState m = modalStates.get(samplePos);
                return m == null ? 0.0 : m.meanExposure();
            };
            double regionalBaseline = RegionalBaseline.mooreNeighborhoodTarget(
                pos, current, snapshot::get, aspectLookup,
                parameters.baselineAspectHistoryWeight, parameters.baselineRegionRadius);
            ModalState localModal = modalStates.get(pos);
            double aspectExposure = localModal == null ? 0.0 : localModal.meanExposure();
            double externalInput = consumeInstantaneousImpulse(pos);
            if (UTDConfig.substrateGameplayTuningEnabled) {
                externalInput += UTDConfig.substrateLocalTensionBias * getLocalTension(pos);
            }
            // AWE-3: sample the endogenous ecological contribution exactly once for this chunk
            // on this integration step. A null/absent provider yields NONE, which is bit-exact
            // with the uncoupled baseline.
            EndogenousSource endogenous = EndogenousCoupling.sample(world, pos);
            SubstrateState next = current.integrateCopy(
                externalInput, incomingTransport, absoluteThroughput, regionalBaseline,
                aspectExposure, stencil, parameters, endogenous);
            nextStates.put(pos, next);
        }

        long telemetryTick = TensionTraceClock.getServerTick();
        for (Map.Entry<ChunkPos, SubstrateState> entry : nextStates.entrySet()) {
            ChunkPos pos = entry.getKey();
            SubstrateState previous = substrateBoundary.replace(
                pos, entry.getValue(), "integration_apply");
            if (previous != null) previous.setMutationListener(null);
            TensionManager.removeMetricContribution(metricContributions.remove(pos));
            trackMetricContribution(pos, entry.getValue());
            touch(entry.getKey());
            ExperimentLogger.logSubstrateSnapshot(telemetryTick, world, entry.getKey(), entry.getValue());
            // Patch B: per-step forced snapshot for designated diagnostic chunks only.
            // The periodic guard is bypassed for these chunks so every integration step is visible.
            if (ExperimentLogger.isDiagnosticChunk(entry.getKey())) {
                ExperimentLogger.logSubstrateSnapshot(telemetryTick, world, entry.getKey(), entry.getValue(), true);
            }
            if (Boolean.getBoolean("utd.diag.substrate")) {
                DiagnosticLogs.substrateSnapshot(telemetryTick, entry.getKey(), entry.getValue());
            }
        }
        if (!nextStates.isEmpty()) {
            markDirty();
        }

        // Modal integration pass (after general substrate)
        if (UTDConfig.modalEnabled) {
            long modalStart = System.nanoTime();
            ModalParams modalParams = new ModalParams();
            boolean anyModalUpdated = false;
            for (ChunkPos pos : positions) {
                if (!world.isChunkLoaded(pos.x, pos.z)) {
                    continue;
                }
                ModalState modal = getOrCreateModalState(pos);
                modal.integrateStep(modalParams);
                touch(pos);
                anyModalUpdated = true;
            }
            long modalElapsedNs = System.nanoTime() - modalStart;
            com.utdmod.experiment.ExperimentLogger.recordModalIntegrationTiming(modalElapsedNs);
            if (anyModalUpdated) {
                markDirty();
            }
        }

        // Semantic snapshots after substrate apply + modal step so values share one phase.
        // Contract: integration_phase = post_substrate_post_modal (modal may be null/absent
        // when modalEnabled is false \u2014 then aspect maps are empty).
        final boolean semanticTelemetryOn = SemanticTelemetry.isEnabled();
        if (semanticTelemetryOn && !nextStates.isEmpty()) {
            for (Map.Entry<ChunkPos, SubstrateState> entry : nextStates.entrySet()) {
                ChunkPos cp = entry.getKey();
                SemanticTelemetry.recordFieldSnapshot(SemanticFieldSnapshot.from(
                    telemetryTick, cp.x, cp.z, entry.getValue(), modalStates.get(cp),
                    SemanticFieldSnapshot.PHASE_POST_SUBSTRATE_POST_MODAL));
            }
        }
    }

'''

region_start_marker = '    /**\n     * Synchronous gather/apply substrate integration for all scheduled chunks.'
region_end_marker = '    /**\n     * @deprecated use {@link #integrateAllSubstrateStates} for tick integration.'

region_start = s.find(region_start_marker)
region_end = s.find(region_end_marker)
if region_start < 0 or region_end < 0 or region_end <= region_start:
    print('METHOD markers not found', region_start, region_end); sys.exit(4)
s = s[:region_start] + pre_method + s[region_end:]

digest = hashlib.sha256(s.encode('utf-8')).hexdigest()
print('original bytes:', original_len)
print('reconstructed bytes:', len(s))
print('reconstructed sha256:', digest)
print('A1 post-A2 baseline:', A1_HASH)
print('MATCH' if digest == A1_HASH else 'MISMATCH')
