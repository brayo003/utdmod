package com.utdmod.replay;

import com.utdmod.tension.AspectType;

import java.io.BufferedReader;
import java.io.IOException;
import java.io.InputStream;
import java.io.InputStreamReader;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.EnumMap;
import java.util.List;
import java.util.Map;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

/**
 * Minimal JSONL loader for semantic replay fixtures (no external JSON library).
 * Preserves provenance, certainty, and calibration flags through to {@link SemanticReplayEvent}.
 */
public final class SemanticReplayFixtureLoader {
    private static final Pattern TICK = Pattern.compile("\"tick\"\\s*:\\s*(-?\\d+)");
    private static final Pattern CHUNK_X = Pattern.compile("\"chunk_x\"\\s*:\\s*(-?\\d+)");
    private static final Pattern CHUNK_Z = Pattern.compile("\"chunk_z\"\\s*:\\s*(-?\\d+)");
    private static final Pattern EVENT_TYPE = Pattern.compile("\"event_type\"\\s*:\\s*\"([^\"]+)\"");
    private static final Pattern SOURCE = Pattern.compile("\"source_id\"\\s*:\\s*\"([^\"]+)\"");
    private static final Pattern MAG = Pattern.compile("\"disturbance_magnitude\"\\s*:\\s*(-?\\d+(?:\\.\\d+)?(?:[eE][-+]?\\d+)?)");
    private static final Pattern PROVENANCE = Pattern.compile("\"provenance\"\\s*:\\s*\"([^\"]+)\"");
    private static final Pattern CERTAINTY = Pattern.compile("\"certainty\"\\s*:\\s*\"([^\"]+)\"");
    private static final Pattern CALIBRATE = Pattern.compile("\"calibrate_coefficients\"\\s*:\\s*(true|false)");
    private static final Pattern EMPIRICAL_REF = Pattern.compile("\"empirical_source_ref\"\\s*:\\s*\"([^\"]+)\"");
    private static final Pattern ASPECT_PAIR = Pattern.compile("\"([a-z_]+)\"\\s*:\\s*(-?\\d+(?:\\.\\d+)?(?:[eE][-+]?\\d+)?)");

    private SemanticReplayFixtureLoader() {}

    public static List<SemanticReplayEvent> loadPerturbationsFromClasspath(String resourcePath) throws IOException {
        InputStream in = SemanticReplayFixtureLoader.class.getClassLoader().getResourceAsStream(resourcePath);
        if (in == null) {
            throw new IOException("Missing classpath resource: " + resourcePath);
        }
        return loadPerturbations(in);
    }

    public static List<SemanticReplayEvent> loadPerturbationsFromPath(Path path) throws IOException {
        try (InputStream in = Files.newInputStream(path)) {
            return loadPerturbations(in);
        }
    }

    public static List<SemanticReplayEvent> loadPerturbations(InputStream in) throws IOException {
        List<SemanticReplayEvent> events = new ArrayList<>();
        try (BufferedReader reader = new BufferedReader(new InputStreamReader(in, StandardCharsets.UTF_8))) {
            String line;
            int lineNo = 0;
            while ((line = reader.readLine()) != null) {
                lineNo++;
                line = line.trim();
                if (line.isEmpty() || !line.contains("\"semantic_perturbation\"")) {
                    continue;
                }
                try {
                    events.add(parsePerturbation(line));
                } catch (IllegalArgumentException ex) {
                    throw new IOException("Malformed semantic perturbation at line " + lineNo + ": " + ex.getMessage(), ex);
                }
            }
        }
        return events;
    }

    static SemanticReplayEvent parsePerturbation(String jsonLine) {
        if (jsonLine == null || jsonLine.isBlank()) {
            throw new IllegalArgumentException("empty perturbation line");
        }
        // Require tick when the line claims to be a semantic_perturbation.
        Matcher tickMatcher = TICK.matcher(jsonLine);
        if (!tickMatcher.find()) {
            throw new IllegalArgumentException("missing tick");
        }
        long tick = Long.parseLong(tickMatcher.group(1));

        int cx = (int) matchLong(CHUNK_X, jsonLine, 0L);
        int cz = (int) matchLong(CHUNK_Z, jsonLine, 0L);
        String type = matchString(EVENT_TYPE, jsonLine, "UNKNOWN");
        String source = matchString(SOURCE, jsonLine, "synthetic");

        Matcher magMatcher = MAG.matcher(jsonLine);
        double mag = 0.0;
        if (magMatcher.find()) {
            mag = Double.parseDouble(magMatcher.group(1));
            if (!Double.isFinite(mag)) {
                throw new IllegalArgumentException("non-finite disturbance_magnitude");
            }
        }

        Map<AspectType, Double> aspects = new EnumMap<>(AspectType.class);
        int aspectsIdx = jsonLine.indexOf("\"aspect_inputs\"");
        if (aspectsIdx >= 0) {
            int brace = jsonLine.indexOf('{', aspectsIdx);
            int end = jsonLine.indexOf('}', brace + 1);
            if (brace >= 0 && end > brace) {
                String body = jsonLine.substring(brace + 1, end);
                Matcher m = ASPECT_PAIR.matcher(body);
                while (m.find()) {
                    AspectType a = AspectType.fromId(m.group(1));
                    if (a != null) {
                        double av = Double.parseDouble(m.group(2));
                        if (!Double.isFinite(av)) {
                            throw new IllegalArgumentException("non-finite aspect_inputs." + m.group(1));
                        }
                        aspects.put(a, av);
                    }
                }
            }
        }

        EventProvenance provenance;
        String provenanceRaw = matchString(PROVENANCE, jsonLine, null);
        if (provenanceRaw != null) {
            provenance = EventProvenance.fromId(provenanceRaw);
        } else {
            // Legacy fixtures: map certainty tags when present.
            String certaintyHint = matchString(CERTAINTY, jsonLine, "");
            if ("reward_confirmed".equalsIgnoreCase(certaintyHint)) {
                provenance = EventProvenance.MINERL_REWARD_CONFIRMED;
            } else if (source != null && source.startsWith("minerl_")) {
                provenance = EventProvenance.MINERL_REWARD_CONFIRMED;
            } else {
                provenance = EventProvenance.SYNTHETIC;
            }
        }
        String certainty = matchString(CERTAINTY, jsonLine, "");
        boolean calibrate = "true".equalsIgnoreCase(matchString(CALIBRATE, jsonLine, "false"));
        String empiricalRef = matchString(EMPIRICAL_REF, jsonLine, null);

        return new SemanticReplayEvent(tick, cx, cz, type, source, mag, aspects,
            provenance, certainty, calibrate, empiricalRef);
    }

    private static long matchLong(Pattern p, String s, long def) {
        Matcher m = p.matcher(s);
        return m.find() ? Long.parseLong(m.group(1)) : def;
    }

    private static double matchDouble(Pattern p, String s, double def) {
        Matcher m = p.matcher(s);
        return m.find() ? Double.parseDouble(m.group(1)) : def;
    }

    private static String matchString(Pattern p, String s, String def) {
        Matcher m = p.matcher(s);
        return m.find() ? m.group(1) : def;
    }
}
