package com.utdmod.marl.phase2;

import com.google.gson.JsonArray;
import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import com.google.gson.JsonParser;
import org.junit.jupiter.api.Test;

import java.io.InputStream;
import java.io.InputStreamReader;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.security.MessageDigest;
import java.util.HexFormat;

import static org.junit.jupiter.api.Assertions.*;

/** Java/Python parity, artifact provenance and fail-closed inference tests. */
class Phase2InferenceParityTest {

    private static final Path CORPUS =
        Path.of("simulation_lab/marl_phase2/corpus/reference_corpus.json");
    private static final Path ARTIFACT =
        Path.of("simulation_lab/marl_phase2/artifacts/phase2_B_seed2001.model.json");

    private static JsonObject corpus() throws Exception {
        try (var reader = Files.newBufferedReader(CORPUS, StandardCharsets.UTF_8)) {
            return JsonParser.parseReader(reader).getAsJsonObject();
        }
    }

    private static String sha256(byte[] bytes) throws Exception {
        MessageDigest md = MessageDigest.getInstance("SHA-256");
        return HexFormat.of().formatHex(md.digest(bytes));
    }

    private static double[] doubles(JsonArray array) {
        double[] out = new double[array.size()];
        for (int i = 0; i < out.length; i++) out[i] = array.get(i).getAsDouble();
        return out;
    }

    @Test
    void bundledArtifactMatchesCorpusAndIsSeparateFromStage5E() throws Exception {
        Phase2PolicyModel model = Phase2PolicyModel.loadBundled();
        assertEquals("utd-marl-phase2-model-v1", Phase2PolicyModel.SCHEMA);
        assertEquals(Phase2ObservationContract.SCHEMA_FULL, model.observationSchemaId());
        assertEquals(SkeletonActionSchema.ID, model.actionSchemaId());
        assertEquals(55, model.observationDimension());
        assertEquals(32, model.hiddenSize());
        assertEquals("float64", model.numericDtype());
        assertEquals("B", model.condition());
        assertEquals(2001, model.trainingSeed());
        assertTrue(model.modelId().startsWith("phase2_B_seed2001"));
        assertFalse(model.modelId().contains("receiver_seed2000"));
        assertNotEquals("utd-marl-model-v1", Phase2PolicyModel.SCHEMA);

        byte[] resource;
        try (InputStream in = Phase2PolicyModel.class.getResourceAsStream(
                Phase2PolicyModel.BUNDLED_RESOURCE)) {
            assertNotNull(in, "bundled Phase 2 resource missing");
            resource = in.readAllBytes();
        }
        JsonObject corpus = corpus();
        assertEquals(corpus.get("model_artifact_sha256").getAsString(), sha256(resource));
        if (Files.isRegularFile(ARTIFACT)) {
            assertArrayEquals(Files.readAllBytes(ARTIFACT), resource,
                "packaged Java resource must be byte-identical to frozen artifact");
            JsonObject artifact = JsonParser.parseString(new String(resource, StandardCharsets.UTF_8))
                .getAsJsonObject();
            assertEquals(artifact.get("parameters_sha256").getAsString(), model.parametersSha256());
            assertFalse(artifact.getAsJsonObject("provenance")
                .get("stage5e_parameters_used").getAsBoolean());
        }
    }

    @Test
    void javaMatchesReferenceCorpusAcrossValidCases() throws Exception {
        Phase2PolicyModel model = Phase2PolicyModel.loadBundled();
        JsonObject corpus = corpus();
        double tol = corpus.get("tolerance").getAsDouble();
        double relTol = corpus.get("logit_relative_tolerance").getAsDouble();
        JsonArray cases = corpus.getAsJsonArray("valid_cases");
        assertTrue(cases.size() >= 50, "corpus must include rollout, boundary and extreme cases");
        for (JsonElement element : cases) {
            JsonObject c = element.getAsJsonObject();
            String name = c.has("name") ? c.get("name").getAsString() : "rollout";
            String schema = c.get("schema_id").getAsString();
            double[] obs = doubles(c.getAsJsonArray("observation"));
            Phase2Observation observation = new Phase2Observation(
                schema, obs, 0L, 0L, 0L, 0, 0, 0.0, 0.0, 0, false);
            Phase2InferenceResult result = Phase2Inference.infer(model, observation);
            JsonObject expected = c.getAsJsonObject("expected");
            double[] expProbs = doubles(expected.getAsJsonArray("probabilities"));
            double[] expLogits = doubles(expected.getAsJsonArray("logits"));
            assertArrayEquals(expProbs, result.probabilities(), tol, name + " probabilities");
            for (int i = 0; i < 7; i++) {
                double allowed = Math.max(tol, Math.abs(expLogits[i]) * relTol);
                assertEquals(expLogits[i], result.logits()[i], allowed, name + " logit " + i);
            }
            double expValue = expected.get("value").getAsDouble();
            assertEquals(expValue, result.value(), Math.max(tol, Math.abs(expValue) * relTol),
                name + " value");
            assertEquals(expected.get("action").getAsInt(), result.action(), name + " action");
            double sum = 0.0;
            for (double p : result.probabilities()) {
                assertTrue(p >= 0.0 && p <= 1.0 && Double.isFinite(p));
                sum += p;
            }
            assertEquals(1.0, sum, 1e-12, name + " softmax sum");
        }
    }

