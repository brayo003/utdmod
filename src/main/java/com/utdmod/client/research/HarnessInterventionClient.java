package com.utdmod.client.research;

import com.utdmod.experiment.harness.HarnessInterventionAction;
import com.utdmod.experiment.harness.HarnessInterventionState;
import com.utdmod.experiment.harness.HarnessProtocolType;
import com.utdmod.network.HarnessInterventionReportPacket;
import com.utdmod.network.HarnessInterventionRequestPacket;
import com.utdmod.research.agent.ResearchObjectiveType;
import net.minecraft.client.MinecraftClient;
import net.minecraft.util.math.BlockPos;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;

import java.util.function.Supplier;

/**
 * Client-side harness intervention handler.
 *
 * <p>This is the client half of the experimental bridge. The server-side harness sends a correlated
 * request; this handler resolves a {@link ClientResearchExecutor} (Baritone-backed when available),
 * acknowledges the request, reports whether Baritone is actually available, drives the task and
 * reports the observed lifecycle back. Every Baritone-facing call happens on the client thread
 * because {@link HarnessInterventionRequestPacket} dispatches the handler through
 * {@code client.execute(...)}.
 *
 * <p>Nothing here is optimistic: a request that cannot be executed is reported {@code UNAVAILABLE}
 * with the probe reason, never silently accepted. Crucially, the Baritone-facing startup call is
 * guarded: an operator that throws (as Baritone's {@code BlockOptionalMeta} constructor once did
 * during a resource reload) is reported as a correlated terminal {@code FAILED}, so the exception
 * can never escape onto Minecraft's task executor where it would be silently swallowed and leave
 * the server waiting forever.
 */
public final class HarnessInterventionClient {
  private static final Logger LOGGER = LoggerFactory.getLogger("UTDMod-harness-client");

  private static final HarnessInterventionClient INSTANCE = new HarnessInterventionClient();

  /** Ticks (client world time) allowed for the Baritone task to visibly start after acknowledgement. */
  static final long START_GRACE_TICKS = 20L * 90L;

  /** Upper bound on the exception message echoed into routine telemetry. */
  private static final int MAX_FAILURE_DETAIL_CHARS = 160;

  /** The report transport, isolated so tests can capture reports without a live network. */
  @FunctionalInterface
  interface ReportSink {
    void send(
        String interventionId,
        String experimentId,
        HarnessInterventionState state,
        boolean baritoneAvailable,
        String detail,
        BlockPos pos);
  }

  private boolean handlersInstalled;
  private ClientResearchExecutor executor;

  /** Resolves Baritone availability; injectable so the startup path is testable headlessly. */
  private Supplier<BaritoneClientIntegration.Availability> availabilityProbe =
      BaritoneClientIntegration::probe;

  private ReportSink reportSink = HarnessInterventionReportPacket::send;

  private String activeInterventionId;
  private String activeExperimentId;
  private HarnessProtocolType activeType;
  private long startWorldTick = -1L;
  private long lastWorldTick = -1L;
  private boolean runningReported;
  private boolean observedActive;

  private HarnessInterventionClient() {}

  public static HarnessInterventionClient get() {
    return INSTANCE;
  }

  public void installHandlers() {
    if (handlersInstalled) {
      return;
    }
    handlersInstalled = true;
    HarnessInterventionRequestPacket.registerClient(this::onRequest);
  }

  /** Called on world join/disconnect: drops any stale executor and in-flight intervention. */
  public void onWorldJoin(MinecraftClient client) {
    executor = null;
    clearActive();
  }

  /** Advances the executor and the intervention state machine. Must be called on the client thread. */
  public void tick(MinecraftClient client) {
    if (executor != null) {
      executor.tick();
    }
    if (activeInterventionId == null || client == null || client.world == null) {
      return;
    }
    long now = client.world.getTime();
    lastWorldTick = now;
    BlockPos pos = client.player == null ? BlockPos.ORIGIN : client.player.getBlockPos();
    boolean active = executor != null && !executor.isIdle();
    if (active) {
      observedActive = true;
      if (!runningReported) {
        runningReported = true;
        report(HarnessInterventionState.RUNNING, true, "baritone task running", pos);
      }
      return;
    }
    if (observedActive) {
      report(HarnessInterventionState.COMPLETED, true, "baritone task stopped", pos);
      clearActive();
      return;
    }
    if (!runningReported && startWorldTick >= 0 && now - startWorldTick > START_GRACE_TICKS) {
      report(HarnessInterventionState.FAILED, true,
          "baritone task never started within " + START_GRACE_TICKS + " ticks", pos);
      stopExecutor();
      clearActive();
    }
  }

