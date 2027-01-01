package com.utdmod.marl.phase10;

import com.utdmod.marl.phase9.Phase9ObservationAdapter;
import com.utdmod.marl.phase9.Phase9ObservationContract;
import com.utdmod.marl.phase9.Phase9Observation;
import com.utdmod.marl.phase9.Phase9ObservationAdapter;
import com.utdmod.marl.phase9.Phase9ObservationContract;
import com.utdmod.marl.phase9.Phase9Channels;
import com.utdmod.marl.phase9.Phase9ObservationAdapter;
import com.utdmod.marl.phase9.Phase9ObservationAdapter;
import com.utdmod.marl.phase9.Phase9ObservationAdapter;
import com.utdmod.marl.phase9.Phase9ObservationAdapter;
import com.utdmod.marl.phase9.Phase9Channels;
import com.utdmod.tension.ChunkTensionData;
import com.utdmod.tension.SubstrateState;
import net.minecraft.util.math.ChunkPos;

import java.util.ArrayList;
import java.util.LinkedHashSet;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.UUID;

/**
 * Builds the 91-D Phase 10 observation from committed published substrate and published
 * contribution-ledger snapshots only. It never reads working substrate or working ledger
 * state and refuses to sample before the first published epoch.
 *
 * <p>Layout (91-D) preserves the exact first 85 Phase 9 features in their original
 * positions and appends six public stage indicators at indices 85–90, one-hot per
 * stage. Stage indicators contain no private cue values or sender action information.
 */
public final class Phase10ObservationAdapter {
    private Phase10ObservationAdapter() {}

