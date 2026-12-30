package com.utdmod.marl;

import com.google.gson.JsonArray;
import com.google.gson.JsonObject;
import com.google.gson.JsonParser;
import org.junit.jupiter.api.Test;

import java.io.Reader;
import java.io.StringReader;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;

import static org.junit.jupiter.api.Assertions.*;

/** Headless verification of the frozen Stage 5E model, corpus parity and validation gates. */
class MarltestSupport {
    static final Path CORPUS = Path.of("simulation_lab/marl_phase1/corpus/reference_corpus.json");
    static final Path MODEL = Path.of("simulation_lab/marl_phase1/artifacts/receiver_seed2000_B.model.json");
    static final String SOURCE_SHA = "0123eaf4dd9d0f62597ef48c448e398e695557e565cb73c3bd14888f9e6a7bdc";

    static JsonObject readJson(Path p) throws Exception {
        try (Reader r = Files.newBufferedReader(p, StandardCharsets.UTF_8)) {
            return JsonParser.parseReader(r).getAsJsonObject();
        }
    }

    static double[] doubles(JsonArray a) {
        double[] out = new double[a.size()];
        for (int i = 0; i < out.length; i++) out[i] = a.get(i).getAsDouble();
        return out;
    }

    static JsonObject tieFixtureModel(JsonObject base, JsonObject tie) {
        JsonObject copy = base.deepCopy();
        copy.add("weights_direction", tie.get("weights_direction").deepCopy());
        copy.add("bias_direction", tie.get("bias_direction").deepCopy());
        copy.add("weights_exploit", tie.get("weights_exploit").deepCopy());
        copy.add("bias_exploit", tie.get("bias_exploit").deepCopy());
        return copy;
    }
}

class MarlModelInferenceTest {

    @Test
    void bundledModelLoadsWithFrozenMetadataAndDimensions() throws Exception {
        MarlModel model = MarlModel.loadBundled();
        assertEquals(32, model.observationDimension());
        assertEquals(4, model.directionHeadSize());
        assertEquals(2, model.exploitHeadSize());
        assertEquals(2000, model.trainingSeed());
        assertEquals("B", model.condition());
        assertEquals(MarltestSupport.SOURCE_SHA, model.sourceSha256());
        assertEquals("utd-marl-historical-obs-v1", model.observationSchemaId());
        assertEquals("utd-marl-historical-action-v1", model.actionSchemaId());
        assertEquals(4, model.copyWeightsDirection().length);
        assertEquals(32, model.copyWeightsDirection()[0].length);
        assertEquals(2, model.copyWeightsExploit().length);
        assertEquals(32, model.copyWeightsExploit()[0].length);
        // Resource copy must be byte-identical to the versioned artifact.
        byte[] artifact = Files.readAllBytes(MarltestSupport.MODEL);
        try (var in = MarlModel.class.getResourceAsStream(MarlModel.BUNDLED_RESOURCE)) {
            assertNotNull(in);
            assertArrayEquals(artifact, in.readAllBytes());
        }
    }

    @Test
    void javaInferenceMatchesPythonReferenceCorpusWithinTolerance() throws Exception {
        MarlModel model = MarlModel.loadBundled();
        JsonObject corpus = MarltestSupport.readJson(MarltestSupport.CORPUS);
        double tol = corpus.get("tolerance").getAsDouble();
        JsonArray cases = corpus.getAsJsonArray("recovered_model_cases");
        assertTrue(cases.size() >= 20);
        for (int i = 0; i < cases.size(); i++) {
            JsonObject c = cases.get(i).getAsJsonObject();
            String name = c.get("name").getAsString();
            double[] obs = MarltestSupport.doubles(c.getAsJsonArray("observation"));
            MarlInferenceResult r = TwoHeadInference.infer(model, obs);
            assertArrayEquals(MarltestSupport.doubles(c.getAsJsonArray("dir_probabilities")),
                r.directionProbabilities(), tol, name + " dir probs");
            assertArrayEquals(MarltestSupport.doubles(c.getAsJsonArray("exploit_probabilities")),
                r.exploitProbabilities(), tol, name + " exploit probs");
            // Logit magnitudes can reach ~1e6; compare with relative tolerance because
            // NumPy BLAS dot and Java sequential accumulation differ in summation order.
            assertRelativelyEqual(MarltestSupport.doubles(c.getAsJsonArray("dir_logits")),
                r.directionLogits(), name + " dir logits");
            assertRelativelyEqual(MarltestSupport.doubles(c.getAsJsonArray("exploit_logits")),
                r.exploitLogits(), name + " exploit logits");
            assertEquals(c.get("dir_action").getAsInt(), r.directionAction(), name);
            assertEquals(c.get("exploit_action").getAsInt(), r.exploitAction(), name);
        }
    }

