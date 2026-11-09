package com.utdmod.experiment.harness;

import com.utdmod.core.TensionServerTick;
import net.fabricmc.fabric.api.event.lifecycle.v1.ServerTickEvents;

import java.io.IOException;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.concurrent.atomic.AtomicLong;

/**
 * Server-side registry and tick driver for {@link ExperimentHarness} instances.
 *
 * <p>Owns unique experiment identifiers, advances every active harness once per server tick, and on
 * termination persists the machine-readable record plus a human-readable report via
 * {@link HarnessArtifacts}. Completed records are retained so later runs can be compared for
 * reproducibility.
 *
 * <p>The manager is intentionally free of world access: it receives an already-constructed
 * {@link HarnessObservationSource} and {@link HarnessInterventionRunner}, so it can be driven
 * headlessly in tests.
 */
public final class ExperimentHarnessManager {

  /** Sink for completed-record artifacts; replaceable for headless tests. */
  public interface ArtifactSink {
    void accept(HarnessRecord record, Map<String, Object> analysis);
  }

  private static final Map<String, ExperimentHarness> ACTIVE = new LinkedHashMap<>();
  private static final List<HarnessRecord> COMPLETED = new ArrayList<>();
  private static final AtomicLong ID_SEQ = new AtomicLong();

  private static ArtifactSink sink = ExperimentHarnessManager::writeArtifacts;

  private ExperimentHarnessManager() {}

  /** Registers the server tick hook. Safe to call once during mod initialization. */
  public static void register() {
    ServerTickEvents.END_SERVER_TICK.register(
        server -> tick(TensionServerTick.getTickCounter()));
  }

  /** Creates a unique experiment id, e.g. {@code utd-1-mining}. */
  public static String nextId(String prefix) {
    long n = ID_SEQ.incrementAndGet();
    String p = (prefix == null || prefix.isBlank()) ? "exp" : prefix.toLowerCase();
    return "utd-" + n + "-" + p;
  }

  public static synchronized String start(
      HarnessMetadata metadata,
      HarnessProtocol protocol,
      HarnessObservationSource source,
      HarnessInterventionRunner runner) {
    ExperimentHarness harness = new ExperimentHarness(metadata, protocol, source, runner);
    ACTIVE.put(harness.id(), harness);
    return harness.id();
  }

  /** Advances all active harnesses. Call once per server tick with the server tick counter. */
  public static synchronized void tick(long serverTick) {
    if (ACTIVE.isEmpty()) {
      return;
    }
    List<ExperimentHarness> finished = new ArrayList<>();
    for (ExperimentHarness h : ACTIVE.values()) {
      h.tick(serverTick);
      if (h.isTerminal()) {
        finished.add(h);
      }
    }
    for (ExperimentHarness h : finished) {
      ACTIVE.remove(h.id());
      HarnessRecord record = h.record();
      COMPLETED.add(record);
      Map<String, Object> analysis = HarnessAnalysis.analyze(record, priorRuns(record));
      try {
        sink.accept(record, analysis);
      } catch (RuntimeException e) {
        record.missingDataWarnings.add("artifact write failed: " + e.getMessage());
      }
    }
  }

  private static List<HarnessRecord> priorRuns(HarnessRecord record) {
    List<HarnessRecord> prior = new ArrayList<>();
    for (HarnessRecord r : COMPLETED) {
      if (r != record && r.protocolId().equals(record.protocolId())) {
        prior.add(r);
      }
    }
    return prior;
  }

  public static synchronized boolean cancel(String experimentId) {
    ExperimentHarness h = ACTIVE.get(experimentId);
    if (h == null) {
      return false;
    }
    h.requestCancel();
    return true;
  }

  public static synchronized ExperimentHarness get(String experimentId) {
    return ACTIVE.get(experimentId);
  }

  public static synchronized List<ExperimentHarness> active() {
    return new ArrayList<>(ACTIVE.values());
  }

  public static synchronized List<HarnessRecord> completed() {
    return new ArrayList<>(COMPLETED);
  }

  public static synchronized HarnessRecord completedById(String experimentId) {
    for (HarnessRecord r : COMPLETED) {
      if (r.experimentId().equals(experimentId)) {
        return r;
      }
    }
    return null;
  }

  /** Replaces the artifact sink (used by headless tests to avoid touching the filesystem). */
  public static synchronized void setArtifactSink(ArtifactSink newSink) {
    sink = newSink == null ? ExperimentHarnessManager::writeArtifacts : newSink;
  }

  /** Clears all in-memory state. Intended for test isolation only. */
  public static synchronized void resetForTesting() {
    ACTIVE.clear();
    COMPLETED.clear();
    sink = ExperimentHarnessManager::writeArtifacts;
  }

  private static void writeArtifacts(HarnessRecord record, Map<String, Object> analysis) {
    try {
      HarnessArtifacts.write(record, analysis);
    } catch (IOException e) {
      throw new RuntimeException(e.getMessage(), e);
    }
  }
}
