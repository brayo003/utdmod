package com.utdmod.interpretation;

import com.utdmod.config.UTDConfig;
import com.utdmod.core.TensionTraceClock;
import com.utdmod.experiment.ExperimentLogger;
import com.utdmod.tension.ChunkTensionData;
import com.utdmod.tension.ModalState;
import com.utdmod.tension.SubstrateState;
import net.minecraft.server.world.ServerWorld;
import net.minecraft.util.math.ChunkPos;

import java.util.HashMap;
import java.util.Map;

/**
 * Per-world interpretation coordinator.
 *
 * <p>FINAL_AWE9_CLOSURE: when a {@link BoundedInterpretationScheduler} is registered for a world
 * via {@link #registerScheduler}, all subsequent interpretation is delegated to it. The scheduler
 * processes positions in bounded slices; callers must drive it via
 * {@link BoundedInterpretationScheduler#runSlice} each tick and read results from
 * {@link BoundedInterpretationScheduler#latest()}.
 *
 * <p>When no scheduler is registered, {@link #interpretWorld} runs the legacy synchronous path
 * (unchanged, used by test environments and the synchronous fallback tick path).
 */
public final class InterpretationService {
  static final Map<ServerWorld, BehaviorSelector> SELECTORS = new HashMap<>();
  static final Map<ServerWorld, Map<ChunkPos, ChunkInterpretation>> LATEST = new HashMap<>();
  private static final Map<ServerWorld, BoundedInterpretationScheduler> SCHEDULERS = new HashMap<>();

  private InterpretationService() {}

  // ---- Scheduler registration ----

  public static void registerScheduler(ServerWorld world, BoundedInterpretationScheduler sched) {
    SCHEDULERS.put(world, sched);
  }

  public static BoundedInterpretationScheduler getScheduler(ServerWorld world) {
    return SCHEDULERS.get(world);
  }

  // ---- Synchronous path (fallback / test environments) ----

  /**
   * Synchronous interpretation pass. Used when no {@link BoundedInterpretationScheduler} is
   * registered (test environments, synchronous fallback tick path). Writes directly to LATEST.
   */
  public static Map<ChunkPos, ChunkInterpretation> interpretWorld(ServerWorld world,
                                                                  Iterable<ChunkPos> positions) {
    ChunkTensionData data = ChunkTensionData.getServerState(world);
    // PRODUCTION_EPOCH_SLICED_MIGRATION: use the published epoch snapshot directly.
    Map<ChunkPos, SubstrateState> snapshot = data.getPublishedSubstrateView();

    BehaviorSelector selector = SELECTORS.computeIfAbsent(world, ignored -> new BehaviorSelector());
    Map<ChunkPos, ChunkInterpretation> interpretations = new HashMap<>();
    long tick = TensionTraceClock.getServerTick();

    for (ChunkPos pos : positions) {
      if (!world.isChunkLoaded(pos.x, pos.z)) continue;
      SubstrateState substrate = snapshot.get(pos);
      if (substrate == null) continue;

      BehaviorSelector.ChunkPosKey key = new BehaviorSelector.ChunkPosKey(pos.x, pos.z);
      int persistence = selector.persistenceFor(key);
      SubstrateSemantics semantics = SubstrateInterpretationEngine.computeSemantics(pos, substrate, snapshot);
      GameplayIntent candidate = SubstrateInterpretationEngine.inferIntent(tick, pos, substrate, semantics, persistence);
      GameplayIntent intent = selector.select(tick, key, candidate);

      ModalSemantics modalSemantics = null;
      if (UTDConfig.modalEnabled) {
        ModalState modal = data.getModalState(pos);
        modalSemantics = ModalInterpretationEngine.compute(modal);
      }

      ChunkInterpretation interpretation = new ChunkInterpretation(
          pos, substrate, com.utdmod.tension.SpatialStencil.fromChunkNeighbors(pos, substrate, snapshot),
          semantics, intent, modalSemantics,
          data.getTraversalExposure(pos), data.getTraversalAxisX(pos), data.getTraversalAxisZ(pos));
      interpretations.put(pos, interpretation);
      ExperimentLogger.logInterpretationSnapshot(tick, world, interpretation);
    }

    LATEST.put(world, interpretations);
    return interpretations;
  }

  // ---- Result accessors ----

  public static ChunkInterpretation get(ServerWorld world, ChunkPos pos) {
    // Prefer the bounded scheduler's latest if registered
    BoundedInterpretationScheduler sched = SCHEDULERS.get(world);
    if (sched != null) {
      return sched.latest().get(pos);
    }
    Map<ChunkPos, ChunkInterpretation> map = LATEST.get(world);
    return map != null ? map.get(pos) : null;
  }

  public static Map<ChunkPos, ChunkInterpretation> latestForWorld(ServerWorld world) {
    BoundedInterpretationScheduler sched = SCHEDULERS.get(world);
    if (sched != null) return sched.latest();
    return LATEST.getOrDefault(world, Map.of());
  }

  public static void clearWorld(ServerWorld world) {
    BoundedInterpretationScheduler sched = SCHEDULERS.remove(world);
    if (sched != null) sched.clearWorld();
    SELECTORS.remove(world);
    LATEST.remove(world);
  }
}
