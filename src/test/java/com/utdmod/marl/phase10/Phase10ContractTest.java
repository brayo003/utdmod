package com.utdmod.marl.phase10;

import com.google.gson.JsonArray;
import com.google.gson.JsonObject;
import com.utdmod.marl.SkeletonActionContract;
import com.utdmod.marl.SkeletonAction;
import com.utdmod.marl.phase9.Phase9Channels;
import com.utdmod.marl.phase9.Phase9ObservationAdapter;
import com.utdmod.marl.phase9.Phase9ObservationContract;
import com.utdmod.marl.phase9.Phase9Environment;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.AfterEach;
import com.utdmod.core.TensionManager;
import com.utdmod.marl.comm.SkeletonContributionConfig;
import com.utdmod.marl.comm.SkeletonContributionService;
import com.utdmod.marl.comm.ContributionKind;
import net.minecraft.util.math.ChunkPos;
import java.util.List;
import java.util.Map;
import java.util.UUID;
import static org.junit.jupiter.api.Assertions.*;

class Phase10ContractTest {
    private static final UUID A = UUID.fromString("a1000000-0000-0000-0000-000000000001");
    private static final UUID B = UUID.fromString("b2000000-0000-0000-0000-000000000002");

    @AfterEach void resetGlobalTestState() {
        SkeletonContributionService.resetForTests();
        SkeletonContributionConfig.reset();
        TensionManager.resetMetrics();
    }

    private static JsonArray zeros(int n) {
        JsonArray a = new JsonArray(); for (int i = 0; i < n; i++) a.add(0.0); return a;
    }
    private static Phase10PolicyModel model() {
        JsonObject d = new JsonObject();
        d.addProperty("schema", Phase10ObservationContract.MODEL_SCHEMA);
        d.addProperty("schema_version", 1);
        d.addProperty("model_type", Phase10ObservationContract.MODEL_TYPE);
        d.addProperty("model_id", "phase10_test_shared"); d.addProperty("model_version", "v1");
        d.addProperty("observation_schema_id", Phase10ObservationContract.SCHEMA_ID);
        d.addProperty("action_schema_id", SkeletonActionContract.SCHEMA_ID);
        d.addProperty("observation_dimension", 91); d.addProperty("hidden_size", 1);
        d.addProperty("numeric_dtype", "float64"); d.addProperty("parameters_sha256", "test-hash");
        d.addProperty("selection_rationale", "test fixture");
        JsonObject meta = new JsonObject(); meta.addProperty("training_seed", 1); meta.addProperty("condition", "test");
        JsonObject output = new JsonObject();
        output.addProperty("method", "greedy_argmax_lowest_index_tie_break");
        JsonArray actionIds = new JsonArray();
        for (SkeletonAction action : SkeletonAction.values()) actionIds.add(action.name());
        output.add("action_ids", actionIds);
        d.add("metadata", meta); d.add("output_selection", output);
        d.add("input_offset", zeros(91)); d.add("input_scale", ones(91));
        JsonArray w1 = new JsonArray(); w1.add(zeros(91)); d.add("W1", w1); d.add("b1", zeros(1));
        JsonArray w2 = new JsonArray(); for (int i = 0; i < 7; i++) w2.add(zeros(1)); d.add("W2", w2);
        d.add("b2", zeros(7)); d.add("Wv", zeros(1)); d.add("bv", zeros(1));
        return Phase10PolicyModel.fromJson(d);
    }
    private static JsonArray ones(int n) {
        JsonArray a = new JsonArray(); for (int i = 0; i < n; i++) a.add(1.0); return a;
    }

    @Test
    void contractAppendsExactlySixOrderedPublicStageBitsAndPreservesPhase9Prefix() throws Exception {
        Phase9Environment env = new Phase9Environment("FULL", "default", 17L, 0);
        double[] ordinary = new double[18]; ordinary[14] = 0.6;
        var p9 = Phase9ObservationAdapter.sample(env.data(), 0, 0, 8.0, 8.0,
            env.tick(), ordinary, B, Phase9Channels.FULL);
        for (int stage = 0; stage < 6; stage++) {
            var p10 = Phase10ObservationAdapter.sample(env.data(), 0, 0, 8.0, 8.0,
                env.tick(), ordinary, B, Phase9Channels.FULL, stage);
            assertEquals(91, p10.dimension());
            assertArrayEquals(p9.features(), java.util.Arrays.copyOf(p10.features(), 85), 0.0);
            for (int i = 0; i < 6; i++) assertEquals(i == stage ? 1.0 : 0.0,
                p10.features()[85 + i], 0.0);
            assertEquals(env.data().getPublishedEpochId(), p10.publishedEpochId());
        }
    }