    @Test
    void syntheticTieFixtureChoosesLowestIndex() throws Exception {
        JsonObject baseDoc = MarltestSupport.readJson(MarltestSupport.MODEL);
        JsonObject corpus = MarltestSupport.readJson(MarltestSupport.CORPUS);
        JsonObject tieDoc = MarltestSupport.tieFixtureModel(baseDoc,
            corpus.getAsJsonObject("tie_fixture_model"));
        MarlModel tieModel = MarlModel.fromJson(tieDoc);
        JsonArray cases = corpus.getAsJsonArray("tie_fixture_cases");
        assertEquals(4, cases.size());
        for (int i = 0; i < cases.size(); i++) {
            JsonObject c = cases.get(i).getAsJsonObject();
            double[] obs = MarltestSupport.doubles(c.getAsJsonArray("observation"));
            MarlInferenceResult r = TwoHeadInference.infer(tieModel, obs);
            assertEquals(0, r.directionAction());
            assertEquals(0, r.exploitAction());
            assertArrayEquals(new double[]{0.25, 0.25, 0.25, 0.25},
                r.directionProbabilities(), 1e-12);
            assertArrayEquals(new double[]{0.5, 0.5}, r.exploitProbabilities(), 1e-12);
        }
    }

    @Test
    void inferenceRejectsInvalidInputsExplicitly() {
        MarlModel model = MarlModel.loadBundled();
        assertThrows(MarlInferenceException.class, () -> TwoHeadInference.infer(null, new double[32]));
        assertThrows(MarlInferenceException.class, () -> TwoHeadInference.infer(model, null));
        assertThrows(MarlInferenceException.class, () -> TwoHeadInference.infer(model, new double[31]));
        double[] nan = new double[32];
        nan[7] = Double.NaN;
        MarlInferenceException nanEx = assertThrows(MarlInferenceException.class,
            () -> TwoHeadInference.infer(model, nan));
        assertEquals(MarlInferenceException.Reason.NON_FINITE_OBSERVATION, nanEx.reason());
        double[] inf = new double[32];
        inf[0] = Double.POSITIVE_INFINITY;
        assertThrows(MarlInferenceException.class, () -> TwoHeadInference.infer(model, inf));
        // Overflowing finite inputs produce non-finite logits and are rejected.
        double[] huge = new double[32];
        java.util.Arrays.fill(huge, Double.MAX_VALUE);
        MarlInferenceException ov = assertThrows(MarlInferenceException.class,
            () -> TwoHeadInference.infer(model, huge));
        assertEquals(MarlInferenceException.Reason.NON_FINITE_LOGITS, ov.reason());
    }

    @Test
    void malformedModelArtifactsFailClosed() throws Exception {
        JsonObject base = MarltestSupport.readJson(MarltestSupport.MODEL);
        JsonObject wrongSchema = base.deepCopy();
        wrongSchema.addProperty("schema", "bogus");
        assertThrows(MarlModelException.class, () -> MarlModel.fromJson(wrongSchema));

        JsonObject wrongDim = base.deepCopy();
        wrongDim.addProperty("observation_dimension", 31);
        assertThrows(MarlModelException.class, () -> MarlModel.fromJson(wrongDim));

        JsonObject wrongHead = base.deepCopy();
        JsonObject meta = base.getAsJsonObject("metadata").deepCopy();
        meta.addProperty("source_sha256", "NOT_THE_FROZEN_SHA");
        wrongHead.add("metadata", meta);
        // Metadata string is carried, not silently rewritten; its value is exposed for audit.
        assertEquals("NOT_THE_FROZEN_SHA",
            MarlModel.fromJson(wrongHead).sourceSha256());

        JsonObject ragged = base.deepCopy();
        JsonArray rows = ragged.getAsJsonArray("weights_direction").deepCopy();
        rows.get(0).getAsJsonArray().remove(31);
        ragged.add("weights_direction", rows);
        assertThrows(MarlModelException.class, () -> MarlModel.fromJson(ragged));

        String truncated = "{";
        assertThrows(MarlModelException.class, () -> MarlModel.load(new StringReader(truncated)));
        assertThrows(MarlModelException.class,
            () -> MarlModel.load(new StringReader("[]")));
    }

