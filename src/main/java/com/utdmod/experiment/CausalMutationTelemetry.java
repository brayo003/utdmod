package com.utdmod.experiment;

import java.io.*;
import java.nio.charset.StandardCharsets;
import java.nio.file.*;
import java.util.*;
import java.util.concurrent.locks.ReentrantLock;

/** Persistent local causal-attribution telemetry for UTD-owned world mutations. */
public final class CausalMutationTelemetry {
    public static final int SCHEMA_VERSION = 1;
    private static final String DIR_ROOT = "utd_logs/causal_mutations";
    private final ReentrantLock lock = new ReentrantLock();
    private static final CausalMutationTelemetry INSTANCE = new CausalMutationTelemetry();
    private Path dir; private FileWriter writer; private long seq; private volatile String lastError; private boolean closed;

    public static CausalMutationTelemetry getInstance() { return INSTANCE; }

    public String beginSession(String experimentId) {
        lock.lock();
        try {
            String session = "cmt-" + System.currentTimeMillis();
            dir = Paths.get(DIR_ROOT, session);
            Files.createDirectories(dir);
            seq = 0; lastError = null; closed = false; writer = null;
            Files.write(dir.resolve("session.json"),
                List.of("{\"sessionId\":\"" + session + "\",\"experimentId\":\""
                    + (experimentId == null ? "" : experimentId) + "\",\"startedAt\":\""
                    + new java.util.Date().toInstant() + "\",\"interrupted\":false}"));
            return session;
        } catch (IOException ex) { lastError = ex.toString(); return null; }
        finally { lock.unlock(); }
    }

    public String newTraceId() { return "trace-" + System.nanoTime(); }

    public synchronized void emit(String event, String subsystem, String clazz, String method,
                                  Map<String, Object> fields) {
        if (closed) return;
        lock.lock();
        try {
            // No session opened: stay inert instead of NPE-ing on a null directory. A missing
            // session is recorded as an error so the state is observable rather than silent.
            if (dir == null) { lastError = "emit before beginSession"; return; }
            if (writer == null) writer = new FileWriter(dir.resolve("mutations.jsonl").toFile());
            StringBuilder sb = new StringBuilder("{");
            sb.append("\"schemaVersion\":").append(SCHEMA_VERSION);
            sb.append(",\"event\":\"").append(event).append("\"");
            sb.append(",\"seq\":").append(++seq);
            sb.append(",\"subsystem\":\"").append(subsystem).append("\"");
            sb.append(",\"class\":\"").append(clazz).append("\"");
            sb.append(",\"method\":\"").append(method).append("\"");
            if (fields != null) fields.forEach((k, v) -> sb.append(",\"").append(k).append("\":").append(json(v)));
            sb.append("}\n");
            writer.write(sb.toString()); writer.flush();
        } catch (IOException ex) { lastError = ex.toString(); }
        finally { lock.unlock(); }
    }

    public synchronized void close(boolean graceful) {
        lock.lock();
        try { if (writer != null) { writer.flush(); writer.close(); }
              if (dir == null) return;
              Path f = dir.resolve("session.json");
              Files.write(f, List.of(Files.readString(f, StandardCharsets.UTF_8).replace("\"interrupted\":false",
                  "\"interrupted\":" + !graceful))); }
        catch (IOException ex) { lastError = ex.toString(); }
        finally { closed = true; writer = null; lock.unlock(); }
    }

    public String lastError() { return lastError; }
    public Path sessionDir() { return dir; }

    static String json(Object v) {
        if (v == null) return "null";
        if (v instanceof Number || v instanceof Boolean) return String.valueOf(v);
        if (v instanceof String s) return "\"" + s.replace("\\", "\\\\").replace("\"", "\\\"") + "\"";
        return "\"" + String.valueOf(v).replace("\\", "\\\\").replace("\"", "\\\"") + "\"";
    }
}
