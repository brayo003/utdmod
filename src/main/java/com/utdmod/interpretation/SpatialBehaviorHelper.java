package com.utdmod.interpretation;

import com.utdmod.core.TerrainMutationSafety;
import com.utdmod.experiment.WorldMutationAudit;
import com.utdmod.field.RoadWearModel;
import net.minecraft.block.Block;
import net.minecraft.block.BlockState;
import net.minecraft.block.Blocks;
import net.minecraft.server.world.ServerWorld;
import net.minecraft.util.math.BlockPos;
import net.minecraft.util.math.ChunkPos;
import net.minecraft.util.math.Vec3d;

/**
 * Shared spatial interpretation utilities for actuators.
 * Reads neighbor {@link ChunkInterpretation} snapshots — never substrate mathematics.
 */
public final class SpatialBehaviorHelper {
  private static final int[][] CARDINAL = {{1, 0}, {-1, 0}, {0, 1}, {0, -1}};

  private SpatialBehaviorHelper() {}

  /** Resolved horizontal corridor step from local + neighbor semantics. */
  public record CorridorDirection(int stepX, int stepZ, double strength) {}

  public static boolean isChunkLoaded(ServerWorld world, int blockX, int blockZ) {
    return world != null && world.isChunkLoaded(blockX >> 4, blockZ >> 4);
  }

  public static boolean isChunkLoaded(ServerWorld world, ChunkPos pos) {
    return world != null && pos != null && world.isChunkLoaded(pos.x, pos.z);
  }

  /**
   * Combines local transport bias with the strongest loaded neighbor corridor,
   * producing a direction that can span multiple chunks when trade/road intents align.
   */
  public static CorridorDirection resolveCorridorDirection(ServerWorld world, ChunkInterpretation self) {
    if (self == null || self.semantics == null) {
      return new CorridorDirection(1, 0, 0.0);
    }
    SubstrateSemantics semantics = self.semantics;
    double biasX = semantics.transportBiasX;
    double biasZ = semantics.transportBiasZ;
    double strength = semantics.corridorStrength;

    ChunkPos origin = self.chunkPos;
    for (int[] dir : CARDINAL) {
      ChunkPos neighborPos = new ChunkPos(origin.x + dir[0], origin.z + dir[1]);
      if (!isChunkLoaded(world, neighborPos)) {
        continue;
      }
      ChunkInterpretation neighbor = InterpretationService.get(world, neighborPos);
      if (neighbor == null || neighbor.semantics == null) {
        continue;
      }
      double neighborStrength = neighbor.semantics.corridorStrength;
      boolean tradeLink = semantics.tradeTendency > 0.35 && neighbor.semantics.tradeTendency > 0.35;
      boolean roadLink = neighborStrength > InterpretationThresholds.TRANSPORT_CORRIDOR
          || neighbor.primaryIntent != null && (
          neighbor.primaryIntent.type == IntentType.CREATE_ROAD
              || neighbor.primaryIntent.type == IntentType.INITIATE_TRADE);
      if (neighborStrength > strength * 0.75 || tradeLink || roadLink) {
        biasX += dir[0] * neighborStrength;
        biasZ += dir[1] * neighborStrength;
        strength = Math.max(strength, neighborStrength);
      }
    }

    int stepX = (int) Math.signum(biasX);
    int stepZ = (int) Math.signum(biasZ);
    if (stepX == 0 && stepZ == 0) {
      stepX = self.stencil.activationLaplacian >= 0 ? 1 : -1;
    }
    return new CorridorDirection(stepX, stepZ, strength);
  }

  /**
   * Path-wear direction. For a chunk with recorded foot traffic, the dominant movement
   * axis is authoritative; otherwise the substrate transport direction is used.
   * The returned step is cardinal so a worn segment stays inside the chunk.
   */
  public static CorridorDirection resolvePathDirection(ServerWorld world, ChunkInterpretation self) {
    CorridorDirection base = resolveCorridorDirection(world, self);
    if (self == null || self.traversalExposure <= 0.0) {
      return base;
    }
    if (self.traversalAxisX <= 0.0 && self.traversalAxisZ <= 0.0) {
      return base;
    }
    int stepX = 0;
    int stepZ = 0;
    if (self.traversalAxisX >= self.traversalAxisZ) {
      stepX = base.stepX() != 0 ? base.stepX() : 1;
    } else {
      stepZ = base.stepZ() != 0 ? base.stepZ() : 1;
    }
    return new CorridorDirection(stepX, stepZ, Math.max(base.strength(), self.traversalExposure));
  }

