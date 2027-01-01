package com.utdmod.marl.comm;

import com.utdmod.marl.SkeletonAction;
import com.utdmod.marl.SkeletonActionContext;
import com.utdmod.tension.ChunkTensionData;
import com.utdmod.tension.SubstrateState;
import net.minecraft.util.math.ChunkPos;

import java.util.ArrayList;
import java.util.List;
import java.util.Map;
import java.util.UUID;

/**
 * Deterministic, independently switchable coordination layer. It consumes only the
 * published contribution ledger and published substrate snapshot; it has no direct
 * skeleton-to-skeleton channel. Ordinary policy inference is always executed first and
 * remains recorded on every decision.
 */
public final class SkeletonCoordinationLayer {
    private static final Map<ContributionKind, Double> KIND_WEIGHTS = Map.of(
        ContributionKind.THREAT_DETECTED, 1.0,
        ContributionKind.TARGET_INFORMATION, 0.8,
        ContributionKind.ENGAGEMENT_ACTIVE, 1.0,
        ContributionKind.LOCAL_DANGER, 1.2,
        ContributionKind.ENGAGEMENT_RELEASED, 0.3);

    private SkeletonCoordinationLayer() {}

    public static double kindWeight(ContributionKind kind) {
        return kind == null ? 0.0 : KIND_WEIGHTS.getOrDefault(kind, 0.5);
    }

    public static CoordinationEvaluation evaluate(ChunkTensionData data, UUID receiverId,
                                                   ChunkPos receiverChunk, long tick,
                                                   SkeletonActionContext context) {
        if (data == null || receiverChunk == null) {
            return new CoordinationEvaluation(false, "NO_SUBSTRATE_DATA", null, null,
                0.0, 0.0, 0L, 0L, 0.0, false, List.of());
        }
        long publishedEpoch = data.getPublishedEpochId();
        long publishedTick = data.getPublishedTick();
        Map<ChunkPos, SubstrateState> publishedSubstrate = data.getPublishedSubstrateView();
        SubstrateState state = publishedSubstrate == null ? null : publishedSubstrate.get(receiverChunk);
        boolean substratePresent = state != null;
        double activation = state == null ? 0.0 : state.getActivation();
        if (!Double.isFinite(activation)) activation = 0.0;

        List<SkeletonContribution> observed = new ArrayList<>();
        for (SkeletonContribution entry : data.getPublishedSkeletonContributions(receiverChunk)) {
            if (!entry.isPublished() || entry.isStale(tick)) continue;
            if (entry.epochId() <= 0L || entry.epochId() > publishedEpoch) continue;
            if (entry.receiverId() != null && !entry.receiverId().equals(receiverId)) continue;
            observed.add(entry);
        }

        double rawSalience = 0.0;
        ContributionKind dominantKind = null;
        double dominantScore = 0.0;
        for (SkeletonContribution entry : observed) {
            if (entry.contributorId() != null && entry.contributorId().equals(receiverId)) continue;
            double score = Math.max(0.0, entry.magnitude()) * kindWeight(entry.kind());
            rawSalience += score;
            if (score > dominantScore) {
                dominantScore = score;
                dominantKind = entry.kind();
            }
        }
        double substrateFactor = 1.0 + Math.min(1.0, Math.max(0.0, activation));
        double salience = rawSalience * substrateFactor;

        if (!SkeletonContributionConfig.coordinationEnabled) {
            return new CoordinationEvaluation(false, "COORDINATION_DISABLED", null,
                dominantKind == null ? null : dominantKind.name(),
                salience, rawSalience, publishedEpoch, publishedTick, activation,
                substratePresent, observed);
        }
        if (!substratePresent) {
            return new CoordinationEvaluation(false, "PUBLISHED_SUBSTRATE_UNAVAILABLE", null,
                dominantKind == null ? null : dominantKind.name(),
                salience, rawSalience, publishedEpoch, publishedTick, activation,
                false, observed);
        }
        if (dominantKind == null || rawSalience <= 0.0
            || salience < SkeletonContributionConfig.coordinationThreshold) {
            return new CoordinationEvaluation(false, "BELOW_THRESHOLD", null,
                dominantKind == null ? null : dominantKind.name(),
                salience, rawSalience, publishedEpoch, publishedTick, activation,
                true, observed);
        }

        SkeletonAction recommended = recommend(dominantKind, context);
        if (recommended == null) {
            return new CoordinationEvaluation(false, "NO_EXECUTABLE_ACTION", null,
                dominantKind.name(), salience, rawSalience, publishedEpoch, publishedTick,
                activation, true, observed);
        }
        return new CoordinationEvaluation(true, "SALIENCE_ABOVE_THRESHOLD", recommended,
            dominantKind.name(), salience, rawSalience, publishedEpoch, publishedTick,
            activation, true, observed);
    }

    private static SkeletonAction recommend(ContributionKind dominant,
                                            SkeletonActionContext ctx) {
        if (ctx == null) return null;
        boolean canMove = ctx.navigationAvailable() && !ctx.vanillaGoalOwnsNavigation();
        boolean canAim = ctx.hasTarget() && ctx.hasLineOfSight() && ctx.hasBow()
            && !ctx.vanillaUsingItem();
        switch (dominant) {
            case LOCAL_DANGER:
            case THREAT_DETECTED:
            case ENGAGEMENT_ACTIVE:
                if (canMove) return SkeletonAction.RETREAT;
                if (canAim) return SkeletonAction.AIM;
                return null;
            case TARGET_INFORMATION:
                if (ctx.hasTarget() && canMove) return SkeletonAction.APPROACH;
                if (canAim) return SkeletonAction.AIM;
                return null;
            case ENGAGEMENT_RELEASED:
                return SkeletonAction.HOLD;
            default:
                return null;
        }
    }
}
