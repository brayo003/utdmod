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
    /** Valid removals inside the target chunk (or all removals when no chunk boundary is set). */
    public final int removed;
    /** Removals of the right block type that fell outside the target chunk. */
    public final int outOfChunkRemovals;
    public final List<String> coordinates;
    public final List<String> affectedChunks;

    Result(boolean observed, String blockId, int removed, int outOfChunkRemovals,
           List<String> coordinates, List<String> affectedChunks) {
      this.observed = observed;
      this.blockId = blockId;
      this.removed = removed;
      this.outOfChunkRemovals = outOfChunkRemovals;
      this.coordinates = List.copyOf(coordinates);
      this.affectedChunks = List.copyOf(affectedChunks);
    }
  }

  private static final class Active {
    final String blockId;
    /** Target chunk coordinates; -1 when no chunk boundary is enforced. */
    final int targetChunkX;
    final int targetChunkZ;
    int removed;
    int outOfChunkRemovals;
    final List<String> coordinates = new ArrayList<>();
    final Set<String> affectedChunks = new LinkedHashSet<>();

    Active(String blockId, int targetChunkX, int targetChunkZ) {
      this.blockId = blockId;
      this.targetChunkX = targetChunkX;
      this.targetChunkZ = targetChunkZ;
    }
  }

  private static final int MAX_COORDINATES = 512;

  private static final Map<String, Active> BY_ID = new ConcurrentHashMap<>();
  private static final Map<UUID, String> BY_PLAYER = new ConcurrentHashMap<>();

  private InterventionBlockLedger() {}

  /** Starts observing removals of {@code blockId} performed by {@code player}.
   *
   * <p>A3-remediation: if the player already has an active intervention, the new call is rejected
   * and returns {@code false}.  The caller must end the existing intervention before starting a new
   * one.  This prevents a second {@code begin()} from silently overwriting the first entry in
   * {@code BY_PLAYER}, which would orphan the original intervention's ledger.
   *
   * @param targetChunkX chunk X of the target chunk; pass {@code Integer.MIN_VALUE} to disable
   *                     boundary enforcement (all matching removals counted regardless of chunk).
   * @param targetChunkZ chunk Z of the target chunk.
   * @return {@code true} if observation was started; {@code false} if rejected (player already has
   *         an active intervention).
   */
  public static boolean begin(String interventionId, UUID player, String blockId,
                               int targetChunkX, int targetChunkZ) {
    if (interventionId == null || player == null) {
      return false;
    }
    // A3: reject duplicate registrations for the same player
    if (BY_PLAYER.containsKey(player)) {
      return false;
    }
    BY_ID.put(interventionId, new Active(blockId == null ? "" : blockId, targetChunkX, targetChunkZ));
    BY_PLAYER.put(player, interventionId);
    return true;
  }

  /**
   * Backward-compatible overload that disables target-chunk boundary enforcement.
   * Existing callers that have not yet been updated to supply a target chunk use this path.
   */
  public static boolean begin(String interventionId, UUID player, String blockId) {
    return begin(interventionId, player, blockId, Integer.MIN_VALUE, Integer.MIN_VALUE);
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
    return new Result(true, active.blockId, active.removed, active.outOfChunkRemovals,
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
      return new Result(true, active.blockId, active.removed, active.outOfChunkRemovals,
          new ArrayList<>(active.coordinates), new ArrayList<>(active.affectedChunks));
    }
  }

  /**
   * Testable core: records one removal if it matches an active intervention for this player and the
   * requested block id.
   *
   * <p>A1-remediation: if the intervention specifies a target chunk, only removals whose block
   * position falls inside that chunk are counted toward {@code removed}.  Out-of-chunk removals of
   * the correct block type are separately tallied as {@code outOfChunkRemovals} so they are
   * preserved for attribution analysis but cannot satisfy the requested count.
   *
   * @param x absolute block X coordinate
   * @param y absolute block Y coordinate
   * @param z absolute block Z coordinate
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
    // Determine whether this removal is inside the target chunk.
    int blockChunkX = x >> 4;
    int blockChunkZ = z >> 4;
    boolean boundaryEnforced = active.targetChunkX != Integer.MIN_VALUE;
    boolean inTargetChunk = !boundaryEnforced
        || (blockChunkX == active.targetChunkX && blockChunkZ == active.targetChunkZ);

    synchronized (active) {
      if (inTargetChunk) {
        active.removed++;
        if (active.coordinates.size() < MAX_COORDINATES) {
          active.coordinates.add(x + "," + y + "," + z);
        }
        active.affectedChunks.add(blockChunkX + "," + blockChunkZ);
      } else {
        // Count but do not credit: preserves evidence without polluting the valid count.
        active.outOfChunkRemovals++;
      }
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
