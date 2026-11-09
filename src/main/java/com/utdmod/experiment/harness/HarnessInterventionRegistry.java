package com.utdmod.experiment.harness;

import net.minecraft.server.network.ServerPlayerEntity;
import net.minecraft.util.math.BlockPos;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;

import java.util.ArrayList;
import java.util.List;
import java.util.Map;
import java.util.UUID;
import java.util.concurrent.ConcurrentHashMap;

/**
 * Server-side correlation registry for client-linked harness interventions.
 *
 * <p>Every client → server report is matched against the reservation created when the request was
 * dispatched. Reports from unknown ids, from the wrong player, or arriving after a terminal state
 * are ignored — a stale or duplicate report can never resurrect or overwrite a finished
 * intervention, and no report at all never becomes a success.
 */
public final class HarnessInterventionRegistry {

  /** One reservation plus the latest state reported for it. */
  public static final class Session {
    public final String interventionId;
    public final String experimentId;
    public final UUID target;
    public final long requestTick;

    public volatile HarnessInterventionState state = HarnessInterventionState.PENDING;
    public volatile boolean baritoneAvailable;
    public volatile String detail = "";
    public volatile long lastReportTick = -1L;
    public volatile long startedTick = -1L;

    Session(String interventionId, String experimentId, UUID target, long requestTick) {
      this.interventionId = interventionId;
      this.experimentId = experimentId;
      this.target = target;
      this.requestTick = requestTick;
    }
  }

  private static final Logger LOGGER = LoggerFactory.getLogger("UTDMod-harness");

  private static final Map<String, Session> SESSIONS = new ConcurrentHashMap<>();

  private HarnessInterventionRegistry() {}

  public static Session reserve(
      String interventionId, String experimentId, UUID target, long requestTick) {
    Session session = new Session(interventionId, experimentId, target, requestTick);
    SESSIONS.put(interventionId, session);
    return session;
  }

  public static Session get(String interventionId) {
    return interventionId == null ? null : SESSIONS.get(interventionId);
  }

  public static void remove(String interventionId) {
    if (interventionId != null) {
      SESSIONS.remove(interventionId);
    }
  }

  /** Packet-entry overload: extracts the owning player + server tick, then delegates to the core. */
  public static void onReport(
      ServerPlayerEntity player,
      String interventionId,
      String experimentId,
      HarnessInterventionState state,
      boolean baritoneAvailable,
      String detail,
      BlockPos pos) {
    if (player == null) {
      return;
    }
    long tick = player.getServer() == null ? -1L : player.getServer().getTicks();
    onReport(player.getUuid(), tick, interventionId, experimentId, state, baritoneAvailable, detail);
  }

  /**
   * Applies a report to the matching reservation.
   *
   * @return whether the report was accepted (known id, correct owner, forward or idempotent
   *     transition). {@code false} means stale/duplicate/unauthorised and nothing changed.
   */
  public static synchronized boolean onReport(
      UUID reporter,
      long serverTick,
      String interventionId,
      String experimentId,
      HarnessInterventionState state,
      boolean baritoneAvailable,
      String detail) {
    Session session = get(interventionId);
    if (session == null || state == null) {
      return false;
    }
    if (reporter == null || !session.target.equals(reporter)) {
      return false;
    }
    if (!advance(session, state)) {
      return false;
    }
    session.baritoneAvailable = baritoneAvailable;
    session.detail = detail == null ? "" : detail;
    session.lastReportTick = serverTick;
    if (state == HarnessInterventionState.RUNNING && session.startedTick < 0) {
      session.startedTick = serverTick;
    }
    if (state.isTerminal()) {
      LOGGER.info(
          "harness terminal report received intervention={} exp={} state={} tick={} detail={}",
          interventionId, session.experimentId, state, serverTick, session.detail);
    } else if (LOGGER.isDebugEnabled()) {
      LOGGER.debug("harness report received intervention={} exp={} state={} tick={}",
          interventionId, session.experimentId, state, serverTick);
    }
    return true;
  }

  /** Marks every non-terminal intervention owned by {@code player} as disconnected. */
  public static synchronized void onPlayerDisconnect(UUID player) {
    if (player == null) {
      return;
    }
    for (Session session : SESSIONS.values()) {
      if (session.target.equals(player) && !session.state.isTerminal()) {
        session.state = HarnessInterventionState.DISCONNECTED;
        session.detail = "client disconnected during intervention";
      }
    }
  }

  /** All sessions targeting a player (diagnostics/tests). */
  public static synchronized List<Session> sessionsFor(UUID player) {
    List<Session> out = new ArrayList<>();
    for (Session s : SESSIONS.values()) {
      if (s.target.equals(player)) {
        out.add(s);
      }
    }
    return out;
  }

  public static synchronized void resetForTesting() {
    SESSIONS.clear();
  }

  /**
   * Forward-only transition. Terminal states are absorbing and lower-ranked states cannot overwrite
   * higher-ranked ones, so out-of-order reports degrade to no-ops instead of corrupting the record.
   */
  private static boolean advance(Session session, HarnessInterventionState next) {
    HarnessInterventionState current = session.state;
    if (current.isTerminal()) {
      return false;
    }
    if (next.isTerminal() || rank(next) >= rank(current)) {
      session.state = next;
      return true;
    }
    return false;
  }

  private static int rank(HarnessInterventionState s) {
    return switch (s) {
      case PENDING -> 0;
      case ACKNOWLEDGED, UNAVAILABLE, REJECTED -> 1;
      case RUNNING -> 2;
      default -> 3;
    };
  }
}
