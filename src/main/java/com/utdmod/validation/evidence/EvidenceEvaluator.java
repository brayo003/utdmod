package com.utdmod.validation.evidence;

import java.io.IOException;
import java.io.UncheckedIOException;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.security.MessageDigest;
import java.security.NoSuchAlgorithmException;
import java.time.Clock;
import java.time.Duration;
import java.time.Instant;
import java.time.format.DateTimeParseException;
import java.util.ArrayList;
import java.util.HashSet;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.stream.Stream;

/**
 * Offline evaluator for campaign evidence bundles.
 *
 * <p><b>What this does.</b> It checks that a bundle is structurally usable as evidence: the
 * expected artifacts exist, machine-readable records parse, records carry the required identity
 * and provenance fields, ticks do not regress, duplicates are absent, a baseline precedes its
 * post-run sample, and a control is genuinely separate from the treatment.
 *
 * <p><b>What this does not do.</b> It never decides whether a scientific outcome is correct. A
 * bundle that passes every structural check is reported {@link Verdict#PASS} for
 * <em>evidentiary completeness</em> only. Missing evidence is {@code UNVERIFIED}, never
 * {@code PASS}; a bundle that was never started is {@code NOT_RUN}; a criterion outside the
 * run's scope is {@code NOT_APPLICABLE}. File existence alone is insufficient for a
 * {@code PASS}.
 */
public final class EvidenceEvaluator {

    public enum Verdict {
        PASS,
        FAIL,
        UNVERIFIED,
        NOT_RUN,
        NOT_APPLICABLE
    }

    public record Artifact(String relativePath, long size, String sha256) {}

    public record Result(String criterionId, Verdict verdict, List<String> findings, List<Artifact> artifacts) {
        public boolean isPass() {
            return verdict == Verdict.PASS;
        }

        public String summary() {
            return criterionId + ": " + verdict + " (" + findings.size() + " finding(s))";
        }
    }

    private static final Duration FUTURE_TOLERANCE = Duration.ofMinutes(5);

    private enum Outcome {
        OK,
        FAIL,
        INSUFFICIENT
    }

    private static boolean isFailure(Outcome outcome) {
        return outcome == Outcome.FAIL;
    }

    private static boolean isInsufficient(Outcome outcome) {
        return outcome == Outcome.INSUFFICIENT;
    }

    private final Clock clock;

    public EvidenceEvaluator() {
        this(Clock.systemUTC());
    }

    public EvidenceEvaluator(Clock clock) {
        this.clock = clock == null ? Clock.systemUTC() : clock;
    }

