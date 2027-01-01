package com.utdmod.marl.phase9;

import com.google.gson.JsonObject;
import com.google.gson.JsonParser;
import com.utdmod.marl.SkeletonAction;
import com.utdmod.marl.SkeletonActionContract;
import com.utdmod.marl.phase2.Phase2ObservationContract;
import org.junit.jupiter.api.Test;

import java.io.InputStream;
import java.io.InputStreamReader;
import java.nio.charset.StandardCharsets;
import java.util.List;
import java.util.UUID;

import static org.junit.jupiter.api.Assertions.*;

/** Phase 9 model loading, schema gating, inference determinism and compatibility tests. */
class Phase9ModelInferenceTest {

    private static double[] zeroFeatures() {
        return new double[Phase9ObservationContract.FULL_DIMENSION];
    }

    private static Phase9Observation observation(double[] features, long epoch) {
        return new Phase9Observation(Phase9ObservationContract.SCHEMA_ID, features, epoch, 10L,
            10L, 0, 0, 8.0, 8.0, 0b11111,
            UUID.fromString("00000000-0000-0000-0000-0000000000B2"),
            Phase9Channels.FULL, List.of(1L));
    }

    @Test
    void bundledModelLoadsWithFrozenSchemaAndMetadata() {
        Phase9PolicyModel model = Phase9PolicyModel.loadBundled();
        assertEquals("utd-marl-phase9-model-v1", Phase9ObservationContract.MODEL_SCHEMA);
        assertEquals(1, Phase9ObservationContract.MODEL_SCHEMA_VERSION);
        assertEquals(Phase9ObservationContract.SCHEMA_ID, model.observationSchemaId());
        assertEquals(SkeletonActionContract.SCHEMA_ID, model.actionSchemaId());
        assertEquals(85, model.observationDimension());
        assertEquals(32, model.hiddenSize());
        assertEquals("float64", model.numericDtype());
        assertEquals("phase9_shared_mlp_tanh_softmax", model.modelId());
        assertEquals("phase9-v1", model.modelVersion());
        assertEquals("phase9_shared_mlp_tanh_softmax:phase9-v1", model.policyId());
        assertEquals(9001, model.trainingSeed());
        assertEquals("FULL", model.condition());
        assertEquals(85, model.copyInputOffset().length);
        assertEquals(85, model.copyInputScale().length);
        assertNotNull(model.parametersSha256());
        assertEquals(64, model.parametersSha256().length());
    }

    @Test
    void inferenceIsDeterministicAndProbabilitiesAreValid() {
        Phase9PolicyModel model = Phase9PolicyModel.loadBundled();
        double[] f = zeroFeatures();
        f[Phase9ObservationContract.utdFeatureIndex(4, 4)] = 0.9; // other target signal east
        Phase9Observation obs = observation(f, 7L);
        Phase9InferenceResult first = Phase9Inference.infer(model, obs);
        Phase9InferenceResult second = Phase9Inference.infer(model, obs);
        assertEquals(first.action(), second.action());
        assertArrayEquals(first.logits(), second.logits(), 0.0);
        assertArrayEquals(first.probabilities(), second.probabilities(), 0.0);
        assertEquals(first.value(), second.value(), 0.0);
        assertEquals(7, first.logits().length);
        assertEquals(7, first.probabilities().length);
        double sum = 0.0;
        double max = Double.NEGATIVE_INFINITY;
        int argmax = -1;
        for (int i = 0; i < 7; i++) {
            assertTrue(first.probabilities()[i] >= 0.0);
            sum += first.probabilities()[i];
            if (first.logits()[i] > max) {
                max = first.logits()[i];
                argmax = i;
            }
        }
        assertEquals(1.0, sum, 1e-12);
        assertEquals(argmax, first.action());
        assertEquals(model.modelId(), first.modelId());
        assertEquals(model.modelVersion(), first.modelVersion());
        assertTrue(first.inferenceNanos() >= 0L);

        Phase9MlpSkeletonPolicy policy = new Phase9MlpSkeletonPolicy(model);
        Phase9PolicyOutput out = policy.decide(obs, 10L);
        assertEquals(SkeletonAction.fromId(first.action()), out.requestedAction());
        assertEquals(model.policyId(), policy.policyId());
        assertEquals(7, out.actionProbabilities().length);
    }

