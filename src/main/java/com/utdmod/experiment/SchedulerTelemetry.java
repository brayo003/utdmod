package com.utdmod.experiment;

import com.utdmod.core.TickBudget;
import com.utdmod.interpretation.BoundedInterpretationScheduler;
import com.utdmod.tension.ProductionEpochScheduler;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.world.ServerWorld;
import net.minecraft.util.math.ChunkPos;

import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

/**
 * Read-only per-sample scheduler and workload telemetry for {@link ExperimentLogger#maybeLogFieldSummary}
 * (G-04 / S6-D).
 *
 * <p>Collects from the existing production schedulers and {@link TickBudget} without mutating any
 * state. The helper is purely observational and can be unit-tested with fake scheduler snapshots.
 *
 * <p>All fields are defensive-copied values; calling this method has no side effects on the
 * production schedulers.
 */
public final class SchedulerTelemetry {

    private SchedulerTelemetry() {}

    /**
     * Capture a complete telemetry snapshot for one field_summary sample.
     *
     * @param server  the Minecraft server (used to iterate worlds and access schedulers)
     * @return a map of telemetry fields; never {@code null}, safe to serialize directly to JSON
     */
    public static Map<String, Object> capture(MinecraftServer server) {
        Map<String, Object> out = new LinkedHashMap<>();

        // World/region/chunk context
        int loadedChunks = 0;
        int tickingChunks = 0;
        int loadedRegions = 0;
        int activeRegions = 0;
        int substrateCandidates = 0;

        for (ServerWorld world : server.getWorlds()) {
            com.utdmod.tension.ChunkTensionData data = com.utdmod.tension.ChunkTensionData.getServerState(world);
            loadedChunks += data.getActiveChunkPositions().size();
            substrateCandidates += data.collectLoadedIntegrationCandidates(
                (x, z) -> world.isChunkLoaded(x, z)).size();
            loadedRegions += com.utdmod.core.RegionManager.getRegions().size();
        }
        tickingChunks = loadedChunks; // in practice same as loaded for the overworld
        activeRegions = loadedRegions;

        out.put("loaded_chunks", loadedChunks);
        out.put("ticking_chunks", tickingChunks);
        out.put("loaded_regions", loadedRegions);
        out.put("active_regions", activeRegions);
        out.put("substrate_candidate_count", substrateCandidates);

        // Integration scheduler (ProductionEpochScheduler)
        Map<String, Object> integration = new LinkedHashMap<>();
        for (ServerWorld world : server.getWorlds()) {
            com.utdmod.tension.ChunkTensionData data = com.utdmod.tension.ChunkTensionData.getServerState(world);
            ProductionEpochScheduler scheduler = data.getProductionScheduler();
            if (scheduler != null) {
                integration.put("committed_epochs", scheduler.committedSteps());
                integration.put("backlog_depth", scheduler.backlogDepth());
                integration.put("oldest_pending_age_ticks", scheduler.oldestPendingAgeTicks());
                integration.put("total_work_units", scheduler.totalWorkUnits());
                integration.put("max_work_units_per_slice", scheduler.maxWorkUnitsPerSlice());
                integration.put("slice_invocations", scheduler.sliceInvocations());
                integration.put("max_backlog_depth", scheduler.maxBacklogDepth());
                integration.put("aborted_epochs", scheduler.abortedEpochs());
                integration.put("last_slice_nanos", scheduler.lastSliceNanos());
                break; // one per world; first world is the primary
            }
        }
        out.put("integration_scheduler", integration);

        // Interpretation scheduler (BoundedInterpretationScheduler)
        Map<String, Object> interpretation = new LinkedHashMap<>();
        for (ServerWorld world : server.getWorlds()) {
            BoundedInterpretationScheduler scheduler = com.utdmod.interpretation.InterpretationService.getScheduler(world);
            if (scheduler != null) {
                interpretation.put("committed_jobs", scheduler.committedJobs());
                interpretation.put("superseded_jobs", scheduler.supersededJobs());
                interpretation.put("total_slices", scheduler.totalSlices());
                interpretation.put("total_positions_processed", scheduler.totalPositionsProcessed());
                interpretation.put("max_positions_per_slice", scheduler.maxPositionsPerSlice());
                interpretation.put("max_backlog_depth", scheduler.maxBacklogDepth());
                interpretation.put("current_backlog_depth", scheduler.currentBacklogDepth());
                interpretation.put("is_active", scheduler.isActive());
                interpretation.put("current_job_progress", scheduler.currentJobProgress());
                interpretation.put("current_job_age_ticks", scheduler.currentJobAgeTicks());
                interpretation.put("published_substrate_epoch", scheduler.publishedSubstrateEpoch());
                interpretation.put("published_tick", scheduler.publishedTick());
                break; // one per world
            }
        }
        out.put("interpretation_scheduler", interpretation);

        // TickBudget snapshot
        TickBudget.Snapshot tb = TickBudget.snapshot();
        Map<String, Object> tickBudget = new LinkedHashMap<>();
        tickBudget.put("tick", tb.tick);
        tickBudget.put("aggregate_consumed", tb.aggregateConsumed);
        tickBudget.put("aggregate_cap", tb.aggregateCap);
        tickBudget.put("aggregate_remaining", tb.aggregateRemaining);
        tickBudget.put("max_observed_aggregate", tb.maxObservedAggregate);
        tickBudget.put("budget_exhaustions", tb.budgetExhaustions);
        tickBudget.put("duration_nanos", tb.durationNanos);
        tickBudget.put("scheduled_ticks", tb.scheduledTicks);

        Map<String, Object> subsystems = new LinkedHashMap<>();
        TickBudget.Subsystem[] subs = TickBudget.Subsystem.values();
        for (int i = 0; i < subs.length; i++) {
            Map<String, Object> sub = new LinkedHashMap<>();
            sub.put("consumed", tb.consumedBySubsystem[i]);
            sub.put("cap", tb.capBySubsystem[i]);
            sub.put("deferred", tb.deferredBySubsystem[i]);
            sub.put("rejected", tb.rejectedBySubsystem[i]);
            subsystems.put(subs[i].name(), sub);
        }
        tickBudget.put("subsystems", subsystems);
        out.put("tick_budget", tickBudget);

        // Staleness detection: interpretation substrate epoch vs published epoch
        Map<String, Object> staleness = new LinkedHashMap<>();
        for (ServerWorld world : server.getWorlds()) {
            BoundedInterpretationScheduler interpScheduler = com.utdmod.interpretation.InterpretationService.getScheduler(world);
            com.utdmod.tension.ChunkTensionData data = com.utdmod.tension.ChunkTensionData.getServerState(world);
            if (interpScheduler != null) {
                staleness.put("interpretation_published_epoch", interpScheduler.publishedSubstrateEpoch());
                staleness.put("substrate_published_epoch", data.getPublishedEpochId());
                staleness.put("is_stale", interpScheduler.publishedSubstrateEpoch() != data.getPublishedEpochId());
                break;
            }
        }
        out.put("staleness", staleness);

        return out;
    }
}