  public static Vec3d corridorTarget(ServerWorld world, Vec3d from, ChunkInterpretation self, double distance) {
    if (from == null || self == null) {
      return Vec3d.ZERO;
    }
    CorridorDirection dir = resolveCorridorDirection(world, self);
    double mag = Math.hypot(dir.stepX, dir.stepZ);
    if (mag < 1e-6) {
      return from;
    }
    return new Vec3d(
        from.x + (dir.stepX / mag) * distance,
        from.y,
        from.z + (dir.stepZ / mag) * distance);
  }

  public static Vec3d fleeFromCorridor(Vec3d from, ChunkInterpretation self, double distance) {
    if (from == null || self == null || self.semantics == null) {
      return from != null ? from : Vec3d.ZERO;
    }
    return new Vec3d(
        from.x - self.semantics.transportBiasX * distance,
        from.y,
        from.z - self.semantics.transportBiasZ * distance);
  }

  /**
   * Wears grass into paths along a corridor, continuing into loaded neighbor chunks.
   */
  public static int wearCorridorSegment(ServerWorld world, ChunkPos chunkPos, ChunkInterpretation interpretation,
                                        int maxSteps) {
    return wearCorridorSegment(world, chunkPos, interpretation, maxSteps, null);
  }

  /**
   * Corridor wear with optional telemetry trace. When {@code trace} is non-null, every successfully
   * worn block coordinate is appended to {@code trace.wornCoordinates} in the exact order it was
   * modified. The trace is never read by the decision path — it is a write-only observational
   * carrier, allocated only when telemetry is enabled by the caller.
   */
  public static int wearCorridorSegment(ServerWorld world, ChunkPos chunkPos, ChunkInterpretation interpretation,
                                        int maxSteps, PathWearTrace trace) {
    if (!isChunkLoaded(world, chunkPos) || interpretation == null) {
      return 0;
    }
    CorridorDirection dir = resolvePathDirection(world, interpretation);
    // Keep the worn segment cardinal and inside the chunk. A diagonal step would leave
    // the chunk partway through the span and produce a dashed segment.
    int stepX = dir.stepX;
    int stepZ = dir.stepZ;
    if (Math.abs(stepX) >= Math.abs(stepZ)) {
      stepX = stepX != 0 ? stepX : 1;
      stepZ = 0;
    } else {
      stepZ = stepZ != 0 ? stepZ : 1;
      stepX = 0;
    }
    if (trace != null) {
      trace.directionStepX = stepX;
      trace.directionStepZ = stepZ;
      trace.corridorStrength = dir.strength;
    }
    int startX = chunkPos.getStartX() + 8;
    int startZ = chunkPos.getStartZ() + 8;
    int half = Math.max(1, maxSteps / 2);
    int placed = 0;
    for (int step = -half; step <= half; step++) {
      int x = startX + stepX * step * 2;
      int z = startZ + stepZ * step * 2;
      // Stay strictly inside this chunk so a segment never spills into a neighbour
      // without that neighbour's own eligibility decision.
      if ((x >> 4) != chunkPos.x || (z >> 4) != chunkPos.z) {
        continue;
      }
      if (!isChunkLoaded(world, x, z)) {
        continue;
      }
      int wornY = wearPathAtY(world, x, z);
      if (wornY >= 0) {
        placed++;
        if (trace != null) {
          trace.wornCoordinates.add(x + "," + wornY + "," + z);
        }
      }
    }
    return placed;
  }

  /**
   * Telemetry-only write carrier for path-wear operations. Never read by actuator decision logic.
   */
  public static final class PathWearTrace {
    public int directionStepX;
    public int directionStepZ;
    public double corridorStrength;
    public final java.util.List<String> wornCoordinates = new java.util.ArrayList<>();
  }

  public static boolean wearPathAt(ServerWorld world, int x, int z) {
    return wearPathAtY(world, x, z) >= 0;
  }