    /**
     * Sample a 91-D Phase 10 observation from the provided data. First 85 features are
     * built exactly as Phase9ObservationAdapter does (ordinary 18-D + 32-D substrate + 5
     * presence + 30-D UTD/ledger). The final 6 features are one-hot stage indicators:
     * stage bit = 1 at the current stage index, 0 elsewhere. The current stage must be
     * supplied externally because it is determined by the experiment scheduler, not by
     * observation content.
     *
     * @param data           the ChunkTensionData (must have a published epoch)
     * @param chunkX         observing entity's chunk X
     * @param chunkZ         observing entity's chunk Z
     * @param entityX        observing entity's X position
     * @param entityZ        observing entity's Z position
     * @param sampledServerTick current server tick
     * @param combatFeatures18 18-D ordinary features (Phase 9 contract)
     * @param receiverId     receiver UUID (may be null; own contribution excluded)
     * @param channels       channel enable flags (ordinary/substrate/ledger) per observation mode
     * @param currentStage   the current public stage index 0..5 (used for stage indicator)
     * @return 91-D Phase 10 observation
     */
    public static Phase10Observation sample(ChunkTensionData data, int chunkX, int chunkZ,
                                           double entityX, double entityZ, long sampledServerTick,
                                           double[] combatFeatures18, UUID receiverId,
                                           Phase9Channels channels, int currentStage) {
        if (data == null) {
            throw new Phase10ObservationException(Phase10ObservationException.Reason.NULL_DATA,
                "ChunkTensionData is null");
        }
        if (channels == null) {
            throw new Phase10ObservationException(Phase10ObservationException.Reason.INVALID_ARGUMENT,
                "channels are null");
        }
        if (combatFeatures18 == null
            || combatFeatures18.length != Phase9ObservationContract.ORDINARY_DIMENSION) {
            throw new Phase10ObservationException(
                Phase10ObservationException.Reason.INVALID_COMBAT_FEATURES,
                "ordinary observation must have 18 finite features");
        }
        for (double value : combatFeatures18) {
            if (!Double.isFinite(value)) {
                throw new Phase10ObservationException(Phase10ObservationException.Reason.NON_FINITE_VALUE,
                    "non-finite ordinary feature");
            }
        }
        long publishedEpoch = data.getPublishedEpochId();
        Map<ChunkPos, SubstrateState> published = data.getPublishedSubstrateView();
        if (publishedEpoch <= 0L) {
            throw new Phase10ObservationException(
                Phase10ObservationException.Reason.NO_PUBLISHED_EPOCH,
                "no substrate epoch has been published yet (publishedEpochId=" + publishedEpoch + ")");
        }
        if (published == null) {
            throw new Phase10ObservationException(
                Phase10ObservationException.Reason.NULL_PUBLISHED_VIEW,
                "published substrate view is null");
        }

        // Reuse the frozen Phase 9 adapter so the 85-D preserved base keeps its exact semantics.
        // The epoch check above guarantees this is a committed view, not the startup working-state fallback.
        Phase9Observation base = Phase9ObservationAdapter.sample(data, chunkX, chunkZ,
            entityX, entityZ, sampledServerTick, combatFeatures18, receiverId, Phase9Channels.FULL);

        // Build the 85-D preserved base that Phase 9 observation uses.
        double[] baseFeatures = base.features(); // 85 features
        // Construct the 91-D output array.
        double[] features = new double[Phase10ObservationContract.FULL_DIMENSION_V];

        // Copy first 85 features exactly: ordinary (0..17) + substrate (18..49) + presence (50..54) + UTD (55..84).
        // We must preserve the Phase 9 ordering exactly, not use slice copies that rearrange.
        // Since baseFeatures is already 85-D, copy it at offset 0.
        System.arraycopy(baseFeatures, 0, features, 0, Phase10ObservationContract.ORDINARY_DIMENSION + Phase10ObservationContract.SUBSTRATE_DIMENSION
            + Phase10ObservationContract.PRESENCE_DIMENSION + Phase10ObservationContract.UTD_DIMENSION);

        // Stage indicators at 85..90: one-hot at currentStage, 0 elsewhere.
        for (int s = 0; s < Phase10ObservationContract.STAGE_INDICATOR_COUNT; s++) {
            features[Phase10ObservationContract.stageFeatureIndex(s)] = (s == currentStage) ? 1.0 : 0.0;
        }

        long publishedTick = data.getPublishedTick();
        Set<Long> observedIds = new LinkedHashSet<>();
        for (int block = 0; block < Phase10ObservationContract.UTD_BLOCKS; block++) {
            int[] offset = Phase10ObservationContract.BLOCK_CHUNK_OFFSETS[block];
            ChunkPos cpos = new ChunkPos(chunkX + offset[0], chunkZ + offset[1]);
            SubstrateState state = published.get(cpos);
            double activation = 0.0;
            double memory = 0.0;
            if (state != null) {
                activation = finiteOrZero(state.getActivation(), "activation");
                memory = finiteOrZero(state.getMemory(), "memory");
            }
            double total = 0.0;
            double threat = 0.0;
            double target = 0.0;
            double engagement = 0.0;
            if (channels.ledgerEnabled()) {
                for (SkeletonContribution entry : data.getPublishedSkeletonContributions(cpos)) {
                    if (!entry.isPublished()) continue;
                    if (entry.epochId() <= 0L || entry.epochId() > publishedEpoch) continue;
                    if (entry.isStale(sampledServerTick)) continue;
                    if (receiverId != null && receiverId.equals(entry.contributorId())) continue;
                    observedIds.add(entry.ledgerId());
                    double magnitude = Math.max(0.0, entry.magnitude());
                    if (!Double.isFinite(magnitude)) continue;
                    total += magnitude;
                    ContributionKind kind = entry.kind();
                    if (kind == ContributionKind.THREAT_DETECTED
                        || kind == ContributionKind.LOCAL_DANGER) {
                        threat += magnitude;
                    } else if (kind == ContributionKind.TARGET_INFORMATION) {
                        target += magnitude;
                    } else if (kind == ContributionKind.ENGAGEMENT_ACTIVE
                        || kind == ContributionKind.ENGAGEMENT_RELEASED) {
                        engagement += magnitude;
                    }
                }
            }
            features[Phase10ObservationContract.utdFeatureIndex(block, 0)] =
                channels.substrateEnabled() ? activation : 0.0;
            features[Phase10ObservationContract.utdFeatureIndex(block, 1)] =
                channels.substrateEnabled() ? memory : 0.0;
            features[Phase10ObservationContract.utdFeatureIndex(block, 2)] =
                channels.ledgerEnabled() ? total : 0.0;
            features[Phase10ObservationContract.utdFeatureIndex(block, 3)] =
                channels.ledgerEnabled() ? threat : 0.0;
            features[Phase10ObservationContract.utdFeatureIndex(block, 4)] =
                channels.ledgerEnabled() ? target : 0.0;
            features[Phase10ObservationContract.utdFeatureIndex(block, 5)] =
                channels.ledgerEnabled() ? engagement : 0.0;
        }
        for (double value : features) {
            if (!Double.isFinite(value)) {
                throw new Phase10ObservationException(Phase10ObservationException.Reason.NON_FINITE_VALUE,
                    "non-finite Phase 10 observation feature");
            }
        }
        List<Long> observed = new ArrayList<>(observedIds);
        return new Phase10Observation(Phase10ObservationContract.SCHEMA_ID, features,
            publishedEpoch, publishedTick, sampledServerTick, chunkX, chunkZ, entityX, entityZ,
            channels.substrateEnabled() ? base.chunkPresenceMask() : 0, receiverId,
            channels, observed);
    }

    private static double finiteOrZero(double value, String name) {
        if (!Double.isFinite(value)) {
            throw new Phase10ObservationException(Phase10ObservationException.Reason.NON_FINITE_VALUE,
                "non-finite published substrate " + name + ": " + value);
        }
        return value;
    }
}