    @Test
    void tieFixtureSelectsLowestActionIdHold() throws Exception {
        JsonObject root;
        try (InputStream in = Phase2PolicyModel.class.getResourceAsStream(
                Phase2PolicyModel.BUNDLED_RESOURCE)) {
            assertNotNull(in);
            root = JsonParser.parseReader(new InputStreamReader(in, StandardCharsets.UTF_8))
                .getAsJsonObject();
        }
        JsonObject corpus = corpus();
        JsonObject override = corpus.getAsJsonObject("tie_fixture_override");
        root.add("W2", override.getAsJsonArray("W2").deepCopy());
        root.add("b2", override.getAsJsonArray("b2").deepCopy());
        Phase2PolicyModel tieModel = Phase2PolicyModel.fromJson(root);
        JsonArray cases = corpus.getAsJsonArray("tie_fixture_cases");
        assertTrue(cases.size() >= 4);
        for (JsonElement element : cases) {
            JsonObject c = element.getAsJsonObject();
            double[] obs = doubles(c.getAsJsonArray("observation"));
            Phase2Observation observation = new Phase2Observation(
                Phase2ObservationContract.SCHEMA_FULL, obs, 0L, 0L, 0L, 0, 0, 0, 0, 0, false);
            Phase2InferenceResult result = Phase2Inference.infer(tieModel, observation);
            assertEquals(0, result.action(), "lowest action id must win exact tie");
            double[] logits = result.logits();
            for (int i = 1; i < 7; i++) assertEquals(logits[0], logits[i], 1e-12);
        }
    }

    @Test
    void rejectsNonFiniteWrongSchemaAndMalformedArtifacts() {
        Phase2PolicyModel model = Phase2PolicyModel.loadBundled();
        double[] nan = new double[55];
        nan[7] = Double.NaN;
        Phase2Observation nanObs = new Phase2Observation(Phase2ObservationContract.SCHEMA_FULL,
            nan, 1, 1, 1, 0, 0, 0, 0, 0, false);
        Phase2InferenceException ex = assertThrows(Phase2InferenceException.class,
            () -> Phase2Inference.infer(model, nanObs));
        assertEquals(Phase2InferenceException.Reason.NON_FINITE_OBSERVATION, ex.reason());

        double[] inf = new double[55];
        inf[0] = Double.POSITIVE_INFINITY;
        Phase2Observation infObs = new Phase2Observation(Phase2ObservationContract.SCHEMA_FULL,
            inf, 1, 1, 1, 0, 0, 0, 0, 0, false);
        assertThrows(Phase2InferenceException.class, () -> Phase2Inference.infer(model, infObs));

        Phase2Observation combat = Phase2ObservationAdapter.combatOnly(new double[18]);
        Phase2InferenceException schema = assertThrows(Phase2InferenceException.class,
            () -> Phase2Inference.infer(model, combat));
        assertEquals(Phase2InferenceException.Reason.SCHEMA_MISMATCH, schema.reason());

        assertThrows(IllegalArgumentException.class, () -> new Phase2Observation(
            Phase2ObservationContract.SCHEMA_FULL, new double[54], 0, 0, 0, 0, 0, 0, 0, 0, false));
        assertThrows(IllegalArgumentException.class, () -> new Phase2Observation(
            "bad-schema", new double[55], 0, 0, 0, 0, 0, 0, 0, 0, false));
        assertThrows(Phase2InferenceException.class, () -> Phase2Inference.infer(null, combat));

        JsonObject bad = new JsonObject();
        bad.addProperty("schema", "wrong");
        assertThrows(Phase2ModelException.class, () -> Phase2PolicyModel.fromJson(bad));
    }

    /** Local alias to avoid importing Phase 1 contract just for a constant in assertions. */
    private static final class SkeletonActionSchema {
        static final String ID = "utd-minecraft-skeleton-action-v1";
    }
}
