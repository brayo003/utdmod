package com.utdmod.field;

import com.utdmod.experiment.ActuatorOutcome;
import com.utdmod.experiment.ExperimentLogger;
import com.utdmod.experiment.WorldMutationAudit;
import com.utdmod.interpretation.ChunkInterpretation;
import com.utdmod.interpretation.IntentType;
import com.utdmod.interpretation.InterpretationService;
import com.utdmod.interpretation.SpatialBehaviorHelper;
import com.utdmod.interpretation.SubstrateSemantics;
import net.minecraft.block.Block;
import net.minecraft.block.BlockState;
import net.minecraft.block.Blocks;
import net.minecraft.server.world.ServerWorld;
import net.minecraft.util.math.BlockPos;
import net.minecraft.util.math.ChunkPos;

import java.util.HashMap;
import java.util.Map;

/**
 * Expresses settlement and expansion intents as subtle world structure — not debug markers.
 * Campfires, hay, cobble foundations emerge where sustained substrate memory and depth indicate habitation.
 */
public final class SettlementStructureActuator implements FieldActuator {

  /**
   * Tri-state result from each placement sub-operation, mirroring the pattern in
   * {@link ResourceRegenerationActuator.RegenResult}.
   *
   * <ul>
   *   <li>{@code CHANGED}   — a block was found and placed; world state changed.</li>
   *   <li>{@code NO_CHANGE} — a valid placement surface and eligible block type were found,
   *       but {@code setBlockState} produced no net change.</li>
   *   <li>{@code NO_TARGET} — no surface could be found, or the surface block type is not
   *       eligible for this operation (e.g. not grass/dirt for a settlement marker).</li>
   * </ul>
   */
  enum PlacementResult {
    CHANGED,
    NO_CHANGE,
    NO_TARGET
  }

  // D1 fix: Per-chunk frontier marker cooldown to prevent vertical stacking and horizontal scatter
  // Keyed by dimension registry key + ChunkPos to separate dimensions. The cooldown is scoped
  // to the chunk and dimension, so different chunks and different dimensions can place markers independently.
  private static final Map<String, Long> frontierCooldowns = new HashMap<>();
  private static final long FRONTIER_COOLDOWN_TICKS = 6000L; // 5 minutes
  private static final long CLEANUP_THRESHOLD_TICKS = 12000L; // Cleanup entries older than 10 minutes

  /**
   * Generate a dimension-aware cooldown key.
   *
   * @param dimensionKey The dimension registry key (e.g., "minecraft:overworld")
   * @param chunkPos The chunk position
   * @return A composite key string
   */
  private static String cooldownKey(String dimensionKey, ChunkPos chunkPos) {
    return dimensionKey + ":" + chunkPos.x + "," + chunkPos.z;
  }

  /**
   * Check if a frontier marker can be placed in the given chunk based on cooldown.
   * This prevents repeated torch placement in the same chunk, eliminating vertical stacking
   * and limiting horizontal scatter.
   *
   * @param dimensionKey The dimension registry key
   * @param chunkPos The chunk position to check
   * @param currentTick The current world time
   * @return true if placement is allowed (cooldown expired or no prior placement), false otherwise
   */
  static boolean canPlaceFrontierMarker(String dimensionKey, ChunkPos chunkPos, long currentTick) {
    String key = cooldownKey(dimensionKey, chunkPos);
    Long lastPlacement = frontierCooldowns.get(key);
    if (lastPlacement == null) {
      return true; // Never placed before
    }
    return currentTick - lastPlacement >= FRONTIER_COOLDOWN_TICKS;
  }

  /**
   * Record that a frontier marker was placed in the given chunk at the given tick.
   * This updates the cooldown for future placement checks.
   *
   * @param dimensionKey The dimension registry key
   * @param chunkPos The chunk position where placement occurred
   * @param currentTick The current world time
   */
  static void recordFrontierPlacement(String dimensionKey, ChunkPos chunkPos, long currentTick) {
    String key = cooldownKey(dimensionKey, chunkPos);
    frontierCooldowns.put(key, currentTick);
  }

  /**
   * Clean up expired cooldown entries to prevent unbounded map growth.
   * Removes entries where the recorded tick is older than CLEANUP_THRESHOLD_TICKS
   * relative to the current tick, but only for entries belonging to the specified dimension.
   *
   * @param dimensionKey The dimension registry key (e.g., "minecraft:overworld")
   * @param currentTick The current world time
   * @return The number of entries removed
   */
  static int cleanupExpiredCooldowns(String dimensionKey, long currentTick) {
    String prefix = dimensionKey + ":";
    int removed = 0;
    var iterator = frontierCooldowns.entrySet().iterator();
    while (iterator.hasNext()) {
      var entry = iterator.next();
      if (entry.getKey().startsWith(prefix) && currentTick - entry.getValue() > CLEANUP_THRESHOLD_TICKS) {
        iterator.remove();
        removed++;
      }
    }
    return removed;
  }

