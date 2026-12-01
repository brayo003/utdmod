package com.utdmod.validation.evidence;

import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.io.TempDir;

import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.time.Clock;
import java.time.Instant;
import java.time.ZoneOffset;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertTrue;

class EvidenceEvaluatorTest {

    private static final Instant NOW = Instant.parse("2026-11-29T00:00:00Z");

    @TempDir
    Path temp;

    private final EvidenceEvaluator evaluator = new EvidenceEvaluator(Clock.fixed(NOW, ZoneOffset.UTC));

    @Test
    void missingDirectoryIsNotRun() {
        EvidenceEvaluator.Result result = evaluator.evaluate(CampaignCriterionCatalog.byId("S1-A"), temp.resolve("absent"));
        assertEquals(EvidenceEvaluator.Verdict.NOT_RUN, result.verdict());
    }

    @Test
    void emptyDirectoryIsNotRun() throws IOException {
        Path bundle = Files.createDirectory(temp.resolve("empty"));
        EvidenceEvaluator.Result result = evaluator.evaluate(CampaignCriterionCatalog.byId("S1-A"), bundle);
        assertEquals(EvidenceEvaluator.Verdict.NOT_RUN, result.verdict());
    }

    @Test
    void fileExistenceAloneNeverPasses() throws IOException {
        Path bundle = Files.createDirectory(temp.resolve("files-only"));
        write(bundle, "metadata.json", "{\"run_id\":\"run-1\"}");
        write(bundle, "completion.json", "{\"status\":\"COMPLETE\"}");
        write(bundle, "records.jsonl", "");
        EvidenceEvaluator.Result result = evaluator.evaluate(CampaignCriterionCatalog.byId("S1-A"), bundle);
        assertEquals(EvidenceEvaluator.Verdict.UNVERIFIED, result.verdict());
        assertFalse(result.isPass());
    }

    @Test
    void completeLiveBundlePassesStructuralChecks() throws IOException {
        Path bundle = liveBundle("S1-A", "run-1");
        EvidenceEvaluator.Result result = evaluator.evaluate(CampaignCriterionCatalog.byId("S1-A"), bundle);
        assertEquals(EvidenceEvaluator.Verdict.PASS, result.verdict(), result.findings().toString());
    }

    @Test
    void malformedRecordFails() throws IOException {
        Path bundle = liveBundle("S1-A", "run-1");
        write(bundle, "records.jsonl", "{\"run_id\":\"run-1\",\"tick\":1}\nnot-json\n");
        EvidenceEvaluator.Result result = evaluator.evaluate(CampaignCriterionCatalog.byId("S1-A"), bundle);
        assertEquals(EvidenceEvaluator.Verdict.FAIL, result.verdict());
        assertTrue(result.findings().stream().anyMatch(f -> f.contains("malformed")));
    }

    @Test
    void duplicateUniqueFieldFails() throws IOException {
        Path bundle = liveBundle("S1-B", "run-1");
        write(bundle, "records.jsonl",
            "{\"run_id\":\"run-1\",\"tick\":1,\"companion\":\"jade\"}\n" +
            "{\"run_id\":\"run-1\",\"tick\":2,\"companion\":\"jade\"}\n");
        EvidenceEvaluator.Result result = evaluator.evaluate(CampaignCriterionCatalog.byId("S1-B"), bundle);
        assertEquals(EvidenceEvaluator.Verdict.FAIL, result.verdict());
    }

    @Test
    void tickRegressionFails() throws IOException {
        Path bundle = liveBundle("S1-A", "run-1");
        write(bundle, "records.jsonl",
            "{\"run_id\":\"run-1\",\"tick\":10}\n" +
            "{\"run_id\":\"run-1\",\"tick\":5}\n");
        EvidenceEvaluator.Result result = evaluator.evaluate(CampaignCriterionCatalog.byId("S1-A"), bundle);
        assertEquals(EvidenceEvaluator.Verdict.FAIL, result.verdict());
        assertTrue(result.findings().stream().anyMatch(f -> f.contains("regression")));
    }

    @Test
    void multipleRunIdsFail() throws IOException {
        Path bundle = liveBundle("S1-A", "run-1");
        write(bundle, "records.jsonl",
            "{\"run_id\":\"run-1\",\"tick\":1}\n" +
            "{\"run_id\":\"run-2\",\"tick\":2}\n");
        EvidenceEvaluator.Result result = evaluator.evaluate(CampaignCriterionCatalog.byId("S1-A"), bundle);
        assertEquals(EvidenceEvaluator.Verdict.FAIL, result.verdict());
    }

    @Test
    void missingRequiredArtifactIsUnverified() throws IOException {
        Path bundle = liveBundle("S1-A", "run-1");
        Files.delete(bundle.resolve("completion.json"));
        EvidenceEvaluator.Result result = evaluator.evaluate(CampaignCriterionCatalog.byId("S1-A"), bundle);
        assertEquals(EvidenceEvaluator.Verdict.UNVERIFIED, result.verdict());
    }

    @Test
    void missingProvenanceIsUnverified() throws IOException {
        Path bundle = liveBundle("S1-A", "run-1");
        write(bundle, "metadata.json", "{\"run_id\":\"run-1\"}");
        write(bundle, "records.jsonl", "{\"run_id\":\"run-1\",\"tick\":1}\n");
        EvidenceEvaluator.Result result = evaluator.evaluate(CampaignCriterionCatalog.byId("S1-A"), bundle);
        assertEquals(EvidenceEvaluator.Verdict.UNVERIFIED, result.verdict());
    }