    @Test
    void observationSchemaMismatchAndNonFiniteFeaturesAreRejected() {
        Phase9PolicyModel model = Phase9PolicyModel.loadBundled();
        // Phase 2 schema observation must not be accepted by the Phase 9 path.
        String raw;
        try (InputStream in = Phase9PolicyModel.class.getResourceAsStream(
                "/com/utdmod/marl/phase2/phase2_primary.model.json")) {
            if (in != null) {
                raw = new String(in.readAllBytes(), StandardCharsets.UTF_8);
                JsonObject json = JsonParser.parseString(raw).getAsJsonObject();
                assertNotEquals(Phase9ObservationContract.MODEL_SCHEMA,
                    json.get("schema").getAsString());
                assertThrows(Phase9ModelException.class, () -> Phase9PolicyModel.fromJson(json));
            }
        } catch (java.io.IOException ignored) {
        }
        double[] bad = zeroFeatures();
        bad[40] = Double.NaN;
        Phase9Observation nonFinite = observation(bad, 1L);
        assertThrows(Phase9ModelException.class,
            () -> Phase9Inference.infer(model, nonFinite));
        assertThrows(Phase9ModelException.class,
            () -> Phase9Inference.infer(model, null));
        assertThrows(Phase9ModelException.class,
            () -> Phase9Inference.infer(null, observation(zeroFeatures(), 1L)));
        // Wrong feature length cannot even be represented as Phase9Observation.
        assertThrows(IllegalArgumentException.class, () -> new Phase9Observation(
            Phase9ObservationContract.SCHEMA_ID, new double[55], 1L, 1L, 1L,
            0, 0, 0.0, 0.0, 0, null, Phase9Channels.FULL, List.of()));
        assertThrows(IllegalArgumentException.class, () -> new Phase9Observation(
            Phase2ObservationContract.SCHEMA_FULL, zeroFeatures(), 1L, 1L, 1L,
            0, 0, 0.0, 0.0, 0, null, Phase9Channels.FULL, List.of()));
    }

    @Test
    void malformedModelArtifactsFailClosed() {
        String base;
        try (InputStream in = Phase9PolicyModel.class.getResourceAsStream(
                Phase9PolicyModel.BUNDLED_RESOURCE)) {
            assertNotNull(in, "bundled model resource missing");
            base = new String(in.readAllBytes(), StandardCharsets.UTF_8);
        } catch (java.io.IOException e) {
            throw new AssertionError(e);
        }
        JsonObject root = JsonParser.parseString(base).getAsJsonObject();
        assertNotNull(Phase9PolicyModel.fromJson(root));

        JsonObject badSchema = JsonParser.parseString(base).getAsJsonObject();
        badSchema.addProperty("schema", "utd-marl-phase2-model-v1");
        assertThrows(Phase9ModelException.class, () -> Phase9PolicyModel.fromJson(badSchema));

        JsonObject badVersion = JsonParser.parseString(base).getAsJsonObject();
        badVersion.addProperty("schema_version", 2);
        assertThrows(Phase9ModelException.class, () -> Phase9PolicyModel.fromJson(badVersion));

        JsonObject badObs = JsonParser.parseString(base).getAsJsonObject();
        badObs.addProperty("observation_schema_id", "utd-minecraft-skeleton-phase2-full-obs-v1");
        badObs.addProperty("observation_dimension", 55);
        assertThrows(Phase9ModelException.class, () -> Phase9PolicyModel.fromJson(badObs));

        JsonObject missingWeights = JsonParser.parseString(base).getAsJsonObject();
        missingWeights.remove("W1");
        assertThrows(Phase9ModelException.class, () -> Phase9PolicyModel.fromJson(missingWeights));

        JsonObject badShape = JsonParser.parseString(base).getAsJsonObject();
        badShape.add("b2", new com.google.gson.JsonArray());
        assertThrows(Phase9ModelException.class, () -> Phase9PolicyModel.fromJson(badShape));

        assertThrows(Phase9ModelException.class,
            () -> Phase9PolicyModel.load(java.nio.file.Path.of("/nonexistent/phase9.model.json")));
    }

    @Test
    void compatibilityReportRequiresExactSchemaAndActionContract() {
        Phase9SkeletonPolicy good = new Phase9MlpSkeletonPolicy(Phase9PolicyModel.loadBundled());
        assertTrue(Phase9PolicyCompatibilityReport.check(good).compatible());

        Phase9PolicyCompatibilityReport nullReport = Phase9PolicyCompatibilityReport.check(null);
        assertFalse(nullReport.compatible());
        assertTrue(nullReport.reasonSummary().contains("POLICY_NULL"));

        Phase9SkeletonPolicy wrongObs = new Phase9SkeletonPolicy() {
            @Override public String policyId() { return "wrong-obs"; }
            @Override public String modelVersion() { return "v1"; }
            @Override public String observationSchemaId() {
                return Phase2ObservationContract.SCHEMA_FULL;
            }
            @Override public String actionSchemaId() {
                return SkeletonActionContract.SCHEMA_ID;
            }
            @Override public Phase9PolicyOutput decide(Phase9Observation observation, long tick) {
                return new Phase9PolicyOutput(SkeletonAction.HOLD, 0L, "wrong-obs", null);
            }
        };
        Phase9PolicyCompatibilityReport wrongObsReport =
            Phase9PolicyCompatibilityReport.check(wrongObs);
        assertFalse(wrongObsReport.compatible());
        assertTrue(wrongObsReport.reasonSummary().contains("OBSERVATION_SCHEMA_INCOMPATIBLE"));
    }
}
