package com.utdmod.experiment.harness;

import com.utdmod.network.HarnessInterventionRequestPacket;
import net.minecraft.server.network.ServerPlayerEntity;

import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.UUID;
import java.util.concurrent.atomic.AtomicLong;

/**
 * Server-side intervention runner that dispatches to the client-side Baritone executor over the
 * harness bridge.
 *
 * <p>This replaces the previous design in which the server tried to construct a client-only operator
 * directly and silently fell back to a no-op. The server now:
 *
 * <ol>
 *   <li>reserves a correlation id ({@code experimentId#n}) and sends a request to the owning client;
 *   <li>waits for the client to acknowledge (with an explicit acknowledgement timeout);
 *   <li>tracks the reported lifecycle, with an explicit task-start timeout and hard timeout;
 *   <li>measures the outcome independently via {@link InterventionBlockLedger}, never from the
 *       requested quantity;
 *   <li>propagates cancellation to the client and treats a client disconnect as a terminal state.
 * </ol>
 *
 * <p>An unavailable client produces {@code NOT_EXECUTED}; a client that connects but never mines
 * produces {@code FAILED}, never a fabricated success.
 */
public final class ClientLinkedHarnessInterventionRunner implements HarnessInterventionRunner {

  /** The thin seam that lets the runner be driven by a fake in tests instead of a real player. */
  public interface Transport {
    UUID targetId();

    boolean isConnected();

    void sendStart(
        String experimentId,
        String interventionId,
        HarnessProtocolType type,
        HarnessInterventionSpec spec,
        int centerX,
        int centerZ);

    void sendCancel(String experimentId, String interventionId);
  }

  static final long ACK_TIMEOUT_TICKS = 20L * 5L;
  static final long START_TIMEOUT_TICKS = 20L * 20L;
  static final long HARD_TIMEOUT_TICKS = 20L * 300L;

  private static final AtomicLong SEQUENCE = new AtomicLong();

  private final Transport transport;
  private final String experimentId;
  private final long ackTimeoutTicks;
  private final long startTimeoutTicks;
  private final long hardTimeoutTicks;

  private String interventionId;
  private HarnessInterventionSpec spec;
  private long startTick = -1L;
  private boolean cancelled;
  private boolean finished;

  public ClientLinkedHarnessInterventionRunner(Transport transport, String experimentId) {
    this(transport, experimentId, ACK_TIMEOUT_TICKS, START_TIMEOUT_TICKS, HARD_TIMEOUT_TICKS);
  }

  public ClientLinkedHarnessInterventionRunner(
      Transport transport,
      String experimentId,
      long ackTimeoutTicks,
      long startTimeoutTicks,
      long hardTimeoutTicks) {
    this.transport = transport;
    this.experimentId = experimentId == null ? "" : experimentId;
    this.ackTimeoutTicks = ackTimeoutTicks;
    this.startTimeoutTicks = startTimeoutTicks;
    this.hardTimeoutTicks = hardTimeoutTicks;
  }

  /** Production factory: dispatches to the client that issued the command. */
  public static ClientLinkedHarnessInterventionRunner forPlayer(
      ServerPlayerEntity player, String experimentId) {
    return new ClientLinkedHarnessInterventionRunner(new PlayerTransport(player), experimentId);
  }

  @Override
  public boolean isAvailable() {
    return transport != null && transport.isConnected();
  }

  @Override
  public String describe() {
    UUID target = transport == null ? null : transport.targetId();
    return "client-linked baritone operator (player=" + target + ")";
  }

  @Override
  public void start(HarnessInterventionSpec spec, long tick) {
    this.spec = spec;
    this.startTick = tick;
    this.cancelled = false;
    this.finished = false;
    this.interventionId = experimentId + "#" + SEQUENCE.incrementAndGet();
    if (transport == null || !transport.isConnected()) {
      return;
    }
    HarnessInterventionRegistry.reserve(interventionId, experimentId, transport.targetId(), tick);
    if (spec.type == HarnessProtocolType.MINING) {
      InterventionBlockLedger.begin(interventionId, transport.targetId(), blockId(),
          spec.targetChunk.x, spec.targetChunk.z);
    }
    int centerX = (spec.targetChunk.x << 4) + 8;
    int centerZ = (spec.targetChunk.z << 4) + 8;
    transport.sendStart(experimentId, interventionId, spec.type, spec, centerX, centerZ);
  }

