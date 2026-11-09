package com.utdmod.research;

import com.utdmod.UTDMod;
import com.utdmod.config.UTDConfig;
import com.utdmod.experiment.ExperimentLogger;
import com.utdmod.core.TensionTraceClock;
import com.utdmod.replay.EventProvenance;
import com.utdmod.replay.SemanticReplayEvent;
import com.utdmod.replay.SemanticTelemetry;
import com.utdmod.tick.TensionLogger;
import com.utdmod.tension.AspectType;
import com.utdmod.tension.ChunkTensionData;
import com.utdmod.tension.ChunkTensionManager;
import net.minecraft.server.network.ServerPlayerEntity;
import net.minecraft.server.world.ServerWorld;
import net.minecraft.util.math.BlockPos;
import net.minecraft.util.math.ChunkPos;

import java.util.EnumMap;
import java.util.Map;

/**
 * Single production entry for gameplay → substrate impulses and aspect contributions.
 *
 * <p>Aspect wiring policy (post-audit): every supported {@link PerturbationType} that has a
 * nonzero {@link AspectContributionTable} vector applies that vector exactly once via
 * {@link #applyAspectContributions}, gated by {@link UTDConfig#modalEnabled}. Specialized
 * mining/forestry/combat helpers must not also call {@link #applyLocalPerturbation} for the
 * same event (would double-apply impulse and aspects).
 *
 * <p>THERMAL and HYDROLOGICAL remain API channels with zero gameplay sources until a
 * defensible event mapping exists — do not fabricate sources solely to populate them.
 */
public final class ResearchPerturbationBridge {

    private ResearchPerturbationBridge() {}

    /**
     * Apply the table contribution vector for {@code type} onto stored modal state.
     * No-op when modal is disabled or the vector is all zeros.
     * Safe for headless unit tests that construct {@link ChunkTensionData} directly.
     */
    public static void applyAspectContributions(
        ChunkTensionData data,
        ChunkPos chunkPos,
        PerturbationType type,
        String detail
    ) {
        if (data == null || chunkPos == null || type == null) {
            return;
        }
        if (!UTDConfig.modalEnabled) {
            return;
        }
        double[] contributions = AspectContributionTable.forPerturbationType(type, detail);
        AspectContributionTable.applyAll(contributions,
            (aspect, c) -> data.addModalContribution(chunkPos, aspect, c));
    }

    public static boolean applyLocalPerturbation(
        ServerWorld world,
        ChunkPos chunkPos,
        BlockPos blockPos,
        ServerPlayerEntity player,
        PerturbationType type,
        String detail,
        double amount
    ) {
        if (world == null || chunkPos == null) {
            return false;
        }

        BlockPos normalizedPos = blockPos != null ? blockPos : new BlockPos(chunkPos.getStartX(), 0, chunkPos.getStartZ());
        SubstratePerturbation perturbation = new SubstratePerturbation(
            TensionTraceClock.getServerTick(),
            world,
            chunkPos,
            normalizedPos,
            player,
            type,
            detail,
            amount
        );
        PerturbationRecorder.record(perturbation);
        ExperimentLogger.logPerturbationEvent(world, perturbation);

        if (!ResearchConfig.isEnabled(type)) {
            if (UTDMod.LOGGER.isDebugEnabled()) {
                UTDMod.LOGGER.debug("[RESEARCH] Suppressed {} event: {}", type, perturbation);
            }
            return false;
        }

        double before = ChunkTensionManager.getLocalTension(world, chunkPos);
        // Inject as substrate impulse — no legacy ODE accumulation
        // Negative impulses are now allowed for sleep relief (reduces activation)
        ChunkTensionData data = ChunkTensionData.getServerState(world);
        data.addInstantaneousImpulse(chunkPos, amount);
        // Aspect vector exactly once for this local event (PORTAL/SLEEP/ENCHANT/…).
        applyAspectContributions(data, chunkPos, type, detail);
        recordLiveSemanticPerturbation(chunkPos, type, detail, amount, perturbation.eventId);
        // Note: The old reduceLocalTension legacy ODE has no substrate equivalent
        double after = ChunkTensionManager.getLocalTension(world, chunkPos);

        TensionLogger.log(
            TensionTraceClock.getServerTick(),
            type.name(),
            detail != null ? detail : type.name().toLowerCase(),
            amount,
            before,
            after,
            chunkPos,
            player,
            world
        );

        return true;
    }