    @Test
    void futureTimestampFails() throws IOException {
        Path bundle = liveBundle("S1-A", "run-1");
        write(bundle, "records.jsonl",
            "{\"run_id\":\"run-1\",\"tick\":1,\"timestamp\":\"2026-11-30T00:00:00Z\"}\n");
        EvidenceEvaluator.Result result = evaluator.evaluate(CampaignCriterionCatalog.byId("S1-A"), bundle);
        assertEquals(EvidenceEvaluator.Verdict.FAIL, result.verdict());
    }

    @Test
    void baselineAfterPostRunFails() throws IOException {
        Path bundle = controlledBundle("S2-B", "run-1");
        write(bundle, "baseline.json", "{\"run_id\":\"run-1\",\"tick\":500}");
        write(bundle, "post_run.json", "{\"run_id\":\"run-1\",\"tick\":100}");
        EvidenceEvaluator.Result result = evaluator.evaluate(CampaignCriterionCatalog.byId("S2-B"), bundle);
        assertEquals(EvidenceEvaluator.Verdict.FAIL, result.verdict());
    }

    @Test
    void controlSharingRunIdFails() throws IOException {
        Path bundle = controlledBundle("S2-B", "run-1");
        write(bundle, "control.json", "{\"run_id\":\"run-1\",\"independent\":true}");
        EvidenceEvaluator.Result result = evaluator.evaluate(CampaignCriterionCatalog.byId("S2-B"), bundle);
        assertEquals(EvidenceEvaluator.Verdict.FAIL, result.verdict());
    }

    @Test
    void declaredNonIndependentControlFails() throws IOException {
        Path bundle = controlledBundle("S2-B", "run-1");
        write(bundle, "control.json", "{\"run_id\":\"control-1\",\"independent\":false}");
        EvidenceEvaluator.Result result = evaluator.evaluate(CampaignCriterionCatalog.byId("S2-B"), bundle);
        assertEquals(EvidenceEvaluator.Verdict.FAIL, result.verdict());
    }

    @Test
    void failedCompletionMarkerFails() throws IOException {
        Path bundle = liveBundle("S1-A", "run-1");
        write(bundle, "completion.json", "{\"status\":\"FAILED\"}");
        EvidenceEvaluator.Result result = evaluator.evaluate(CampaignCriterionCatalog.byId("S1-A"), bundle);
        assertEquals(EvidenceEvaluator.Verdict.FAIL, result.verdict());
    }

    @Test
    void notApplicableCriterionReportsNotApplicable() {
        CriterionSpec spec = CriterionSpec.notApplicable("S9-Z", "outside run scope");
        EvidenceEvaluator.Result result = evaluator.evaluate(spec, temp);
        assertEquals(EvidenceEvaluator.Verdict.NOT_APPLICABLE, result.verdict());
    }

    @Test
    void catalogCoversEveryCanonicalAndDerivedCriterionOnce() {
        var ids = CampaignCriterionCatalog.all().stream().map(spec -> spec.id).toList();
        assertEquals(ids.size(), ids.stream().distinct().count(), "duplicate criterion ids: " + ids);
        for (String expected : new String[]{
            "S1-A", "S1-D", "S2-A", "S2-E", "S3-A", "S3-B", "S3-B-final-gate", "S3-G", "S3-H", "S3-I", "S3-J", "S3-K", "S3-L",
            "S4-A", "S4-G", "S5-A", "S5-H", "S5-I", "S5-J", "S5-K", "S5-L", "S6-A", "S6-C", "S6-D"
        }) {
            assertTrue(ids.contains(expected), "catalog missing " + expected);
        }
    }

    @Test
    void jsonParserHandlesEscapesAndNumbers() {
        Object parsed = Json.parse("{\"a\":\"line\\n\\u0041\",\"b\":[1,2.5,true,null]}");
        assertTrue(parsed instanceof java.util.Map<?, ?>);
        var map = (java.util.Map<?, ?>) parsed;
        assertEquals("line\nA", map.get("a"));
    }

    private Path liveBundle(String criterion, String runId) throws IOException {
        Path bundle = Files.createDirectory(temp.resolve(criterion + "-" + runId));
        write(bundle, "metadata.json",
            "{\"run_id\":\"" + runId + "\",\"provenance\":{\"provenance_verified\":true}}");
        write(bundle, "records.jsonl", "{\"run_id\":\"" + runId + "\",\"tick\":1}\n");
        write(bundle, "completion.json", "{\"status\":\"COMPLETE\",\"complete\":true}");
        return bundle;
    }

    private Path controlledBundle(String criterion, String runId) throws IOException {
        Path bundle = liveBundle(criterion, runId);
        write(bundle, "baseline.json", "{\"run_id\":\"" + runId + "\",\"tick\":0}");
        write(bundle, "post_run.json", "{\"run_id\":\"" + runId + "\",\"tick\":100}");
        write(bundle, "control.json", "{\"run_id\":\"control-1\",\"independent\":true}");
        return bundle;
    }

    private static void write(Path dir, String name, String content) throws IOException {
        Files.writeString(dir.resolve(name), content, StandardCharsets.UTF_8);
    }
}