  /**
   * Terrain-aware single-column wear to an explicit target block.
   *
   * <p>Unlike {@link #wearPathAtY}, which hard-codes the grass→path / dirt→coarse transitions,
   * this variant lets a progressive wear model choose the material per column while keeping the
   * same safety contract: the surface block is re-read immediately before mutation, only natural
   * eligible blocks are transformed, and already-worn or ineligible blocks are left untouched.
   *
   * @return the modified y level, or {@code -1} when no safe mutation occurred
   */
  public static int wearColumnTo(ServerWorld world, int x, int z, Block target) {
    if (target == null || !isChunkLoaded(world, x, z)) {
      return -1;
    }
    BlockPos surfacePos = findSurfaceBlock(world, x, z);
    if (surfacePos == null) {
      return -1;
    }
    Block existing = world.getBlockState(surfacePos).getBlock();
    if (existing == target) {
      return -1; // idempotent: nothing to do
    }
    // Monotone composition progression: natural grass/dirt may be converted, and a column already
    // on the wear ladder may advance to an equal/later material (e.g. DIRT_PATH -> COARSE_DIRT).
    // It may never be downgraded and non-soil blocks are never convertible.
    RoadWearModel.Composition existingComposition = RoadWearModel.compositionOf(existing);
    RoadWearModel.Composition targetComposition = RoadWearModel.compositionOf(target);
    if (!RoadWearModel.canProgress(existingComposition, targetComposition)) {
      return -1; // already-worn at a later stage, or an ineligible/protected surface
    }
    // Re-read immediately before mutation so a block placed between the eligibility check and
    // the write is never overwritten (mutation ownership / TOCTOU safety).
    if (world.getBlockState(surfacePos).getBlock() != existing) {
      return -1;
    }
    BlockState prevWear = world.getBlockState(surfacePos);
    world.setBlockState(surfacePos, target.getDefaultState());
    WorldMutationAudit.mutation(world, "road", SpatialBehaviorHelper.class.getName(),
        "SpatialBehaviorHelper.wearColumnTo", surfacePos, "ROAD_WEAR", prevWear, target.getDefaultState());
    return surfacePos.getY();
  }

  /**
   * Wears a single column and returns the y level modified, or -1 if no eligible block was found.
   * Uses a heightmap-based surface scan: starts from the top of the world and scans downward
   * to find the first non-air block (the actual surface), then checks block eligibility.
   *
   * Only mutates natural GRASS_BLOCK (→DIRT_PATH) and DIRT (→COARSE_DIRT); never player-placed,
   * container, functional, or valuable blocks. Already-worn blocks (DIRT_PATH, COARSE_DIRT)
   * are idempotent — they are not re-mutated.
   */
  public static int wearPathAtY(ServerWorld world, int x, int z) {
    if (!isChunkLoaded(world, x, z)) {
      return -1;
    }
    // Heightmap-based surface scan: find the first non-air block from top down.
    // This is far more defensible than a fixed y=62-120 range because it adapts to
    // the actual terrain height at this column, whether in mountains, plains, or caves.
    BlockPos surfacePos = findSurfaceBlock(world, x, z);
    if (surfacePos == null) {
      return -1;
    }
    BlockState surfaceState = world.getBlockState(surfacePos);
    Block block = surfaceState.getBlock();
    // Idempotent: already-worn blocks are not re-mutated.
    if (block == Blocks.DIRT_PATH || block == Blocks.COARSE_DIRT) {
      return -1;
    }
    // Eligibility check: only mutate natural surface blocks that are safe to wear.
    if (!isPathEligibleBlock(block)) {
      return -1;
    }
    if (block == Blocks.GRASS_BLOCK) {
      world.setBlockState(surfacePos, Blocks.DIRT_PATH.getDefaultState());
      WorldMutationAudit.mutation(world, "road", SpatialBehaviorHelper.class.getName(),
          "SpatialBehaviorHelper.wearPathAtY", surfacePos, "ROAD_WEAR", surfaceState, Blocks.DIRT_PATH.getDefaultState());
      return surfacePos.getY();
    }
    if (block == Blocks.DIRT) {
      world.setBlockState(surfacePos, Blocks.COARSE_DIRT.getDefaultState());
      WorldMutationAudit.mutation(world, "road", SpatialBehaviorHelper.class.getName(),
          "SpatialBehaviorHelper.wearPathAtY", surfacePos, "ROAD_WEAR", surfaceState, Blocks.COARSE_DIRT.getDefaultState());
      return surfacePos.getY();
    }
    return -1;
  }