  private void onRequest(
      MinecraftClient client,
      HarnessInterventionAction action,
      String interventionId,
      String experimentId,
      HarnessProtocolType type,
      String blockId,
      int targetCount,
      int chunkX,
      int chunkZ,
      int centerX,
      int centerZ) {
    if (client == null || client.player == null) {
      return;
    }
    long now = client.world == null ? -1L : client.world.getTime();
    BlockPos pos = client.player.getBlockPos();
    lastWorldTick = now;
    if (LOGGER.isDebugEnabled()) {
      LOGGER.debug(
          "harness intervention request received intervention={} exp={} action={} type={} tick={}",
          interventionId, experimentId, action, type, now);
    }
    if (action == HarnessInterventionAction.CANCEL) {
      onCancel(interventionId, experimentId, pos);
      return;
    }
    if (executor == null) {
      executor = BaritoneClientIntegration.createExecutor(client);
    }
    startIntervention(interventionId, experimentId, type, blockId, targetCount,
        chunkX, chunkZ, centerX, centerZ, now, pos);
  }

  /**
   * Accepts and starts one intervention. Package-private and free of {@link MinecraftClient} so the
   * startup/exception path can be exercised headlessly. Reports {@code ACKNOWLEDGED} first and, if
   * the operator throws on startup, a correlated terminal {@code FAILED} instead of letting the
   * exception escape; no {@code RUNNING} is ever emitted for a failed start.
   */
  void startIntervention(
      String interventionId,
      String experimentId,
      HarnessProtocolType type,
      String blockId,
      int targetCount,
      int chunkX,
      int chunkZ,
      int centerX,
      int centerZ,
      long nowTick,
      BlockPos pos) {
    if (activeInterventionId != null && !activeInterventionId.equals(interventionId)) {
      reportFor(interventionId, experimentId, HarnessInterventionState.REJECTED, false,
          "another intervention is already running (" + activeInterventionId + ")", pos);
      return;
    }

    BaritoneClientIntegration.Availability availability = availabilityProbe.get();
    if (availability == null || !availability.available || executor == null || !executor.isAvailable()) {
      // Report against the *requested* intervention id: the active id is still null here, and an
      // unreported UNAVAILABLE leaves the server waiting for an acknowledgement it will never get.
      reportFor(interventionId, experimentId, HarnessInterventionState.UNAVAILABLE, false,
          availability == null || !availability.available
              ? availabilityReason(availability)
              : "no executable Baritone backend", pos);
      return;
    }

    activeInterventionId = interventionId;
    activeExperimentId = experimentId;
    activeType = type;
    runningReported = false;
    observedActive = false;
    startWorldTick = nowTick;

    report(HarnessInterventionState.ACKNOWLEDGED, true, "acknowledged by client", pos);

    BlockPos origin = new BlockPos(chunkX << 4, 0, chunkZ << 4);
    LOGGER.debug("harness executor startup attempted intervention={} exp={} type={} tick={}",
        interventionId, experimentId, type, nowTick);
    try {
      if (type == HarnessProtocolType.MINING) {
        executor.mineBlocks(blockId, targetCount);
      } else {
        executor.applyObjective(ResearchObjectiveType.GO_TO, origin, centerX, centerZ, new String[0]);
      }
      LOGGER.debug("harness executor startup succeeded intervention={} exp={} tick={}",
          interventionId, experimentId, nowTick);
      // The operator accepted the task. Report RUNNING at acceptance: Baritone can take tens of
      // seconds to acquire targets, and a delayed acquisition must not be mistaken for a task
      // that never started. Completion is still detected only after real activity is observed.
      runningReported = true;
      report(HarnessInterventionState.RUNNING, true, "baritone task accepted", pos);
    } catch (Throwable t) {
      // The operator failed to start. Report a correlated terminal failure for *this*
      // intervention and clear the active state so the tick loop can never later emit RUNNING.
      String detail = startupFailureDetail(t);
      LOGGER.warn("harness executor startup threw intervention={} exp={} tick={} detail={}",
          interventionId, experimentId, nowTick, detail);
      report(HarnessInterventionState.FAILED, true, detail, pos);
      clearActive();
    }
  }

