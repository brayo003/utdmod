package com.utdmod.marl.comm;

import com.google.gson.Gson;
import com.google.gson.JsonObject;

import java.io.BufferedWriter;
import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.StandardOpenOption;
import java.util.LinkedHashMap;
import java.util.Map;
import java.util.Properties;

/**
 * Structured JSONL telemetry for Phase 8 skeleton communication evidence. Disabled by
 * default; each line is flushed immediately so live evidence survives abrupt stops.
 */
public final class MarlPhase8Telemetry {
    public static final String KEY_ENABLED = "marl_phase8_telemetry_enabled";
    public static final String KEY_FILE = "marl_phase8_telemetry_file";

    private static final Gson GSON = new Gson();
    private static volatile boolean enabled = false;
    private static volatile Path outputPath;
    private static BufferedWriter writer;
    private static long linesWritten;

    private MarlPhase8Telemetry() {}

    public static void configure(Properties props) {
        boolean propEnabled = props != null && Boolean.parseBoolean(
            props.getProperty(KEY_ENABLED, "false"));
        String sysFile = System.getProperty("utd.phase8.telemetry_file");
        String sysDir = System.getProperty("utd.phase8.telemetry_dir");
        String file = props == null ? null : props.getProperty(KEY_FILE);
        if (sysFile != null && !sysFile.isBlank()) {
            file = sysFile;
        } else if ((file == null || file.isBlank()) && sysDir != null && !sysDir.isBlank()) {
            file = Path.of(sysDir, "marl_phase8_telemetry.jsonl").toString();
        }
        boolean sysEnabled = (sysFile != null && !sysFile.isBlank())
            || (sysDir != null && !sysDir.isBlank());
        enabled = propEnabled || sysEnabled;
        if (file == null || file.isBlank()) {
            file = "logs/marl_phase8_telemetry.jsonl";
        }
        outputPath = Path.of(file).toAbsolutePath();
        close();
    }

    public static boolean isEnabled() { return enabled; }

    public static Path outputPath() { return outputPath; }

    public static synchronized long linesWritten() { return linesWritten; }

    public static synchronized void event(String type, Map<String, Object> fields) {
        if (!enabled || type == null) return;
        try {
            if (writer == null) {
                Path path = outputPath;
                if (path == null) {
                    path = Path.of("logs", "marl_phase8_telemetry.jsonl").toAbsolutePath();
                    outputPath = path;
                }
                if (path.getParent() != null) Files.createDirectories(path.getParent());
                writer = Files.newBufferedWriter(path, StandardCharsets.UTF_8,
                    StandardOpenOption.CREATE, StandardOpenOption.APPEND);
            }
            JsonObject obj = new JsonObject();
            obj.addProperty("event", type);
            obj.addProperty("wall_time_ms", System.currentTimeMillis());
            if (fields != null) {
                for (Map.Entry<String, Object> entry : fields.entrySet()) {
                    if (entry.getKey() == null) continue;
                    obj.add(entry.getKey(), GSON.toJsonTree(entry.getValue()));
                }
            }
            writer.write(GSON.toJson(obj));
            writer.newLine();
            writer.flush();
            linesWritten++;
        } catch (IOException failure) {
            // Telemetry must never break the simulation; disable after first write failure.
            enabled = false;
        }
    }

    public static synchronized void close() {
        if (writer != null) {
            try {
                writer.flush();
                writer.close();
            } catch (IOException ignored) {
            }
            writer = null;
        }
    }

    public static Map<String, Object> fields(Object... keyValues) {
        Map<String, Object> map = new LinkedHashMap<>();
        for (int i = 0; i + 1 < keyValues.length; i += 2) {
            map.put(String.valueOf(keyValues[i]), keyValues[i + 1]);
        }
        return map;
    }

    public static void resetForTests() {
        close();
        enabled = false;
        outputPath = null;
        linesWritten = 0L;
    }
}