    public static boolean applyMiningPerturbation(
        ServerWorld world,
        ChunkPos chunkPos,
        BlockPos blockPos,
        ServerPlayerEntity player,
        String blockId
    ) {
        if (world == null || chunkPos == null) {
            return false;
        }

        ChunkTensionManager.AppliedImpulse impulse = ChunkTensionManager.addMiningTension(world, chunkPos, blockId);

        // CAUSAL INSTRUMENTATION: log impulse injection into substrate
        UTDMod.LOGGER.info("[CAUSAL-CHAIN] ChunkTensionManager.addMiningTension tick={} chunk={},{} block={} effectiveMagnitude={}",
            TensionTraceClock.getServerTick(), chunkPos.x, chunkPos.z, blockId, impulse.effectiveMagnitude());

        SubstratePerturbation perturbation = new SubstratePerturbation(
            TensionTraceClock.getServerTick(),
            world,
            chunkPos,
            blockPos != null ? blockPos : new BlockPos(chunkPos.getStartX(), 0, chunkPos.getStartZ()),
            player,
            PerturbationType.MINING,
            blockId,
            impulse.effectiveMagnitude()
        );
        PerturbationRecorder.record(perturbation);
        ExperimentLogger.logPerturbationEvent(world, perturbation);

        if (!ResearchConfig.isEnabled(PerturbationType.MINING)) {
            if (UTDMod.LOGGER.isDebugEnabled()) {
                UTDMod.LOGGER.debug("[RESEARCH] Suppressed MINING event: {}", perturbation);
            }
            // CAUSAL INSTRUMENTATION: log rejection reason
            UTDMod.LOGGER.info("[CAUSAL-CHAIN] Perturbation rejected: MINING research disabled tick={} chunk={},{}",
                TensionTraceClock.getServerTick(), chunkPos.x, chunkPos.z);
            return false;
        }

        ExperimentLogger.logPerturbationApplied(
            perturbation.tick, world, chunkPos, PerturbationType.MINING, blockId,
            impulse.baseMagnitude(), impulse.rateMultiplier(), impulse.effectiveMagnitude()
        );

        applyAspectContributions(
            ChunkTensionData.getServerState(world), chunkPos, PerturbationType.MINING, blockId);
        recordLiveSemanticPerturbation(chunkPos, PerturbationType.MINING, blockId, impulse.effectiveMagnitude(), perturbation.eventId);

        // CAUSAL INSTRUMENTATION: log successful substrate input
        UTDMod.LOGGER.info("[CAUSAL-CHAIN] Mining perturbation accepted into substrate tick={} chunk={},{} magnitude={}",
            TensionTraceClock.getServerTick(), chunkPos.x, chunkPos.z, impulse.effectiveMagnitude());

        return true;
    }

    public static boolean applyForestryPerturbation(
        ServerWorld world,
        ChunkPos chunkPos,
        BlockPos blockPos,
        ServerPlayerEntity player,
        boolean matureTree
    ) {
        if (world == null || chunkPos == null) {
            return false;
        }

        SubstratePerturbation perturbation = new SubstratePerturbation(
            TensionTraceClock.getServerTick(),
            world,
            chunkPos,
            blockPos != null ? blockPos : new BlockPos(chunkPos.getStartX(), 0, chunkPos.getStartZ()),
            player,
            PerturbationType.FORESTRY,
            matureTree ? "mature_tree" : "sapling_tree",
            matureTree ? 0.0085 : 0.0055
        );
        PerturbationRecorder.record(perturbation);
        ExperimentLogger.logPerturbationEvent(world, perturbation);

        if (!ResearchConfig.isEnabled(PerturbationType.FORESTRY)) {
            if (UTDMod.LOGGER.isDebugEnabled()) {
                UTDMod.LOGGER.debug("[RESEARCH] Suppressed FORESTRY event: {}", perturbation);
            }
            return false;
        }

        ChunkTensionManager.AppliedImpulse impulse = ChunkTensionManager.addForestryTension(world, chunkPos, matureTree);
        String forestryDetail = matureTree ? "mature_tree" : "sapling_tree";
        ExperimentLogger.logPerturbationApplied(
            perturbation.tick, world, chunkPos, PerturbationType.FORESTRY,
            forestryDetail,
            impulse.baseMagnitude(), impulse.rateMultiplier(), impulse.effectiveMagnitude()
        );

        applyAspectContributions(
            ChunkTensionData.getServerState(world), chunkPos, PerturbationType.FORESTRY,
            forestryDetail);
        // One semantic record for the originating chunk (neighbor impulses are field effects,
        // not separate observed events). Correlate neighbors via subsequent snapshots.
        recordLiveSemanticPerturbation(chunkPos, PerturbationType.FORESTRY, forestryDetail,
            impulse.effectiveMagnitude(), perturbation.eventId);

        return true;
    }