    public Result evaluate(CriterionSpec spec, Path bundleRoot) {
        if (spec == null) {
            throw new IllegalArgumentException("spec is required");
        }
        List<String> findings = new ArrayList<>();
        if (!spec.applicable) {
            findings.add("UNVERIFIED: criterion is outside this run's applicable scope");
            return new Result(spec.id, Verdict.NOT_APPLICABLE, findings, List.of());
        }
        if (bundleRoot == null || !Files.isDirectory(bundleRoot)) {
            findings.add("NOT_RUN: evidence directory does not exist: " + bundleRoot);
            return new Result(spec.id, Verdict.NOT_RUN, findings, List.of());
        }

        List<Artifact> artifacts = listArtifacts(bundleRoot);
        if (artifacts.isEmpty()) {
            findings.add("NOT_RUN: evidence directory is empty: " + bundleRoot);
            return new Result(spec.id, Verdict.NOT_RUN, findings, artifacts);
        }

        boolean hardFailure = false;
        boolean insufficient = false;

        for (String required : spec.requiredArtifacts) {
            Path match = resolve(bundleRoot, artifacts, required);
            if (match == null) {
                insufficient = true;
                findings.add("UNVERIFIED: required artifact missing: " + required);
            } else {
                findings.add("PASS: required artifact present: " + required);
            }
        }

        Map<String, Object> metadata = readObjectIfPresent(bundleRoot.resolve("metadata.json"), findings);
        Map<String, Object> completion = readObjectIfPresent(bundleRoot.resolve("completion.json"), findings);

        if (spec.requireCompletionMarker) {
            if (completion == null) {
                insufficient = true;
                findings.add("UNVERIFIED: completion marker absent");
            } else {
                String status = stringValue(completion.get("status"));
                Object complete = completion.get("complete");
                if (status != null && Set.of("FAIL", "FAILED", "ABORTED", "ERROR").contains(status.toUpperCase())) {
                    hardFailure = true;
                    findings.add("FAIL: completion marker reports status " + status);
                } else if (Boolean.FALSE.equals(complete)) {
                    insufficient = true;
                    findings.add("UNVERIFIED: completion marker reports complete=false");
                } else {
                    findings.add("PASS: completion marker present");
                }
            }
        }

        List<Map<String, Object>> records = List.of();
        if (spec.recordFile != null) {
            Path recordPath = resolve(bundleRoot, artifacts, spec.recordFile);
            if (recordPath == null) {
                insufficient = true;
                findings.add("UNVERIFIED: record file missing: " + spec.recordFile);
            } else {
                try {
                    records = readRecords(recordPath);
                    if (records.isEmpty()) {
                        insufficient = true;
                        findings.add("UNVERIFIED: record file is empty: " + spec.recordFile);
                    } else if (records.size() < spec.minRecords) {
                        insufficient = true;
                        findings.add("UNVERIFIED: only " + records.size() + " record(s); minimum is " + spec.minRecords);
                    } else {
                        findings.add("PASS: " + records.size() + " record(s) parsed from " + spec.recordFile);
                    }
                } catch (IllegalArgumentException e) {
                    hardFailure = true;
                    findings.add("FAIL: malformed record file " + spec.recordFile + ": " + e.getMessage());
                } catch (UncheckedIOException e) {
                    hardFailure = true;
                    findings.add("FAIL: cannot read record file " + spec.recordFile + ": " + e.getMessage());
                }
            }
        } else {
            insufficient = true;
            findings.add("UNVERIFIED: no machine-readable record file configured; file presence alone cannot PASS");
        }

        if (!records.isEmpty()) {
            Outcome required = checkRequiredFields(spec, records, findings);
            insufficient |= isInsufficient(required);
            hardFailure |= isFailure(required);
            Outcome unique = checkUniqueFields(spec, records, findings);
            hardFailure |= isFailure(unique);
            Outcome ticks = checkMonotonicTicks(spec, records, findings);
            hardFailure |= isFailure(ticks);
            Outcome identity = checkRunIdentity(spec, records, metadata, findings);
            hardFailure |= isFailure(identity);
            insufficient |= isInsufficient(identity);
            Outcome timestamps = checkTimestamps(records, findings);
            hardFailure |= isFailure(timestamps);
            if (spec.requiresProvenance) {
                Outcome provenance = checkProvenance(metadata, records, findings);
                hardFailure |= isFailure(provenance);
                insufficient |= isInsufficient(provenance);
            }
        } else if (spec.requiresProvenance) {
            insufficient = true;
            findings.add("UNVERIFIED: provenance cannot be checked without records or metadata");
        }

        if (spec.requiresBaseline) {
            Outcome baseline = checkBaseline(spec, bundleRoot, artifacts, findings);
            hardFailure |= isFailure(baseline);
            insufficient |= isInsufficient(baseline);
        }
        if (spec.requiresPostRun) {
            Outcome postRun = checkPostRun(spec, bundleRoot, artifacts, findings);
            hardFailure |= isFailure(postRun);
            insufficient |= isInsufficient(postRun);
        }
        if (spec.requiresControl) {
            Outcome control = checkControl(spec, bundleRoot, artifacts, records, findings);
            hardFailure |= isFailure(control);
            insufficient |= isInsufficient(control);
        }

        Verdict verdict;
        if (hardFailure) {
            verdict = Verdict.FAIL;
        } else if (insufficient) {
            verdict = Verdict.UNVERIFIED;
        } else {
            verdict = Verdict.PASS;
        }
        return new Result(spec.id, verdict, findings, artifacts);
    }

    private Outcome checkRequiredFields(CriterionSpec spec, List<Map<String, Object>> records, List<String> findings) {
        if (spec.requiredRecordFields.isEmpty()) {
            return Outcome.OK;
        }
        Set<String> missing = new HashSet<>();
        for (Map<String, Object> record : records) {
            for (String field : spec.requiredRecordFields) {
                if (!record.containsKey(field) || record.get(field) == null) {
                    missing.add(field);
                }
            }
        }
        if (!missing.isEmpty()) {
            findings.add("UNVERIFIED: record(s) missing required field(s): " + String.join(", ", missing));
            return Outcome.INSUFFICIENT;
        }
        findings.add("PASS: every record carries required fields");
        return Outcome.OK;
    }

    private Outcome checkUniqueFields(CriterionSpec spec, List<Map<String, Object>> records, List<String> findings) {
        boolean failed = false;
        for (String field : spec.uniqueFields) {
            Set<String> seen = new HashSet<>();
            for (Map<String, Object> record : records) {
                Object value = record.get(field);
                if (value == null) {
                    continue;
                }
                if (!seen.add(String.valueOf(value))) {
                    findings.add("FAIL: duplicate " + field + " value: " + value);
                    failed = true;
                }
            }
        }
        return failed ? Outcome.FAIL : Outcome.OK;
    }

