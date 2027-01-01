package com.utdmod.marl.phase9;

import com.utdmod.marl.SkeletonAction;
import com.utdmod.marl.comm.SkeletonContributionConfig;
import com.utdmod.tension.ChunkTensionData;
import net.minecraft.util.math.ChunkPos;
import org.junit.jupiter.api.Test;

import java.util.ArrayList;
import java.util.Arrays;
import java.util.List;
import java.util.UUID;

import static org.junit.jupiter.api.Assertions.*;

class Phase9ObservationCausalTest {

    private static double[] zerosCombat() {
        return new double[Phase9ObservationContract.ORDINARY_DIMENSION];
    }

    @Test
    void schemaAndChannelLayoutAreAdditiveAndExplICIT() {
        assertEquals(85, Phase9ObservationContract.FULL_DIMENSION);
        assertEquals(0, Phase9ObservationContract.ORDINARY_OFFSET);
        assertEquals(18, Phase9ObservationContract.SUBSTRATE_OFFSET);
        assertEquals(32, Phase9ObservationContract.SUBSTRATE_DIMENSION);
        assertEquals(5, Phase9ObservationContract.PRESENCE_DIMENSION);
        assertEquals(30, Phase9ObservationContract.UTD_DIMENSION);
        assertEquals(55 + 5 * 6, Phase9ObservationContract.FULL_DIMENSION);
        assertEquals(55, Phase9ObservationContract.utdFeatureIndex(0, 0));
        assertEquals(84, Phase9ObservationContract.utdFeatureIndex(4, 5));
        assertEquals("full", Phase9Channels.FULL.label());
        assertEquals("ordinary_only", Phase9Channels.ORDINARY_ONLY.label());
        assertEquals("ledger_only", Phase9Channels.LEDGER_ONLY.label());
        assertEquals("substrate_only", Phase9Channels.SUBSTRATE_ONLY.label());
    }

    @Test
    void adapterRefusesStartupWorkingStateFallback() {
        ChunkTensionData fresh = new ChunkTensionData();
        Phase9ObservationException ex = assertThrows(Phase9ObservationException.class,
            () -> Phase9ObservationAdapter.sample(fresh, 0, 0, 8.0, 8.0, 1L,
                zerosCombat(), UUID.randomUUID(), Phase9Channels.FULL));
        assertEquals(Phase9ObservationException.Reason.NO_PUBLISHED_EPOCH, ex.reason());
    }

    @Test
    void sampleReadsPublishedSnapshotOnlyNotWorkingState() throws Exception {
        Phase9Environment env = new Phase9Environment("FULL", "default", 12345L, 0);
        Phase9Observation before = Phase9ObservationAdapter.sample(env.data(), 0, 0,
            8.0, 8.0, env.tick(), zerosCombat(), env.receiverId(), Phase9Channels.FULL);
        // Mutate working impulse without integrating/publishing.
        env.data().addInstantaneousImpulse(new ChunkPos(0, 0), 0.9);
        Phase9Observation after = Phase9ObservationAdapter.sample(env.data(), 0, 0,
            8.0, 8.0, env.tick(), zerosCombat(), env.receiverId(), Phase9Channels.FULL);
        assertTrue(before.publishedStateOnly());
        assertTrue(after.publishedStateOnly());
        assertEquals(env.data().getPublishedEpochId(), after.publishedEpochId());
        // Working impulse must not leak into published activation/memory/UTD channels.
        assertEquals(0.0, after.features()[Phase9ObservationContract.SUBSTRATE_OFFSET], 0.0);
        assertEquals(0.0, after.features()[Phase9ObservationContract.utdFeatureIndex(0, 0)], 0.0);
        // Local in-chunk position at (8,8) is 0.5/0.5; baseline/resistance may be legitimate
        // published constants, so assert exact equality to the pre-impulse sample.
        assertEquals(0.5, after.features()[Phase9ObservationContract.SUBSTRATE_OFFSET + 30], 1e-12);
        assertEquals(0.5, after.features()[Phase9ObservationContract.SUBSTRATE_OFFSET + 31], 1e-12);
        assertArrayEquals(before.features(), after.features(), 1e-12);
    }