  @Override
  public com.utdmod.experiment.ActuatorOutcome actuate(ServerWorld world, ChunkInterpretation interpretation) {
    if (world == null || interpretation == null || interpretation.semantics == null) {
      return com.utdmod.experiment.ActuatorOutcome.THRESHOLD_NOT_MET;
    }
    if (!SpatialBehaviorHelper.isChunkLoaded(world, interpretation.chunkPos)) {
      return com.utdmod.experiment.ActuatorOutcome.THRESHOLD_NOT_MET;
    }

    // Periodic cleanup: every 6000 ticks (same as cooldown duration), clean expired entries
    String dimensionKey = world.getRegistryKey().toString();
    long currentTick = world.getTime();
    if (currentTick % FRONTIER_COOLDOWN_TICKS == 0) {
      cleanupExpiredCooldowns(dimensionKey, currentTick);
    }

    SubstrateSemantics semantics = interpretation.semantics;
    IntentType intent = interpretation.primaryIntent != null ? interpretation.primaryIntent.type : null;
    ChunkPos chunkPos = interpretation.chunkPos;

    PlacementResult settlementResult = null;
    PlacementResult frontierResult   = null;
    PlacementResult collapseResult   = null;

    if (intent == IntentType.CREATE_SETTLEMENT || semantics.settlementTendency > 0.58) {
      settlementResult = placeSettlementMarker(world, chunkPos, semantics, interpretation.substrate);
    }
    if (intent == IntentType.EXPAND_TERRITORY || semantics.expansionTendency > 0.55) {
      frontierResult = placeFrontierMarker(world, chunkPos, semantics);
    }
    if (intent == IntentType.COLLAPSE || semantics.collapseTendency > 0.72) {
      collapseResult = markAbandonment(world, chunkPos);
    }

    return aggregateOutcome(settlementResult, frontierResult, collapseResult);
  }

  /**
   * Pure aggregation of up to three placement sub-results into the final {@link ActuatorOutcome}.
   *
   * <p>A {@code null} argument means the corresponding branch did not fire (threshold not met).
   * A non-null argument means the branch fired and the placement returned that result.
   *
   * <p>Precedence:
   * <ol>
   *   <li>Any {@code CHANGED} → {@code SUCCESS}.</li>
   *   <li>Any {@code NO_CHANGE} (but no {@code CHANGED}) → {@code NO_CHANGE}.</li>
   *   <li>At least one non-null argument but all {@code NO_TARGET} → {@code NO_TARGET}.</li>
   *   <li>All arguments null → {@code THRESHOLD_NOT_MET}.</li>
   * </ol>
   */
  static com.utdmod.experiment.ActuatorOutcome aggregateOutcome(
      PlacementResult r1, PlacementResult r2, PlacementResult r3) {
    boolean acted       = r1 == PlacementResult.CHANGED   || r2 == PlacementResult.CHANGED   || r3 == PlacementResult.CHANGED;
    boolean targetFound = r1 == PlacementResult.NO_CHANGE || r2 == PlacementResult.NO_CHANGE || r3 == PlacementResult.NO_CHANGE;
    boolean anyBranch   = r1 != null || r2 != null || r3 != null;
    if (acted)       return com.utdmod.experiment.ActuatorOutcome.SUCCESS;
    if (targetFound) return com.utdmod.experiment.ActuatorOutcome.NO_CHANGE;
    if (anyBranch)   return com.utdmod.experiment.ActuatorOutcome.NO_TARGET;
    return com.utdmod.experiment.ActuatorOutcome.THRESHOLD_NOT_MET;
  }