    private Outcome checkMonotonicTicks(CriterionSpec spec, List<Map<String, Object>> records, List<String> findings) {
        boolean failed = false;
        boolean unparsed = false;
        for (String field : spec.monotonicTickFields) {
            Double previous = null;
            for (Map<String, Object> record : records) {
                Double value = numberValue(record.get(field));
                if (value == null) {
                    findings.add("UNVERIFIED: non-numeric tick field " + field);
                    unparsed = true;
                    continue;
                }
                if (value < 0) {
                    findings.add("FAIL: negative tick in " + field + ": " + value);
                    failed = true;
                }
                if (previous != null && value < previous) {
                    findings.add("FAIL: tick regression in " + field + ": " + previous + " -> " + value);
                    failed = true;
                }
                previous = value;
            }
        }
        if (failed) {
            return Outcome.FAIL;
        }
        if (unparsed) {
            return Outcome.INSUFFICIENT;
        }
        if (!spec.monotonicTickFields.isEmpty()) {
            findings.add("PASS: tick fields are non-negative and non-decreasing");
        }
        return Outcome.OK;
    }

    private Outcome checkRunIdentity(CriterionSpec spec, List<Map<String, Object>> records,
                                     Map<String, Object> metadata, List<String> findings) {
        if (!spec.requiresRunIdentity) {
            return Outcome.OK;
        }
        Set<String> runIds = new HashSet<>();
        boolean missing = false;
        for (Map<String, Object> record : records) {
            String runId = stringValue(record.get("run_id"));
            if (runId == null || runId.isBlank()) {
                findings.add("UNVERIFIED: record missing run_id");
                missing = true;
            } else {
                runIds.add(runId);
            }
        }
        if (metadata != null) {
            String metadataRunId = stringValue(metadata.get("run_id"));
            if (metadataRunId != null && !metadataRunId.isBlank()) {
                runIds.add(metadataRunId);
            }
        }
        if (runIds.size() > 1) {
            findings.add("FAIL: records span multiple run_id values: " + runIds);
            return Outcome.FAIL;
        }
        if (runIds.isEmpty() || missing) {
            findings.add("UNVERIFIED: no single run_id present");
            return Outcome.INSUFFICIENT;
        }
        findings.add("PASS: single run_id " + runIds.iterator().next());
        return Outcome.OK;
    }

    private Outcome checkProvenance(Map<String, Object> metadata, List<Map<String, Object>> records,
                                    List<String> findings) {
        Object provenance = metadata == null ? null : metadata.get("provenance");
        if (provenance == null) {
            for (Map<String, Object> record : records) {
                if (record.get("provenance") != null) {
                    provenance = record.get("provenance");
                    break;
                }
            }
        }
        if (!(provenance instanceof Map<?, ?> map)) {
            findings.add("UNVERIFIED: provenance object absent");
            return Outcome.INSUFFICIENT;
        }
        Object verified = map.get("provenance_verified");
        Object complete = map.get("provenance_complete");
        if (Boolean.TRUE.equals(verified) || Boolean.TRUE.equals(complete)) {
            findings.add("PASS: provenance present and marked complete/verified");
            return Outcome.OK;
        }
        Object source = map.get("source");
        if (source instanceof Map<?, ?> sourceMap) {
            Object commit = sourceMap.get("git_commit");
            if (commit != null && !commit.toString().isBlank() && !"unavailable".equalsIgnoreCase(commit.toString())) {
                findings.add("PASS: provenance carries git_commit");
                return Outcome.OK;
            }
        }
        findings.add("UNVERIFIED: provenance present but not complete/verified");
        return Outcome.INSUFFICIENT;
    }

    private Outcome checkTimestamps(List<Map<String, Object>> records, List<String> findings) {
        Instant now = clock.instant();
        boolean failed = false;
        boolean unparsed = false;
        for (Map<String, Object> record : records) {
            for (String field : List.of("timestamp", "start_time", "end_time")) {
                Object value = record.get(field);
                if (!(value instanceof String text) || text.isBlank()) {
                    continue;
                }
                try {
                    Instant instant = Instant.parse(text);
                    if (instant.isAfter(now.plus(FUTURE_TOLERANCE))) {
                        findings.add("FAIL: future timestamp in " + field + ": " + text);
                        failed = true;
                    }
                } catch (DateTimeParseException e) {
                    findings.add("UNVERIFIED: unparseable timestamp in " + field + ": " + text);
                    unparsed = true;
                }
            }
        }
        if (failed) {
            return Outcome.FAIL;
        }
        if (unparsed) {
            return Outcome.INSUFFICIENT;
        }
        findings.add("PASS: no future timestamps");
        return Outcome.OK;
    }