    @Test
    void channelsAreIndependentlyAblatableAndPublishedLedgerIsSpatial() throws Exception {
        Phase9Environment env = new Phase9Environment("FULL", "default", 12345L, 0);
        env.stepSender(SkeletonAction.APPROACH.id()); // A moves east and contributes there
        int tick = (int) env.tick();
        Phase9Observation full = Phase9ObservationAdapter.sample(env.data(), 0, 0,
            8.0, 8.0, tick, zerosCombat(), env.receiverId(), Phase9Channels.FULL);
        Phase9Observation ordinary = Phase9ObservationAdapter.sample(env.data(), 0, 0,
            8.0, 8.0, tick, zerosCombat(), env.receiverId(), Phase9Channels.ORDINARY_ONLY);
        Phase9Observation ledgerOnly = Phase9ObservationAdapter.sample(env.data(), 0, 0,
            8.0, 8.0, tick, zerosCombat(), env.receiverId(), Phase9Channels.LEDGER_ONLY);
        Phase9Observation substrateOnly = Phase9ObservationAdapter.sample(env.data(), 0, 0,
            8.0, 8.0, tick, zerosCombat(), env.receiverId(), Phase9Channels.SUBSTRATE_ONLY);
        assertFalse(full.observedContributionIds().isEmpty());
        assertFalse(ledgerOnly.observedContributionIds().isEmpty());
        assertTrue(substrateOnly.observedContributionIds().isEmpty());
        // ordinary_only zeroes all substrate, presence and UTD channels.
        for (int i = Phase9ObservationContract.SUBSTRATE_OFFSET;
             i < Phase9ObservationContract.FULL_DIMENSION; i++) {
            assertEquals(0.0, ordinary.features()[i]);
        }
        // ledger_only carries ledger contribution magnitudes but no substrate activation.
        double eTarget = ledgerOnly.features()[Phase9ObservationContract.utdFeatureIndex(4, 4)];
        assertTrue(eTarget > 0.0);
        assertEquals(0.0, ledgerOnly.features()[Phase9ObservationContract.SUBSTRATE_OFFSET]);
        assertEquals(0.0, ledgerOnly.features()[Phase9ObservationContract.utdFeatureIndex(4, 0)]);
        // substrate_only carries published activation but no ledger magnitudes.
        double eAct = substrateOnly.features()[Phase9ObservationContract.utdFeatureIndex(4, 0)];
        assertTrue(eAct > 0.0);
        assertEquals(0.0, substrateOnly.features()[Phase9ObservationContract.utdFeatureIndex(4, 4)]);
        // SELF propagated and E origin both visible in full.
        assertTrue(full.features()[Phase9ObservationContract.utdFeatureIndex(0, 4)] > 0.0);
        assertTrue(full.features()[Phase9ObservationContract.utdFeatureIndex(4, 4)] > 0.0);
    }

    @Test
    void spatialReversalScramblingFrozenAndExpiryBreakSpatialSignal() throws Exception {
        long seed = 12345;
        int guard = 0;
        while (new Phase9Environment("FULL", "default", seed, 0).hiddenBit() != 0 && guard++ < 100) seed++;
        Phase9Environment full = new Phase9Environment("FULL", "default", seed, 0);
        full.stepSender(SkeletonAction.APPROACH.id());
        int eIdx = Phase9ObservationContract.utdFeatureIndex(4, 4);
        int wIdx = Phase9ObservationContract.utdFeatureIndex(3, 4);
        Phase9Observation base = Phase9ObservationAdapter.sample(full.data(), 0, 0, 8.0, 8.0,
            (int) full.tick(), zerosCombat(), full.receiverId(), Phase9Channels.FULL);
        assertTrue(base.features()[eIdx] > 0.0);
        assertEquals(0.0, base.features()[wIdx]);

        Phase9Environment rev = new Phase9Environment("SPATIAL_REVERSAL", "default", seed, 0);
        var revRes = rev.step(SkeletonAction.APPROACH.id(), SkeletonAction.APPROACH.id());
        @SuppressWarnings("unchecked")
        List<Number> revTargets = (List<Number>) ((java.util.Map<String, Object>) revRes.get("diagnostics")).get("utd_block_target");
        assertEquals(0.0, revTargets.get(4).doubleValue());
        assertTrue(revTargets.get(3).doubleValue() > 0.0);

        Phase9Environment scrambled = new Phase9Environment("SPATIALLY_SCRAMBLED", "default", seed, 0);
        var scrRes = scrambled.step(SkeletonAction.APPROACH.id(), SkeletonAction.APPROACH.id());
        @SuppressWarnings("unchecked")
        List<Number> scrTargets = (List<Number>) ((java.util.Map<String, Object>) scrRes.get("diagnostics")).get("utd_block_target");
        assertTrue(scrTargets.get(2).doubleValue() > 0.0); // E->S mapping
        assertEquals(0.0, scrTargets.get(4).doubleValue());

        Phase9Environment frozen = new Phase9Environment("FROZEN_SUBSTRATE", "default", seed, 0);
        var frzRes = frozen.step(SkeletonAction.APPROACH.id(), SkeletonAction.APPROACH.id());
        assertEquals(1L, ((Number) frzRes.get("published_epoch_id")).longValue());
        assertEquals(0, ((Number) frzRes.get("ledger_published_count")).intValue());
        @SuppressWarnings("unchecked")
        List<Number> frzTargets = (List<Number>) ((java.util.Map<String, Object>) frzRes.get("diagnostics")).get("utd_block_target");
        for (Number n : frzTargets) assertEquals(0.0, n.doubleValue());

        Phase9Environment expiry = new Phase9Environment("EXPIRY_DECAY", "default", seed, 0);
        var expRes = expiry.step(SkeletonAction.APPROACH.id(), SkeletonAction.APPROACH.id());
        assertTrue(((Number) expRes.get("ledger_expired_count")).intValue() > 0);
        assertEquals(0, ((Number) expRes.get("ledger_published_count")).intValue());
    }

