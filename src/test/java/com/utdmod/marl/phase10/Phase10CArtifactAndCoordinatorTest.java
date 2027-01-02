package com.utdmod.marl.phase10;

import static org.junit.jupiter.api.Assertions.*;

import java.nio.file.Path;
import java.nio.file.Files;
import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.List;
import java.util.UUID;
import com.google.gson.JsonArray;
import com.google.gson.JsonObject;
import com.google.gson.JsonParser;
import org.junit.jupiter.api.Test;

class Phase10CArtifactAndCoordinatorTest {
    private static final Path ROOT = Path.of("simulation_lab/marl_phase10b_reverse_relay_diagnosis/decision_boundary_recovery");
    private static final String A_HASH = "f04e794f5528f51a426b74760606214d723803797c27a3b80ad3ca9990c83758";
    private static final String B_HASH = "2c60698ae3d54c504d52b345fe112f25a75d8fd591ad039383c0aaa1419c16a2";

    @Test void loadsBothFrozenCandidatesOnlyWithTheirExactHashes() {
        var a = Phase10PolicyModel.loadVerified(ROOT.resolve("seed101002_disjoint_integrated_output_head_candidate.model.json"), A_HASH);
        var b = Phase10PolicyModel.loadVerified(ROOT.resolve("episode1664_disjoint_integrated_output_head_candidate.model.json"), B_HASH);
        for (var model : new Phase10PolicyModel[]{a, b}) {
            assertEquals(91, model.observationDimension());
            assertEquals(Phase10ObservationContract.SCHEMA_ID, model.observationSchemaId());
            assertEquals(Phase10ObservationContract.ACTION_SCHEMA_ID, model.actionSchemaId());
            assertEquals(7, model.copyWeights2().length);
            assertEquals(7, model.copyBias2().length);
        }
        assertEquals(96, a.hiddenSize());
        assertEquals(64, b.hiddenSize());
        assertThrows(Phase10ModelException.class, () -> Phase10PolicyModel.loadVerified(
            ROOT.resolve("seed101002_disjoint_integrated_output_head_candidate.model.json"), B_HASH));
    }

    @Test void coordinatorRequiresEvidenceAndCompletesTheSixStagesInOrder() {
        UUID a = UUID.randomUUID(), b = UUID.randomUUID();
        double[][] destinations = {{1,1},{2,2},{3,3},{4,4},{5,5},{6,6}};
        var c = new Phase10ReciprocalCoordinator("x", "ep", a, b, .2, .8, destinations, 5);
        String[] names = Phase10ObservationContract.STAGE_NAMES;
        for (int i = 0; i < 6; i++) {
            var stage = c.current();
            assertEquals(i, stage.stageId());
            assertEquals(names[i], stage.name());
            assertEquals(i == 2 || i == 3 || i == 4 ? b : a, stage.agentId());
            assertEquals(i == 0 ? .2 : i == 4 ? .8 : .5, stage.privateCue());
            boolean send = i == 0 || i == 4;
            boolean receive = i == 2 || i == 5;
            long epoch = i == 0 ? 6 : 7;
            var evidence = new Phase10ReciprocalCoordinator.Evidence(true,true,true,true,
                send,send,send ? epoch : 0,
                receive,receive ? (i == 2 ? 7 : 8) : 0,send || receive ? (long)i + 100 : null,receive);
            assertTrue(c.completeStage(evidence));
        }
        assertEquals(Phase10ReciprocalCoordinator.State.COMPLETE, c.state());
        assertNull(c.current());
        assertFalse(c.completeStage(new Phase10ReciprocalCoordinator.Evidence(true,true,true,true,false,false,0,false,0,null,false)));
    }

    @Test void missingPublishedLedgerProvenanceFailsClosed() {
        var c = new Phase10ReciprocalCoordinator("x", "ep", UUID.randomUUID(), UUID.randomUUID(),
            0, 1, new double[][]{{0,0},{0,0},{0,0},{0,0},{0,0},{0,0}}, 2);
        assertFalse(c.completeStage(new Phase10ReciprocalCoordinator.Evidence(true,true,true,true,
            true,false,3,false,0,44L,false)));
        assertEquals(Phase10ReciprocalCoordinator.State.FAILED, c.state());
        assertEquals("send_contribution_not_published", c.failureReason());
    }

    @Test void javaInferenceMatchesFrozenCandidateReferenceVectors() throws Exception {
        verifyParity("seed101002_disjoint_integrated_output_head_candidate.model.json",
            "seed101002_disjoint_candidate_heldout_java_raw.json", A_HASH);
        verifyParity("episode1664_disjoint_integrated_output_head_candidate.model.json",
            "episode1664_disjoint_candidate_heldout_java_raw.json", B_HASH);
    }