  @Override
  public HarnessInterventionOutcome poll(long tick) {
    if (finished || interventionId == null) {
      return null;
    }
    long elapsed = tick - startTick;
    if (cancelled) {
      return finish(cancelledOutcome(tick));
    }
    HarnessInterventionRegistry.Session session = HarnessInterventionRegistry.get(interventionId);
    if (session == null) {
      return finish(notExecutedOutcome(tick, null, "intervention reservation lost"));
    }
    switch (session.state) {
      case COMPLETED:
        return finish(completedOutcome(tick, session));
      case FAILED:
        return finish(failedOutcome(tick, session, "client reported failure: " + session.detail));
      case CANCELLED:
        return finish(cancelledOutcome(tick));
      case UNAVAILABLE:
        return finish(notExecutedOutcome(tick, session,
            "client cannot execute: " + session.detail));
      case REJECTED:
        return finish(failedOutcome(tick, session, "client rejected request: " + session.detail));
      case DISCONNECTED:
        return session.startedTick >= 0
            ? finish(failedOutcome(tick, session, "client disconnected during execution"))
            : finish(notExecutedOutcome(tick, session, "client disconnected before execution"));
      case PENDING:
        if (elapsed > ackTimeoutTicks) {
          HarnessInterventionRegistry.remove(interventionId);
          return finish(notExecutedOutcome(tick, session,
              "no client acknowledgement within " + ackTimeoutTicks + " ticks"));
        }
        return null;
      case ACKNOWLEDGED:
        if (elapsed > startTimeoutTicks) {
          return finish(failedOutcome(tick, session,
              "baritone task never started within " + startTimeoutTicks + " ticks"));
        }
        return null;
      case RUNNING:
      default:
        if (elapsed > hardTimeoutTicks) {
          return finish(failedOutcome(tick, session,
              "hard timeout after " + hardTimeoutTicks + " ticks"));
        }
        return null;
    }
  }

  @Override
  public void cancel(long tick) {
    if (finished || interventionId == null) {
      return;
    }
    cancelled = true;
    if (transport != null && transport.isConnected()) {
      transport.sendCancel(experimentId, interventionId);
    }
  }

  @Override
  public HarnessInterventionOutcome abort(long tick, String reason) {
    if (finished || interventionId == null) {
      return null;
    }
    // Forward the stop to the client, then terminalize with whatever the server independently
    // observed: the block ledger is preserved here instead of being dropped with the reservation.
    if (transport != null && transport.isConnected()) {
      transport.sendCancel(experimentId, interventionId);
    }
    HarnessInterventionRegistry.Session session = HarnessInterventionRegistry.get(interventionId);
    return finish(observedOutcome(HarnessInterventionOutcome.Status.FAILED, tick, session, reason));
  }

  private HarnessInterventionOutcome finish(HarnessInterventionOutcome outcome) {
    finished = true;
    if (interventionId != null) {
      HarnessInterventionRegistry.remove(interventionId);
      InterventionBlockLedger.end(interventionId);
    }
    return outcome;
  }

  private HarnessInterventionOutcome completedOutcome(
      long tick, HarnessInterventionRegistry.Session session) {
    if (spec != null && spec.type == HarnessProtocolType.MINING) {
      InterventionBlockLedger.Result ledger = InterventionBlockLedger.snapshot(interventionId);
      int removed = ledger == null ? 0 : ledger.removed;
      int requested = requestedCount();
      // A2-remediation: completion requires the full requested count of valid removals.
      // removed > 0 is insufficient — a request for 64 must not complete after 1 removal.
      boolean meetsCount = requested > 0 ? removed >= requested : removed > 0;
      HarnessInterventionOutcome.Status status = meetsCount
          ? HarnessInterventionOutcome.Status.COMPLETED
          : HarnessInterventionOutcome.Status.FAILED;
      String reason = meetsCount
          ? null
          : "baritone task stopped but only " + removed + " of " + requested
              + " requested block removals were observed";
      return observedOutcome(status, tick, session, reason);
    }
    long started = session.startedTick >= 0 ? session.startedTick : startTick;
    return new HarnessInterventionOutcome(
        HarnessInterventionOutcome.Status.COMPLETED, true, false, 0, 0, 0,
        started, tick, null, List.of(), interventionId, baseVerification(session));
  }

  private HarnessInterventionOutcome failedOutcome(
      long tick, HarnessInterventionRegistry.Session session, String reason) {
    return observedOutcome(HarnessInterventionOutcome.Status.FAILED, tick, session, reason);
  }