    @Test
    void stageSchedulerWaitsForPublishedContributionAndReceiverProvenance() {
        Phase10StageScheduler s = new Phase10StageScheduler("ep-1", A, B, 1L);
        assertEquals(Phase10StageScheduler.A_PRIVATE_SEND, s.context().stageId());
        assertEquals(A, s.context().eligibleAgentId());
        assertFalse(s.completeStage(new Phase10StageScheduler.StageEvidence("d", "x", true,
            true, true, true, false, 0L, 0L, false)));
        assertTrue(s.failed());

        s = new Phase10StageScheduler("ep-2", A, B, 1L);
        assertTrue(s.completeStage(new Phase10StageScheduler.StageEvidence("d0", "x0", true,
            true, true, true, true, 2L, 1L, false)));
        assertTrue(s.completeStage(new Phase10StageScheduler.StageEvidence("d1", "x1", true,
            true, true, false, false, 0L, 2L, false)));
        assertEquals(B, s.context().eligibleAgentId());
        assertFalse(s.completeStage(new Phase10StageScheduler.StageEvidence("d2", "x2", true,
            true, true, false, false, 2L, 1L, true)));
        assertTrue(s.failed(), "receiver cannot pass a stage with an observation older than publication");
    }

    @Test
    void learnedInferenceUses91FeaturesAndSevenActionSoftmax() {
        Phase10PolicyModel model = model();
        double[] f = new double[91]; f[90] = 1.0;
        Phase10Observation o = new Phase10Observation(f, 3L, 12L, 13L, B, 5,
            Phase9Channels.FULL, List.of(4L));
        Phase10InferenceResult result = Phase10Inference.infer(model, o);
        assertEquals(91, model.observationDimension());
        assertEquals(7, result.probabilities().length);
        assertEquals(1.0, java.util.Arrays.stream(result.probabilities()).sum(), 1e-12);
        assertEquals(0, result.action());
        assertTrue(Phase10PolicyCompatibilityReport.check(new Phase10MlpSkeletonPolicy(model)).compatible());
    }

    @Test
    void javaHeadlessEpisodeExecutesBothIndependentSendsAndPublishedReceives() throws Exception {
        Phase10Environment env = new Phase10Environment("FULL", "standard", 71L, 0);
        var reset = env.resetResult();
        int aBit = ((Number) reset.get("evaluator_bit_a")).intValue();
        int bBit = ((Number) reset.get("evaluator_bit_b")).intValue();
        int sendA = aBit == 1 ? 1 : 2;
        Map<String,Object> s0 = env.stepStage(sendA, 0);
        assertEquals(true, s0.get("contribution_accepted"));
        assertEquals(true, s0.get("published_contribution_present"));
        assertEquals("TARGET_INFORMATION",s0.get("contribution_category"));
        assertEquals(0.9,((Number)s0.get("contribution_magnitude")).doubleValue(),0.0);
        assertEquals(aBit==1?List.of(0,-1):List.of(0,1),s0.get("origin_chunk"));
        assertEquals(reset.get("agent_a_uuid"),s0.get("contributor_uuid"));
        long contributionA = ((Number) s0.get("contribution_id")).longValue();
        assertTrue(contributionA >= 0);
        env.stepStage(1, 0); // A returns
        int receiveA = aBit == 1 ? 1 : 2;
        Map<String,Object> s2 = env.stepStage(receiveA, 0);
        assertEquals(true, s2.get("a_to_b_correct"));
        assertTrue(((Number)s2.get("observation_epoch")).longValue()
            >= ((Number)s0.get("published_epoch")).longValue());
        assertTrue(((List<?>)s2.get("observed_contribution_ids")).contains(contributionA));
        env.stepStage(1, 0); // B returns
        Map<String,Object> s4 = env.stepStage(bBit == 1 ? 1 : 2, 0);
        assertEquals(true,s4.get("published_contribution_present"));
        long contributionB = ((Number) s4.get("contribution_id")).longValue();
        assertTrue(contributionB >= 0);
        Map<String,Object> s5 = env.stepStage(bBit == 1 ? 1 : 2, 0);
        assertEquals(true, s5.get("b_to_a_correct"));
        assertEquals(true, s5.get("episode_success"));
        assertTrue(((List<?>)s5.get("observed_contribution_ids")).contains(contributionB));
    }

