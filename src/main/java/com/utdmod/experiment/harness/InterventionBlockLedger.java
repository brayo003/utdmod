package com.utdmod.experiment.harness;

import net.minecraft.block.BlockState;
import net.minecraft.block.entity.BlockEntity;
import net.minecraft.entity.player.PlayerEntity;
import net.minecraft.registry.Registries;
import net.minecraft.server.network.ServerPlayerEntity;
import net.minecraft.util.math.BlockPos;
import net.minecraft.world.World;

import java.util.ArrayList;
import java.util.LinkedHashSet;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.UUID;
import java.util.concurrent.ConcurrentHashMap;

/**
 * Authoritative, server-observed record of block removals during a client-linked intervention.
 *
 * <p>Baritone's requested quantity is a <em>request</em>, not a measurement. This ledger listens to
 * real server-side block-break events ({@code PlayerBlockBreakEvents.AFTER}) for the intervention's
 * owning player and counts only removals whose block type matches the requested id. The resulting
 * count is therefore independent evidence of what actually changed in the world.
 *
 * <p>The ledger is purely observational: it never alters world state, block state or the substrate.
 */
public final class InterventionBlockLedger {

  /** Immutable summary of the removals observed for one intervention. */
  public static final class Result {
    public final boolean observed;
    public final String blockId;
    public final int removed;
    public final List<String> coordinates;
    public final List<String> affectedChunks;

    Result(boolean observed, String blockId, int removed, List<String> coordinates, List<String> affectedChunks) {
      this.observed = observed;
      this.blockId = blockId;
      this.removed = removed;
      this.coordinates = List.copyOf(coordinates);
      this.affectedChunks = List.copyOf(affectedChunks);
    }
  }

  private static final class Active {
    final String blockId;
    int removed;
    final List<String> coordinates = new ArrayList<>();
    final Set<String> affectedChunks = new LinkedHashSet<>();

    Active(String blockId) {
      this.blockId = blockId;
    }
  }

  private static final int MAX_COORDINATES = 512;

  private static final Map<String, Active> BY_ID = new ConcurrentHashMap<>();
  private static final Map<UUID, String> BY_PLAYER = new ConcurrentHashMap<>();

  private InterventionBlockLedger() {}

  /** Starts observing removals of {@code blockId} performed by {@code player}. */
  public static void begin(String interventionId, UUID player, String blockId) {
    if (interventionId == null || player == null) {
      return;
    }
    BY_ID.put(interventionId, new Active(blockId == null ? "" : blockId));
    BY_PLAYER.put(player, interventionId);
  }

  /** Stops observing and returns the observed removals, or {@code null} if never started. */
  public static Result end(String interventionId) {
    if (interventionId == null) {
      return null;
    }
    Active active = BY_ID.remove(interventionId);
    BY_PLAYER.values().removeIf(interventionId::equals);
    if (active == null) {
      return null;
    }
    return new Result(true, active.blockId, active.removed,
        new ArrayList<>(active.coordinates), new ArrayList<>(active.affectedChunks));
  }

  /**
   * Read-only view of the removals observed so far, without ending the observation. Used to
   * preserve the observed evidence when an intervention is terminalized out of band (for example a
   * harness timeout) before {@link #end(String)} releases the reservation.
   *
   * @return the observed removals, or {@code null} if no observation is active for this id.
   */
  public static Result snapshot(String interventionId) {
    if (interventionId == null) {
      return null;
    }
    Active active = BY_ID.get(interventionId);
    if (active == null) {
      return null;
    }
    synchronized (active) {
      return new Result(true, active.blockId, active.removed,
          new ArrayList<>(active.coordinates), new ArrayList<>(active.affectedChunks));
    }
  }

  /**
   * Testable core: records one removal if it matches an active intervention for this player and the
   * requested block id. {@code x}/{@code y}/{@code z} are absolute block coordinates.
   */
  public static void record(UUID player, String blockId, int x, int y, int z) {
    String id = BY_PLAYER.get(player);
    if (id == null) {
      return;
    }
    Active active = BY_ID.get(id);
    if (active == null || !active.blockId.equals(blockId)) {
      return;
    }
    synchronized (active) {
      active.removed++;
      if (active.coordinates.size() < MAX_COORDINATES) {
        active.coordinates.add(x + "," + y + "," + z);
      }
      active.affectedChunks.add((x >> 4) + "," + (z >> 4));
    }
  }

  /**
   * Fabric event handler for {@code PlayerBlockBreakEvents.AFTER}. Read-only with respect to the
   * world: it only inspects the event and updates in-memory counters.
   */
  public static void onBlockBreak(
      World world, PlayerEntity player, BlockPos pos, BlockState state, BlockEntity blockEntity) {
    if (world == null || world.isClient() || !(player instanceof ServerPlayerEntity serverPlayer)) {
      return;
    }
    if (pos == null || state == null) {
      return;
    }
    String blockId = Registries.BLOCK.getId(state.getBlock()).toString();
    record(serverPlayer.getUuid(), blockId, pos.getX(), pos.getY(), pos.getZ());
  }

  public static synchronized void resetForTesting() {
    BY_ID.clear();
    BY_PLAYER.clear();
  }
}
