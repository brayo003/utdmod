package com.utdmod.reference.util;

import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

/**
 * Minimal line-oriented {@code key = value} reader for Phase 3 fixtures and experiment
 * specifications. Repeated keys are preserved in insertion order.
 */
public final class SimpleProperties {
    private final Map<String, List<String>> values = new LinkedHashMap<>();
    private final Path source;

    private SimpleProperties(Path source) {
        this.source = source;
    }

    public static SimpleProperties load(Path file) throws IOException {
        SimpleProperties props = new SimpleProperties(file);
        for (String rawLine : Files.readAllLines(file, StandardCharsets.UTF_8)) {
            String line = rawLine;
            int comment = line.indexOf('#');
            if (comment >= 0) {
                line = line.substring(0, comment);
            }
            line = line.trim();
            if (line.isEmpty()) {
                continue;
            }
            int eq = line.indexOf('=');
            if (eq <= 0) {
                throw new IllegalArgumentException("malformed line in " + file + ": " + rawLine);
            }
            String key = line.substring(0, eq).trim();
            String value = line.substring(eq + 1).trim();
            props.values.computeIfAbsent(key, k -> new ArrayList<>()).add(value);
        }
        return props;
    }

    public Path source() {
        return source;
    }

    public boolean has(String key) {
        return values.containsKey(key);
    }

    public String scalar(String key, String fallback) {
        List<String> list = values.get(key);
        return list == null || list.isEmpty() ? fallback : list.get(list.size() - 1);
    }

    public String required(String key) {
        List<String> list = values.get(key);
        if (list == null || list.isEmpty()) {
            throw new IllegalArgumentException("missing required key '" + key + "' in " + source);
        }
        return list.get(list.size() - 1);
    }

    public List<String> all(String key) {
        return values.getOrDefault(key, List.of());
    }

    public int integer(String key, int fallback) {
        return Integer.parseInt(scalar(key, Integer.toString(fallback)).trim());
    }

    public long longValue(String key, long fallback) {
        return Long.parseLong(scalar(key, Long.toString(fallback)).trim());
    }

    public double doubleValue(String key, double fallback) {
        return Double.parseDouble(scalar(key, Double.toString(fallback)).trim());
    }

    public boolean bool(String key, boolean fallback) {
        return Boolean.parseBoolean(scalar(key, Boolean.toString(fallback)).trim());
    }

    public Map<String, List<String>> view() {
        return java.util.Collections.unmodifiableMap(values);
    }

    public static String[] csv(String value) {
        String[] parts = value.split(",", -1);
        for (int i = 0; i < parts.length; i++) {
            parts[i] = parts[i].trim();
        }
        return parts;
    }

    public static double[] csvDoubles(String value, int expected, String where) {
        String[] parts = csv(value);
        if (parts.length < expected) {
            throw new IllegalArgumentException(where + " expected " + expected + " values: " + value);
        }
        double[] out = new double[parts.length];
        for (int i = 0; i < parts.length; i++) {
            out[i] = Double.parseDouble(parts[i]);
        }
        return out;
    }
}
