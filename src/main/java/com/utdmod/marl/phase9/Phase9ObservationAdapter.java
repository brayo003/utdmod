package com.utdmod.marl.phase9;

import com.utdmod.marl.MinecraftObservation;
import com.utdmod.marl.MinecraftObservationAdapter;
import com.utdmod.marl.comm.ContributionKind;
import com.utdmod.marl.comm.SkeletonContribution;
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
 * Builds the 85-D Phase 9 observation from committed published substrate and published
 * contribution-ledger snapshots only. It never reads working substrate or working ledger
 * state and refuses to sample before the first published epoch.
 */
public final class Phase9ObservationAdapter {
    private Phase9ObservationAdapter() {}

    public static Phase9Observation sample(ChunkTensionData data, int chunkX, int chunkZ,
                                           double entityX, double entityZ, long sampledServerTick,
                                           double[] combatFeatures18, UUID receiverId,
                                           Phase9Channels channels) {
        if (data == null) {
            throw new Phase9ObservationException(Phase9ObservationException.Reason.NULL_DATA,
                "ChunkTensionData is null");
        }
        if (channels == null) {
            throw new Phase9ObservationException(Phase9ObservationException.Reason.INVALID_ARGUMENT,
                "channels are null");
        }
        if (combatFeatures18 == null
            || combatFeatures18.length != Phase9ObservationContract.ORDINARY_DIMENSION) {
            throw new Phase9ObservationException(
                Phase9ObservationException.Reason.INVALID_COMBAT_FEATURES,
                "ordinary observation must have 18 finite features");
        }
        for (double value : combatFeatures18) {
            if (!Double.isFinite(value)) {
                throw new Phase9ObservationException(Phase9ObservationException.Reason.NON_FINITE_VALUE,
                    "non-finite ordinary feature");
            }
        }
        long publishedEpoch = data.getPublishedEpochId();
        Map<ChunkPos, SubstrateState> published = data.getPublishedSubstrateView();
        if (publishedEpoch <= 0L) {
            throw new Phase9ObservationException(
                Phase9ObservationException.Reason.NO_PUBLISHED_EPOCH,
                "no substrate epoch has been published yet (publishedEpochId=" + publishedEpoch + ")");
        }
        if (published == null) {
            throw new Phase9ObservationException(
                Phase9ObservationException.Reason.NULL_PUBLISHED_VIEW,
                "published substrate view is null");
        }

        // Reuse the frozen Phase 1 adapter so the 32-D published substrate slice keeps its
        // exact semantics. The epoch check above guarantees this is a committed view, not the
        // startup working-state fallback.
        MinecraftObservation base = MinecraftObservationAdapter.sample(
            data, chunkX, chunkZ, entityX, entityZ, sampledServerTick);
        double[] features = new double[Phase9ObservationContract.FULL_DIMENSION];
        if (channels.ordinaryEnabled()) {
            System.arraycopy(combatFeatures18, 0, features,
                Phase9ObservationContract.ORDINARY_OFFSET,
                Phase9ObservationContract.ORDINARY_DIMENSION);
        }
        if (channels.substrateEnabled()) {
            System.arraycopy(base.features(), 0, features,
                Phase9ObservationContract.SUBSTRATE_OFFSET,
                Phase9ObservationContract.SUBSTRATE_DIMENSION);
            for (int b = 0; b < Phase9ObservationContract.PRESENCE_DIMENSION; b++) {
                features[Phase9ObservationContract.PRESENCE_OFFSET + b] =
                    base.chunkPresent(b) ? 1.0 : 0.0;
            }
        }

        long publishedTick = data.getPublishedTick();
        Set<Long> observedIds = new LinkedHashSet<>();
        for (int block = 0; block < Phase9ObservationContract.UTD_BLOCKS; block++) {
            int[] offset = Phase9ObservationContract.BLOCK_CHUNK_OFFSETS[block];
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
            features[Phase9ObservationContract.utdFeatureIndex(block, 0)] =
                channels.substrateEnabled() ? activation : 0.0;
            features[Phase9ObservationContract.utdFeatureIndex(block, 1)] =
                channels.substrateEnabled() ? memory : 0.0;
            features[Phase9ObservationContract.utdFeatureIndex(block, 2)] =
                channels.ledgerEnabled() ? total : 0.0;
            features[Phase9ObservationContract.utdFeatureIndex(block, 3)] =
                channels.ledgerEnabled() ? threat : 0.0;
            features[Phase9ObservationContract.utdFeatureIndex(block, 4)] =
                channels.ledgerEnabled() ? target : 0.0;
            features[Phase9ObservationContract.utdFeatureIndex(block, 5)] =
                channels.ledgerEnabled() ? engagement : 0.0;
        }
        for (double value : features) {
            if (!Double.isFinite(value)) {
                throw new Phase9ObservationException(Phase9ObservationException.Reason.NON_FINITE_VALUE,
                    "non-finite Phase 9 observation feature");
            }
        }
        List<Long> observed = new ArrayList<>(observedIds);
        return new Phase9Observation(Phase9ObservationContract.SCHEMA_ID, features,
            publishedEpoch, publishedTick, sampledServerTick, chunkX, chunkZ, entityX, entityZ,
            channels.substrateEnabled() ? base.chunkPresenceMask() : 0, receiverId, channels,
            observed);
    }

    private static double finiteOrZero(double value, String name) {
        if (!Double.isFinite(value)) {
            throw new Phase9ObservationException(Phase9ObservationException.Reason.NON_FINITE_VALUE,
                "non-finite published substrate " + name + ": " + value);
        }
        return value;
    }
}