  private void onCancel(String interventionId, String experimentId, BlockPos pos) {
    if (activeInterventionId == null || !activeInterventionId.equals(interventionId)) {
      report(HarnessInterventionState.CANCELLED, false,
          "cancel for unknown or already-finished intervention", pos);
      return;
    }
    stopExecutor();
    report(HarnessInterventionState.CANCELLED, true, "cancelled on client", pos);
    clearActive();
  }

  private void stopExecutor() {
    if (executor != null) {
      try {
        executor.applyObjective(ResearchObjectiveType.STOP, BlockPos.ORIGIN, 0, 0, new String[0]);
      } catch (Throwable t) {
        LOGGER.debug("harness executor stop threw: {}", t.getClass().getSimpleName());
      }
    }
  }

  private void report(
      HarnessInterventionState state, boolean baritoneAvailable, String detail, BlockPos pos) {
    reportFor(activeInterventionId, activeExperimentId, state, baritoneAvailable, detail, pos);
  }

  /** Sends a correlated report for an explicit intervention, including pre-adoption failures. */
  private void reportFor(
      String interventionId,
      String experimentId,
      HarnessInterventionState state,
      boolean baritoneAvailable,
      String detail,
      BlockPos pos) {
    if (interventionId == null) {
      return;
    }
    if (LOGGER.isDebugEnabled()) {
      LOGGER.debug("harness intervention report sent intervention={} exp={} state={} tick={}",
          interventionId, experimentId, state, lastWorldTick);
    }
    reportSink.send(interventionId, experimentId, state, baritoneAvailable, detail,
        pos == null ? BlockPos.ORIGIN : pos);
  }

  private static String availabilityReason(BaritoneClientIntegration.Availability availability) {
    if (availability == null) {
      return "baritone availability unknown";
    }
    return availability.reason + ": " + availability.detail;
  }

  /** A concise, bounded description of a startup exception: no stack trace, no unbounded text. */
  static String startupFailureDetail(Throwable t) {
    String type = t == null ? "Throwable" : t.getClass().getSimpleName();
    String message = t == null ? null : t.getMessage();
    StringBuilder sb = new StringBuilder("executor_startup_failed: ").append(type);
    if (message != null && !message.isBlank()) {
      String trimmed = message.length() > MAX_FAILURE_DETAIL_CHARS
          ? message.substring(0, MAX_FAILURE_DETAIL_CHARS) + "..."
          : message;
      sb.append(": ").append(trimmed);
    }
    return sb.toString();
  }

  private void clearActive() {
    activeInterventionId = null;
    activeExperimentId = null;
    activeType = null;
    runningReported = false;
    observedActive = false;
    startWorldTick = -1L;
  }

  /** @return the correlation id of the in-flight intervention, or {@code null}. */
  public String activeInterventionId() {
    return activeInterventionId;
  }

  /** @return the protocol type of the in-flight intervention, or {@code null}. */
  public HarnessProtocolType activeProtocolType() {
    return activeType;
  }

  // ---- test seams ----------------------------------------------------------------

  void setExecutorForTesting(ClientResearchExecutor executor) {
    this.executor = executor;
  }

  void setAvailabilityForTesting(BaritoneClientIntegration.Availability availability) {
    this.availabilityProbe = () -> availability;
  }

  void setReportSinkForTesting(ReportSink sink) {
    this.reportSink = sink == null ? HarnessInterventionReportPacket::send : sink;
  }

  /** Restores production collaborators and clears any in-flight state. */
  void resetForTesting() {
    executor = null;
    availabilityProbe = BaritoneClientIntegration::probe;
    reportSink = HarnessInterventionReportPacket::send;
    lastWorldTick = -1L;
    clearActive();
  }
}