  private PlacementResult placeSettlementMarker(ServerWorld world, ChunkPos chunkPos,
                                                SubstrateSemantics semantics,
                                                com.utdmod.tension.SubstrateState substrate) {
    int x = chunkPos.getStartX() + 6 + (int) (semantics.localDensity * 4);
    int z = chunkPos.getStartZ() + 6 + (int) (semantics.prosperityPotential * 4);
    BlockPos surface = findSurface(world, x, z);
    if (surface == null) {
      return PlacementResult.NO_TARGET;
    }
    Block below = world.getBlockState(surface.down()).getBlock();
    if (below == Blocks.GRASS_BLOCK || below == Blocks.DIRT) {
      if (semantics.prosperityPotential > 0.6) {
        BlockState oldState = world.getBlockState(surface);
        world.setBlockState(surface, Blocks.HAY_BLOCK.getDefaultState());
        BlockState newState = world.getBlockState(surface);
        WorldMutationAudit.mutation(world, "settlement", getClass().getName(),
            "SettlementStructureActuator.placeHabitationMarker", surface, "SETTLEMENT_MARKER", oldState, newState);
        boolean changed = !newState.equals(oldState);
        if (changed) {
          ExperimentLogger.logActuatorDecision(world.getTime(), world, chunkPos, getId(),
              substrate, "SETTLEMENT_MARKER", "settlement tendency + density",
              "place habitation marker", Blocks.HAY_BLOCK.getTranslationKey(), surface, 0L,
              ActuatorOutcome.SUCCESS);
        }
        return changed ? PlacementResult.CHANGED : PlacementResult.NO_CHANGE;
      } else {
        BlockState oldState = world.getBlockState(surface);
        world.setBlockState(surface, Blocks.CAMPFIRE.getDefaultState());
        BlockState newState = world.getBlockState(surface);
        WorldMutationAudit.mutation(world, "settlement", getClass().getName(),
            "SettlementStructureActuator.placeHabitationMarker", surface, "SETTLEMENT_MARKER", oldState, newState);
        boolean changed = !newState.equals(oldState);
        if (changed) {
          ExperimentLogger.logActuatorDecision(world.getTime(), world, chunkPos, getId(),
              substrate, "SETTLEMENT_MARKER", "settlement tendency + density",
              "place habitation marker", Blocks.CAMPFIRE.getTranslationKey(), surface, 0L,
              ActuatorOutcome.SUCCESS);
        }
        return changed ? PlacementResult.CHANGED : PlacementResult.NO_CHANGE;
      }
    }
    // Surface exists but the block beneath is not eligible (not grass/dirt).
    return PlacementResult.NO_TARGET;
  }

  private PlacementResult placeFrontierMarker(ServerWorld world, ChunkPos chunkPos,
                                              SubstrateSemantics semantics) {
    // D1 fix: Check cooldown before attempting placement (dimension-aware)
    String dimensionKey = world.getRegistryKey().toString();
    long currentTick = world.getTime();
    if (!canPlaceFrontierMarker(dimensionKey, chunkPos, currentTick)) {
      return PlacementResult.NO_CHANGE;
    }

    var dir = SpatialBehaviorHelper.resolveCorridorDirection(world,
        InterpretationService.get(world, chunkPos));
    int biasX = dir != null ? dir.stepX() * 6 : (int) Math.round(semantics.transportBiasX * 6);
    int biasZ = dir != null ? dir.stepZ() * 6 : (int) Math.round(semantics.transportBiasZ * 6);
    int x = chunkPos.getStartX() + 8 + biasX;
    int z = chunkPos.getStartZ() + 8 + biasZ;
    BlockPos surface = findSurface(world, x, z);
    if (surface == null) {
      return PlacementResult.NO_TARGET;
    }
    if (world.getBlockState(surface).isAir()) {
      BlockState oldState = world.getBlockState(surface);
      world.setBlockState(surface, Blocks.TORCH.getDefaultState());
      BlockState newState = world.getBlockState(surface);
      WorldMutationAudit.mutation(world, "settlement", getClass().getName(),
          "SettlementStructureActuator.placeFrontierMarker", surface, "FRONTIER_MARKER", oldState, newState);
      boolean changed = !newState.equals(oldState);
      if (changed) {
        recordFrontierPlacement(dimensionKey, chunkPos, currentTick);
      }
      return changed ? PlacementResult.CHANGED : PlacementResult.NO_CHANGE;
    }
    // Surface position is occupied — not an eligible target for a torch.
    return PlacementResult.NO_TARGET;
  }

  private PlacementResult markAbandonment(ServerWorld world, ChunkPos chunkPos) {
    int x = chunkPos.getStartX() + 7;
    int z = chunkPos.getStartZ() + 7;
    BlockPos surface = findSurface(world, x, z);
    if (surface == null) {
      return PlacementResult.NO_TARGET;
    }
    BlockState current = world.getBlockState(surface);
    if (current.getBlock() == Blocks.CAMPFIRE
        || current.getBlock() == Blocks.HAY_BLOCK) {
      world.setBlockState(surface, Blocks.DEAD_BUSH.getDefaultState());
      BlockState newState = world.getBlockState(surface);
      WorldMutationAudit.mutation(world, "settlement", getClass().getName(),
          "SettlementStructureActuator.markAbandonment", surface, "DEAD_BUSH_PLACEMENT", current, newState);
      return !newState.equals(current) ? PlacementResult.CHANGED : PlacementResult.NO_CHANGE;
    }
    // Surface exists but the block is not a campfire or hay — not eligible for abandonment.
    return PlacementResult.NO_TARGET;
  }

  private BlockPos findSurface(ServerWorld world, int x, int z) {
    return SpatialBehaviorHelper.findSurface(world, x, z);
  }

  @Override
  public String getId() {
    return "settlement_structure";
  }
}