    private Outcome checkBaseline(CriterionSpec spec, Path root, List<Artifact> artifacts, List<String> findings) {
        Path baseline = resolve(root, artifacts, spec.baselineArtifact == null ? "baseline.json" : spec.baselineArtifact);
        if (baseline == null) {
            findings.add("UNVERIFIED: baseline artifact missing");
            return Outcome.INSUFFICIENT;
        }
        Map<String, Object> object = readObjectIfPresent(baseline, findings);
        Double tick = object == null ? null : extractTick(object);
        if (tick == null) {
            findings.add("UNVERIFIED: baseline artifact has no numeric tick");
            return Outcome.INSUFFICIENT;
        }
        findings.add("PASS: baseline artifact present at tick " + tick);
        return Outcome.OK;
    }

    private Outcome checkPostRun(CriterionSpec spec, Path root, List<Artifact> artifacts, List<String> findings) {
        Path post = resolve(root, artifacts, spec.postRunArtifact == null ? "post_run.json" : spec.postRunArtifact);
        if (post == null) {
            findings.add("UNVERIFIED: post-run artifact missing");
            return Outcome.INSUFFICIENT;
        }
        Map<String, Object> object = readObjectIfPresent(post, findings);
        Double tick = object == null ? null : extractTick(object);
        if (tick == null) {
            findings.add("UNVERIFIED: post-run artifact has no numeric tick");
            return Outcome.INSUFFICIENT;
        }
        Path baseline = resolve(root, artifacts, spec.baselineArtifact == null ? "baseline.json" : spec.baselineArtifact);
        if (baseline != null) {
            Map<String, Object> baselineObject = readObjectIfPresent(baseline, findings);
            Double baselineTick = baselineObject == null ? null : extractTick(baselineObject);
            if (baselineTick != null && tick < baselineTick) {
                findings.add("FAIL: post-run tick " + tick + " precedes baseline tick " + baselineTick);
                return Outcome.FAIL;
            }
        }
        findings.add("PASS: post-run artifact present at tick " + tick);
        return Outcome.OK;
    }

    private Outcome checkControl(CriterionSpec spec, Path root, List<Artifact> artifacts,
                                 List<Map<String, Object>> treatmentRecords, List<String> findings) {
        Path control = resolve(root, artifacts, spec.controlArtifact == null ? "control.json" : spec.controlArtifact);
        if (control == null) {
            findings.add("UNVERIFIED: control artifact missing");
            return Outcome.INSUFFICIENT;
        }
        Map<String, Object> controlObject = readObjectIfPresent(control, findings);
        if (controlObject == null) {
            findings.add("UNVERIFIED: control artifact is not a JSON object");
            return Outcome.INSUFFICIENT;
        }
        Object independent = controlObject.get("independent");
        if (Boolean.FALSE.equals(independent)) {
            findings.add("FAIL: control artifact declares independent=false");
            return Outcome.FAIL;
        }
        String controlRunId = stringValue(controlObject.get("run_id"));
        Set<String> treatmentRunIds = new HashSet<>();
        for (Map<String, Object> record : treatmentRecords) {
            String runId = stringValue(record.get("run_id"));
            if (runId != null) {
                treatmentRunIds.add(runId);
            }
        }
        if (controlRunId != null && treatmentRunIds.contains(controlRunId)) {
            findings.add("FAIL: control shares run_id with treatment: " + controlRunId);
            return Outcome.FAIL;
        }
        findings.add("PASS: control artifact present and distinct");
        return Outcome.OK;
    }

    private static Double extractTick(Map<String, Object> object) {
        for (String key : List.of("tick", "world_tick", "game_tick", "final_tick", "start_tick", "t0_tick")) {
            Double value = numberValue(object.get(key));
            if (value != null) {
                return value;
            }
        }
        return null;
    }

    private Map<String, Object> readObjectIfPresent(Path path, List<String> findings) {
        if (path == null || !Files.isRegularFile(path)) {
            return null;
        }
        try {
            return Json.parseObject(Files.readString(path, StandardCharsets.UTF_8));
        } catch (IOException e) {
            findings.add("UNVERIFIED: cannot read " + path.getFileName() + ": " + e.getMessage());
            return null;
        } catch (IllegalArgumentException e) {
            findings.add("FAIL: malformed JSON in " + path.getFileName() + ": " + e.getMessage());
            return null;
        }
    }