  /**
   * Block-level decorative cover that must never be treated as the ground surface and must never
   * be mutated by road wear: ground vegetation, flowers, dead bush, snow layers, vines and tree
   * canopy/leaves. Ground beneath cover is still eligible; the cover itself is left untouched.
   */
  public static boolean isDecorativeCover(BlockState state) {
    if (state == null || state.isAir()) {
      return false;
    }
    Block block = state.getBlock();
    if (block == Blocks.SHORT_GRASS || block == Blocks.TALL_GRASS
        || block == Blocks.FERN || block == Blocks.LARGE_FERN
        || block == Blocks.DEAD_BUSH || block == Blocks.SNOW
        || block == Blocks.VINE) {
      return true;
    }
    return state.isIn(net.minecraft.registry.tag.BlockTags.SMALL_FLOWERS)
        || state.isIn(net.minecraft.registry.tag.BlockTags.TALL_FLOWERS)
        || state.isIn(net.minecraft.registry.tag.BlockTags.LEAVES);
  }

  /** Returned by {@link #resolveGroundY} when a column contains no ground/obstruction. */
  public static final int NO_GROUND = Integer.MIN_VALUE;

  /**
   * Pure column-resolution rule: starting at {@code topY} and moving down to (but excluding)
   * {@code bottomY}, skip air and decorative cover and return the first remaining block, or
   * {@link #NO_GROUND} when the column is only air/cover.
   *
   * <p>Extracted from {@link #findSurfaceBlock(ServerWorld, int, int)} so the "cover is not
   * ground" rule can be regression-tested without a live world or the Minecraft block registry.
   */
  public static int resolveGroundY(int topY, int bottomY,
                                   java.util.function.IntPredicate isAir,
                                   java.util.function.IntPredicate isCover) {
    for (int y = topY; y > bottomY; y--) {
      if (isAir.test(y) || isCover.test(y)) {
        continue;
      }
      return y;
    }
    return NO_GROUND;
  }

  /**
   * Finds the intended ground surface for a column: the first non-air block that is not
   * decorative cover.
   *
   * <p>A plain "topmost non-air" scan conflates cover with ground. A grass block under short
   * grass, a flower or a leaf canopy was therefore reported as ineligible and never worn, even
   * though the soil beneath it is a valid road surface. This scan skips air and the decorative
   * cover listed by {@link #isDecorativeCover(BlockState)} and stops at the first real ground or
   * obstruction. It never mutates the cover; callers write only the returned position, and the
   * existing ownership predicates decide whether that position may be written.
   *
   * @return the position of the resolved ground/obstruction, or {@code null} when unavailable
   */
  public static BlockPos findSurfaceBlock(ServerWorld world, int x, int z) {
    if (!isChunkLoaded(world, x, z)) {
      return null;
    }
    int topY = world.getTopY();
    int bottomY = world.getBottomY();
    int y = resolveGroundY(
        topY,
        bottomY,
        candidateY -> world.getBlockState(new BlockPos(x, candidateY, z)).isAir(),
        candidateY -> isDecorativeCover(world.getBlockState(new BlockPos(x, candidateY, z))));
    if (y == NO_GROUND) {
      return null;
    }
    return new BlockPos(x, y, z);
  }

  /**
   * Block eligibility for path wearing. Only natural surface blocks that are safe to
   * transform into path elements are eligible. Player-placed blocks, containers,
   * functional blocks, valuable blocks, and already-worn blocks are excluded. Delegates to the
   * shared {@link TerrainMutationSafety} contract so road wear and ecological succession agree on
   * terrain eligibility and on road-surface protection.
   *
   * Limitation: Without block-placement provenance, we cannot distinguish player-placed
   * GRASS_BLOCK from natural GRASS_BLOCK. This is a conservative check based on block
   * type only. If reliable placement provenance becomes available, this should be extended.
   */
  public static boolean isPathEligibleBlock(Block block) {
    return TerrainMutationSafety.canWearAsRoad(block);
  }

  public static BlockPos findSurface(ServerWorld world, int x, int z) {
    if (!isChunkLoaded(world, x, z)) {
      return null;
    }
    for (int y = world.getTopY(); y > world.getBottomY(); y--) {
      BlockPos pos = new BlockPos(x, y, z);
      if (world.getBlockState(pos).isAir() && !world.getBlockState(pos.down()).isAir()) {
        return pos;
      }
    }
    return null;
  }
}