    @Test
    void recoveredPolicyFailsCompatibilityGateAndDirectHistoricalInferenceStillParity() throws Exception {
        MarlModel model = MarlModel.loadBundled();
        RecoveredSkeletonPolicy policy = new RecoveredSkeletonPolicy(model);
        PolicyCompatibilityReport report = PolicyCompatibilityReport.check(policy);
        assertFalse(report.compatible());
        assertTrue(report.reasonSummary().contains("OBSERVATION_SCHEMA_INCOMPATIBLE"));
        assertTrue(report.reasonSummary().contains("ACTION_SCHEMA_INCOMPATIBLE"));
        MinecraftPolicyOutput out = policy.decide(null, 0L);
        assertEquals(SkeletonAction.HOLD, out.requestedAction());
        assertTrue(out.diagnostic().startsWith("RECOVERED_POLICY_INCOMPATIBLE"));

        double[] obs = new double[32];
        obs[0] = 0.25;
        MarlInferenceResult direct = policy.inferHistorical(obs);
        assertEquals(32, obs.length);
        assertNotNull(direct.directionProbabilities());
        assertEquals(4, direct.directionProbabilities().length);
        assertEquals(2, direct.exploitProbabilities().length);
        // Cross-check direct parity against the Python corpus zero case.
        JsonObject corpus = MarltestSupport.readJson(MarltestSupport.CORPUS);
        JsonObject zeroCase = null;
        for (var el : corpus.getAsJsonArray("recovered_model_cases")) {
            if ("zero".equals(el.getAsJsonObject().get("name").getAsString())) {
                zeroCase = el.getAsJsonObject();
                break;
            }
        }
        assertNotNull(zeroCase);
        MarlInferenceResult zero = policy.inferHistorical(new double[32]);
        assertArrayEquals(MarltestSupport.doubles(zeroCase.getAsJsonArray("dir_probabilities")),
            zero.directionProbabilities(), 1e-9);
        assertArrayEquals(MarltestSupport.doubles(zeroCase.getAsJsonArray("exploit_probabilities")),
            zero.exploitProbabilities(), 1e-9);
        assertEquals(zeroCase.get("dir_action").getAsInt(), zero.directionAction());
        assertEquals(zeroCase.get("exploit_action").getAsInt(), zero.exploitAction());
    }

    private static void assertRelativelyEqual(double[] expected, double[] actual, String label) {
        assertEquals(expected.length, actual.length, label);
        for (int i = 0; i < expected.length; i++) {
            double tol = Math.max(1e-12, Math.abs(expected[i]) * 1e-12);
            assertEquals(expected[i], actual[i], tol, label + "[" + i + "]");
        }
    }

    @Test
    void historicalContractsPreserveExactActionMapping() {
        assertArrayEquals(new int[]{2, 3, 4, 5}, HistoricalActionContract.DIRECTION_TO_ENV_ACTION);
        assertArrayEquals(new String[]{"N", "S", "E", "W"},
            HistoricalActionContract.DIRECTION_NAMES);
        assertEquals(0, HistoricalActionContract.exploitIndexToEnvironmentAction(0));
        assertEquals(1, HistoricalActionContract.exploitIndexToEnvironmentAction(1));
        assertEquals(2, HistoricalActionContract.directionIndexToEnvironmentAction(0));
        assertEquals(5, HistoricalActionContract.directionIndexToEnvironmentAction(3));
        assertThrows(IllegalArgumentException.class,
            () -> HistoricalActionContract.directionIndexToEnvironmentAction(4));
        assertThrows(IllegalArgumentException.class,
            () -> HistoricalActionContract.exploitIndexToEnvironmentAction(2));

        HistoricalObservationContract.validate(new double[32]);
        MarlInferenceException ex = assertThrows(MarlInferenceException.class,
            () -> HistoricalObservationContract.validate(new double[30]));
        assertEquals(MarlInferenceException.Reason.DIMENSION_MISMATCH, ex.reason());
    }
}