    public static boolean applyCombatPerturbation(
        ServerWorld world,
        ChunkPos chunkPos,
        BlockPos blockPos,
        ServerPlayerEntity player,
        String entityType
    ) {
        if (world == null || chunkPos == null) {
            return false;
        }

        ChunkTensionManager.AppliedImpulse impulse = ChunkTensionManager.addSlaughterTension(world, chunkPos, entityType);
        
        SubstratePerturbation perturbation = new SubstratePerturbation(
            TensionTraceClock.getServerTick(),
            world,
            chunkPos,
            blockPos != null ? blockPos : new BlockPos(chunkPos.getStartX(), 0, chunkPos.getStartZ()),
            player,
            PerturbationType.COMBAT,
            entityType,
            impulse.effectiveMagnitude()
        );
        PerturbationRecorder.record(perturbation);
        ExperimentLogger.logPerturbationEvent(world, perturbation);

        if (!ResearchConfig.isEnabled(PerturbationType.COMBAT)) {
            if (UTDMod.LOGGER.isDebugEnabled()) {
                UTDMod.LOGGER.debug("[RESEARCH] Suppressed COMBAT event: {}", perturbation);
            }
            return false;
        }

        ExperimentLogger.logPerturbationApplied(
            perturbation.tick, world, chunkPos, PerturbationType.COMBAT, entityType,
            impulse.baseMagnitude(), impulse.rateMultiplier(), impulse.effectiveMagnitude()
        );

        applyAspectContributions(
            ChunkTensionData.getServerState(world), chunkPos, PerturbationType.COMBAT, entityType);
        recordLiveSemanticPerturbation(chunkPos, PerturbationType.COMBAT, entityType,
            impulse.effectiveMagnitude(), perturbation.eventId);

        return true;
    }

    /**
     * Single semantic-event boundary for live production paths. Gated by
     * {@link SemanticTelemetry#isEnabled()}; no-op when disabled (boolean check only).
     * Does not duplicate ExperimentLogger records.
     */
    /** Visible for focused telemetry unit tests; production callers use the apply* methods. */
    public static void recordLiveSemanticPerturbation(
        ChunkPos chunkPos,
        PerturbationType type,
        String detail,
        double magnitude,
        String eventId
    ) {
        if (!SemanticTelemetry.isEnabled() || chunkPos == null || type == null) {
            return;
        }
        Map<AspectType, Double> aspects = new EnumMap<>(AspectType.class);
        if (UTDConfig.modalEnabled) {
            double[] vec = AspectContributionTable.forPerturbationType(type, detail);
            for (AspectType a : AspectType.values()) {
                double v = vec[a.index];
                if (v != 0.0) {
                    aspects.put(a, v);
                }
            }
        }
        SemanticReplayEvent event = new SemanticReplayEvent(
            eventId,
            TensionTraceClock.getServerTick(),
            chunkPos.x,
            chunkPos.z,
            type.name(),
            detail != null ? detail : type.name().toLowerCase(),
            magnitude,
            aspects,
            EventProvenance.LIVE_UTD,
            "live_observed",
            false,
            null
        );
        SemanticTelemetry.recordPerturbation(event);
    }
}