  /**
   * Builds a terminal outcome that carries whatever the server independently observed. For a mining
   * intervention the {@link InterventionBlockLedger} is read (without ending it) so the measured
   * removals, requested count and affected chunks survive terminalization — including on timeout
   * and failure paths where the client never sent a completion report. Execution status and
   * observed physical activity are deliberately independent: a failed/timed-out intervention can
   * still report {@code countsAvailable == true} with a non-zero observed count.
   */
  private HarnessInterventionOutcome observedOutcome(
      HarnessInterventionOutcome.Status status,
      long tick,
      HarnessInterventionRegistry.Session session,
      String reason) {
    long started = session != null && session.startedTick >= 0 ? session.startedTick : startTick;
    boolean executed = session != null && session.startedTick >= 0;
    Map<String, Object> verification = baseVerification(session);
    int removed = 0;
    boolean countsAvailable = false;
    List<String> coordinates = List.of();
    if (spec != null && spec.type == HarnessProtocolType.MINING) {
      InterventionBlockLedger.Result ledger = InterventionBlockLedger.snapshot(interventionId);
      if (ledger != null) {
        countsAvailable = true;
        removed = ledger.removed;
        coordinates = new ArrayList<>(ledger.coordinates);
        verification.put("observed", true);
        verification.put("block_id",
            ledger.blockId == null || ledger.blockId.isEmpty() ? blockId() : ledger.blockId);
        verification.put("blocks_removed", removed);
        verification.put("requested_block_count", requestedCount());
        verification.put("verified", requestedCount() > 0 ? removed >= requestedCount() : removed > 0);
        verification.put("resulting_state", "minecraft:air");
        verification.put("target_chunk_x", spec.targetChunk.x);
        verification.put("target_chunk_z", spec.targetChunk.z);
        verification.put("affected_chunks", new ArrayList<>(ledger.affectedChunks));
      } else {
        // No usable count: report it explicitly as unavailable rather than as a measured zero.
        verification.put("observed", false);
        verification.put("counts_available", false);
        verification.put("count_unavailable_reason",
            "no block ledger observation was active for this intervention");
        verification.put("requested_block_count", requestedCount());
      }
    }
    return new HarnessInterventionOutcome(
        status, executed, countsAvailable, removed, 0, 0, started, tick, reason, coordinates,
        interventionId, verification);
  }

  private HarnessInterventionOutcome notExecutedOutcome(
      long tick, HarnessInterventionRegistry.Session session, String reason) {
    return new HarnessInterventionOutcome(
        HarnessInterventionOutcome.Status.NOT_EXECUTED, false, true, 0, 0, 0,
        startTick, tick, reason, List.of(), interventionId, baseVerification(session));
  }

  private HarnessInterventionOutcome cancelledOutcome(long tick) {
    HarnessInterventionRegistry.Session session =
        interventionId == null ? null : HarnessInterventionRegistry.get(interventionId);
    return new HarnessInterventionOutcome(
        HarnessInterventionOutcome.Status.CANCELLED, session != null && session.startedTick >= 0,
        false, 0, 0, 0, startTick, tick, "cancelled", List.of(), interventionId,
        baseVerification(session));
  }

  private Map<String, Object> baseVerification(HarnessInterventionRegistry.Session session) {
    Map<String, Object> verification = new LinkedHashMap<>();
    verification.put("intervention_id", interventionId);
    verification.put("transport_state", session == null ? "UNKNOWN" : session.state.name());
    verification.put("baritone_available", session != null && session.baritoneAvailable);
    return verification;
  }

  private String blockId() {
    Object value = spec == null ? null : spec.parameters.get("block_id");
    return value == null ? "minecraft:stone" : String.valueOf(value);
  }

  private int requestedCount() {
    Object value = spec == null ? null : spec.parameters.get("target_block_count");
    return value instanceof Number number ? number.intValue() : 0;
  }

  /** Production transport backed by a real connected player. */
  private static final class PlayerTransport implements Transport {
    private final ServerPlayerEntity player;

    PlayerTransport(ServerPlayerEntity player) {
      this.player = player;
    }

    @Override
    public UUID targetId() {
      return player.getUuid();
    }

    @Override
    public boolean isConnected() {
      return player.isAlive() && !player.isRemoved();
    }

    @Override
    public void sendStart(
        String experimentId,
        String interventionId,
        HarnessProtocolType type,
        HarnessInterventionSpec spec,
        int centerX,
        int centerZ) {
      Object blockValue = spec.parameters.get("block_id");
      String blockId = blockValue == null ? "minecraft:stone" : String.valueOf(blockValue);
      Object countValue = spec.parameters.get("target_block_count");
      int count = countValue instanceof Number number ? number.intValue() : 0;
      HarnessInterventionRequestPacket.send(
          player, HarnessInterventionAction.START, interventionId, experimentId, type,
          blockId, count, spec.targetChunk.x, spec.targetChunk.z, centerX, centerZ);
    }

    @Override
    public void sendCancel(String experimentId, String interventionId) {
      HarnessInterventionRequestPacket.send(
          player, HarnessInterventionAction.CANCEL, interventionId, experimentId,
          HarnessProtocolType.MINING, "", 0, 0, 0, 0, 0);
    }
  }
}