    private static List<Map<String, Object>> readRecords(Path path) {
        List<Map<String, Object>> records = new ArrayList<>();
        try {
            List<String> lines = Files.readAllLines(path, StandardCharsets.UTF_8);
            for (int i = 0; i < lines.size(); i++) {
                String line = lines.get(i).trim();
                if (line.isEmpty()) {
                    continue;
                }
                try {
                    Object parsed = Json.parse(line);
                    if (!(parsed instanceof Map<?, ?> map)) {
                        throw new IllegalArgumentException("record is not a JSON object");
                    }
                    @SuppressWarnings("unchecked")
                    Map<String, Object> record = (Map<String, Object>) map;
                    records.add(record);
                } catch (IllegalArgumentException e) {
                    throw new IllegalArgumentException("line " + (i + 1) + ": " + e.getMessage(), e);
                }
            }
        } catch (IOException e) {
            throw new UncheckedIOException(e);
        }
        return records;
    }

    private static List<Artifact> listArtifacts(Path root) {
        List<Artifact> artifacts = new ArrayList<>();
        try (Stream<Path> stream = Files.walk(root)) {
            stream.filter(Files::isRegularFile)
                .sorted()
                .forEach(path -> {
                    String relative = root.relativize(path).toString().replace('\\', '/');
                    try {
                        artifacts.add(new Artifact(relative, Files.size(path), sha256(path)));
                    } catch (IOException e) {
                        artifacts.add(new Artifact(relative, -1L, "unavailable"));
                    }
                });
        } catch (IOException e) {
            throw new UncheckedIOException(e);
        }
        return artifacts;
    }

    private static Path resolve(Path root, List<Artifact> artifacts, String pattern) {
        if (pattern == null || pattern.isBlank()) {
            return null;
        }
        for (Artifact artifact : artifacts) {
            if (matches(artifact.relativePath(), pattern)) {
                return root.resolve(artifact.relativePath());
            }
        }
        return null;
    }

    private static boolean matches(String relative, String pattern) {
        String normalized = pattern.replace('\\', '/');
        if (normalized.contains("*") || normalized.contains("?")) {
            return globToRegex(normalized).matcher(relative).matches();
        }
        if (relative.equals(normalized)) {
            return true;
        }
        int slash = relative.lastIndexOf('/');
        return slash >= 0 && relative.substring(slash + 1).equals(normalized);
    }

    private static java.util.regex.Pattern globToRegex(String glob) {
        StringBuilder regex = new StringBuilder("^");
        for (int i = 0; i < glob.length(); i++) {
            char c = glob.charAt(i);
            switch (c) {
                case '*' -> regex.append("[^/]*");
                case '?' -> regex.append("[^/]");
                case '.', '(', ')', '+', '|', '^', '$', '@', '%' -> regex.append('\\').append(c);
                default -> regex.append(c);
            }
        }
        regex.append('$');
        return java.util.regex.Pattern.compile(regex.toString());
    }

    private static String stringValue(Object value) {
        return value instanceof String text ? text : null;
    }

    private static Double numberValue(Object value) {
        if (value instanceof Number number) {
            return number.doubleValue();
        }
        if (value instanceof String text) {
            try {
                return Double.parseDouble(text);
            } catch (NumberFormatException e) {
                return null;
            }
        }
        return null;
    }

    private static String sha256(Path path) throws IOException {
        try {
            MessageDigest digest = MessageDigest.getInstance("SHA-256");
            try (var in = Files.newInputStream(path)) {
                byte[] buffer = new byte[8192];
                int read;
                while ((read = in.read(buffer)) >= 0) {
                    if (read > 0) {
                        digest.update(buffer, 0, read);
                    }
                }
            }
            StringBuilder hex = new StringBuilder();
            for (byte b : digest.digest()) {
                hex.append(Character.forDigit((b >> 4) & 0xf, 16));
                hex.append(Character.forDigit(b & 0xf, 16));
            }
            return hex.toString();
        } catch (NoSuchAlgorithmException e) {
            throw new IllegalStateException("SHA-256 unavailable", e);
        }
    }

    /** Convenience for tooling that wants the verdict vocabulary as stable strings. */
    public static Map<String, String> vocabulary() {
        Map<String, String> map = new LinkedHashMap<>();
        for (Verdict verdict : Verdict.values()) {
            map.put(verdict.name(), verdict.name());
        }
        return map;
    }
}