    @Test
    void receiverOrdinaryFeaturesAreCueIndependentWhilePublishedSubstrateDiffers() throws Exception {
        long seed0=0,seed1=0;
        for(long seed=30100000;seed<30110000;seed++) {
            if(Phase10Environment.privateBit(seed,1)==0) {
                if(Phase10Environment.privateBit(seed,0)==0&&seed0==0)seed0=seed;
                if(Phase10Environment.privateBit(seed,0)==1&&seed1==0)seed1=seed;
            }
            if(seed0!=0&&seed1!=0)break;
        }
        Phase10Environment e0=new Phase10Environment("FULL","standard",seed0,0);
        Phase10Environment e1=new Phase10Environment("FULL","standard",seed1,0);
        e0.stepStage(2,0);e1.stepStage(1,0); // force A south vs north
        Map<String,Object> o0=e0.stepStage(1,0),o1=e1.stepStage(1,0); // same A return
        double[] f0=(double[])o0.get("next_observation"),f1=(double[])o1.get("next_observation");
        assertArrayEquals(java.util.Arrays.copyOf(f0,18),java.util.Arrays.copyOf(f1,18),0.0);
        assertNotEquals(f0[Phase9ObservationContract.utdFeatureIndex(1,2)],
            f1[Phase9ObservationContract.utdFeatureIndex(1,2)]);
        assertEquals(0.6,f0[14],0.0);assertEquals(0.6,f1[14],0.0);
    }

    @Test
    void publicationDelayUsesMeasuredFiveTickEpochBoundaries() throws Exception {
        int[] requested={0,1,2,4,8,16,24};
        int[] expected={1,5,5,5,10,20,25};
        for(int i=0;i<requested.length;i++) {
            Phase10Environment env=new Phase10Environment("FULL","standard",8100L+i,requested[i]);
            Map<String,Object> send=env.stepStage(1,requested[i]);
            assertEquals(expected[i],((Number)send.get("actual_publication_delay_ticks")).intValue());
            assertTrue(((Number)send.get("observation_epoch")).longValue()
                >= ((Number)send.get("published_epoch")).longValue());
        }
    }

    @Test
    void expiryConditionAcceptsEventButDoesNotClaimExpiredContributionWasPublished() throws Exception {
        Phase10Environment env=new Phase10Environment("EXPIRY_DECAY","standard",99117L,0);
        Map<String,Object> send=env.stepStage(1,0);
        assertEquals(true,send.get("contribution_accepted"));
        assertEquals(25,((Number)send.get("actual_publication_delay_ticks")).intValue());
        assertEquals(false,send.get("published_contribution_present"));
    }

    @Test
    void privateBitsAreBalancedAndIndependentAcrossSequentialSeeds() {
        int[][] counts=new int[2][2];int[][] joint=new int[2][2];
        for(long seed=10110000;seed<10114000;seed++) {
            int a=Phase10Environment.privateBit(seed,0),b=Phase10Environment.privateBit(seed,1);
            counts[0][a]++;counts[1][b]++;joint[a][b]++;
        }
        assertTrue(Math.abs(counts[0][0]-counts[0][1])<180);
        assertTrue(Math.abs(counts[1][0]-counts[1][1])<180);
        for(int a=0;a<2;a++)for(int b=0;b<2;b++)assertTrue(joint[a][b]>800);
    }

    @Test
    void spatialAblationsTransformPreservedAndPhase10PublishedSpatialChannels() throws Exception {
        Phase10Environment full=new Phase10Environment("FULL","standard",456789L,0);
        Phase10Environment scrambled=new Phase10Environment("SPATIALLY_SCRAMBLED","standard",456789L,0);
        int bit=((Number)full.resetResult().get("evaluator_bit_a")).intValue();
        int action=bit==1?1:2;
        full.stepStage(action,0);scrambled.stepStage(action,0);
        Map<String,Object> f=full.stepStage(1,0),s=scrambled.stepStage(1,0);
        double[] a=(double[])f.get("next_observation"),b=(double[])s.get("next_observation");
        assertArrayEquals(java.util.Arrays.copyOf(a,18),java.util.Arrays.copyOf(b,18),0.0);
        assertTrue(java.util.Arrays.mismatch(java.util.Arrays.copyOfRange(a,18,48),
            java.util.Arrays.copyOfRange(b,18,48))>=0,"legacy published spatial substrate must be remapped");
        assertTrue(java.util.Arrays.mismatch(java.util.Arrays.copyOfRange(a,55,85),
            java.util.Arrays.copyOfRange(b,55,85))>=0,"Phase 9 UTD spatial channels must be remapped");
    }
}