    @Test void privateCueChangesOnlyTheFrozenFeatureFourteenSlot() {
        double[] ordinary = new double[18];
        for (int i = 0; i < ordinary.length; i++) ordinary[i] = i / 20.0;
        double[] a = Phase10ReciprocalRuntime.cueFeatures(ordinary, 0.2);
        double[] b = Phase10ReciprocalRuntime.cueFeatures(ordinary, 0.9);
        assertEquals(0.2, a[14]);
        assertEquals(0.9, b[14]);
        for (int i = 0; i < ordinary.length; i++) {
            if (i != 14) {
                assertEquals(ordinary[i], a[i]);
                assertEquals(ordinary[i], b[i]);
            }
        }
        assertEquals(0.7, ordinary[14]); // helper returns a copy and preserves the sampled input
        assertThrows(IllegalArgumentException.class, () -> Phase10ReciprocalRuntime.cueFeatures(ordinary, 0.7));
    }

    @Test void taskOrdinaryFeaturesMatchFrozenSixStageReferenceVector() throws Exception {
        JsonObject raw = JsonParser.parseString(Files.readString(
            ROOT.resolve("seed101002_disjoint_candidate_heldout_java_raw.json"), StandardCharsets.UTF_8))
            .getAsJsonObject();
        var stages = raw.getAsJsonObject("episode_records").getAsJsonArray("FULL")
            .get(0).getAsJsonObject().getAsJsonArray("stages");
        int[][] agentChunks = {{0,0},{0,-1},{0,0},{0,-1},{0,0},{0,0}};
        for (int stageId = 0; stageId < 6; stageId++) {
            double cue = stageId == 0 || stageId == 4 ? 0.9 : 0.6;
            double[] expected = doubles(stages.get(stageId).getAsJsonObject()
                .getAsJsonArray("input_observation"));
            double[] actual = Phase10TaskObservationAdapter.ordinaryFeatures(stageId,
                agentChunks[stageId][0], agentChunks[stageId][1], 0, 0, cue);
            for (int i = 0; i < actual.length; i++) {
                assertEquals(expected[i], actual[i], 0.0,
                    "ordinary task observation stage=" + stageId + " feature=" + i);
            }
        }
    }

    @Test void taskActionsMapToTheFrozenSpatialBranches() {
        assertEquals(new Phase10ReciprocalRuntime.Destination(8, 64, -8),
            Phase10ReciprocalRuntime.destinationForStage(0, com.utdmod.marl.SkeletonAction.APPROACH,
                8, 64, 8, 16));
        assertEquals(new Phase10ReciprocalRuntime.Destination(8, 64, 24),
            Phase10ReciprocalRuntime.destinationForStage(2, com.utdmod.marl.SkeletonAction.RETREAT,
                8, 64, 8, 16));
        assertEquals(new Phase10ReciprocalRuntime.Destination(24, 64, 8),
            Phase10ReciprocalRuntime.destinationForStage(4, com.utdmod.marl.SkeletonAction.APPROACH,
                8, 64, 8, 16));
        assertNull(Phase10ReciprocalRuntime.destinationForStage(1,
            com.utdmod.marl.SkeletonAction.RETREAT, 8, 64, 8, 16));
    }

    private static void verifyParity(String modelName, String rawName, String hash) throws Exception {
        Phase10PolicyModel model = Phase10PolicyModel.loadVerified(ROOT.resolve(modelName), hash);
        JsonObject raw = JsonParser.parseString(Files.readString(ROOT.resolve(rawName), StandardCharsets.UTF_8))
            .getAsJsonObject();
        JsonObject stage = raw.getAsJsonObject("episode_records").getAsJsonArray("FULL")
            .get(0).getAsJsonObject().getAsJsonArray("stages").get(0).getAsJsonObject();
        double[] features = doubles(stage.getAsJsonArray("input_observation"));
        var ids = longs(stage.getAsJsonArray("input_observed_ids"));
        long epoch = stage.get("input_observation_epoch").getAsLong();
        var observation = new Phase10Observation(features, epoch, 0L, 0L, UUID.randomUUID(), 0,
            Phase10ObservationConfig.channels(), ids);
        var actual = Phase10Inference.infer(model, observation);
        assertEquals(stage.get("action").getAsInt(), actual.action());
        double[] expected = doubles(stage.getAsJsonArray("probabilities"));
        assertEquals(expected.length, actual.probabilities().length);
        for (int i = 0; i < expected.length; i++) {
            assertEquals(expected[i], actual.probabilities()[i], 1e-12,
                "candidate inference probability at action index " + i);
        }
    }

    private static double[] doubles(JsonArray array) {
        double[] out = new double[array.size()];
        for (int i = 0; i < out.length; i++) out[i] = array.get(i).getAsDouble();
        return out;
    }
    private static List<Long> longs(JsonArray array) {
        List<Long> out = new ArrayList<>();
        for (int i = 0; i < array.size(); i++) out.add(array.get(i).getAsLong());
        return out;
    }
}