    @Test
    void bundledLearnedPolicyUsesSubstrateCausallyInJavaEnvironment() throws Exception {
        Phase9PolicyModel model = Phase9PolicyModel.loadBundled();
        Phase9MlpSkeletonPolicy policy = new Phase9MlpSkeletonPolicy(model);
        List<Long> seeds = new ArrayList<>();
        for (long s = 9400000L; seeds.size() < 40; s++) seeds.add(s);
        int fullSuccess = 0;
        int ordinarySuccess = 0;
        for (long seed : seeds) {
            Phase9Environment full = new Phase9Environment("FULL", "default", seed, 0);
            var resetFull = full.resetResult();
            double[] aObs = (double[]) resetFull.get("a_obs");
            Phase9Observation aObsObj = new Phase9Observation(Phase9ObservationContract.SCHEMA_ID,
                aObs, 1L, 4L, 4L, 0, 0, 8.0, 8.0, 31, full.senderId(),
                Phase9Channels.FULL, List.of());
            int aAction = policy.decide(aObsObj, 4L).requestedAction().id();
            var aRes = full.stepSender(aAction);
            double[] bObs = (double[]) aRes.get("b_obs");
            Phase9Observation bObsObj = new Phase9Observation(Phase9ObservationContract.SCHEMA_ID,
                bObs, (Long) aRes.get("published_epoch_id"), (Long) aRes.get("published_tick"),
                full.tick(), 0, 0, 8.0, 8.0, 31, full.receiverId(),
                Phase9Channels.FULL, List.of());
            int bAction = policy.decide(bObsObj, full.tick()).requestedAction().id();
            var out = full.stepReceiver(bAction);
            if (Boolean.TRUE.equals(out.get("b_correct"))) fullSuccess++;

            Phase9Environment ordinary = new Phase9Environment("ORDINARY_ONLY", "default", seed, 0);
            var resetOrd = ordinary.resetResult();
            int aActionOrd = policy.decide(new Phase9Observation(Phase9ObservationContract.SCHEMA_ID,
                (double[]) resetOrd.get("a_obs"), 1L, 4L, 4L, 0, 0, 8.0, 8.0, 31,
                ordinary.senderId(), Phase9Channels.FULL, List.of()), 4L).requestedAction().id();
            var aResOrd = ordinary.stepSender(aActionOrd);
            Phase9Observation bOrdObj = new Phase9Observation(Phase9ObservationContract.SCHEMA_ID,
                (double[]) aResOrd.get("b_obs"), (Long) aResOrd.get("published_epoch_id"),
                (Long) aResOrd.get("published_tick"), ordinary.tick(), 0, 0, 8.0, 8.0, 31,
                ordinary.receiverId(), Phase9Channels.ORDINARY_ONLY, List.of());
            int bOrdAction = policy.decide(bOrdObj, ordinary.tick()).requestedAction().id();
            var outOrd = ordinary.stepReceiver(bOrdAction);
            if (Boolean.TRUE.equals(outOrd.get("b_correct"))) ordinarySuccess++;
        }
        System.out.println("Phase9 Java bundled policy full=" + fullSuccess + "/40 ordinary="
            + ordinarySuccess + "/40");
        assertTrue(fullSuccess >= 38, "FULL condition should succeed: " + fullSuccess + "/40");
        assertTrue(ordinarySuccess <= 30, "ORDINARY_ONLY should be near chance: " + ordinarySuccess + "/40");
        assertTrue(fullSuccess - ordinarySuccess >= 10);
    }
}
