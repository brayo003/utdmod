package com.utdmod.ecology;

import com.utdmod.experiment.WorldMutationAudit;
import com.utdmod.core.Region;
import com.utdmod.core.RegionManager;
import com.utdmod.core.RegionPersistentState;
import com.utdmod.core.RegionState;
import com.utdmod.core.TensionServerTick;
import com.utdmod.core.TerrainMutationSafety;
import com.utdmod.coupling.EndogenousCoupling;
import com.utdmod.coupling.EndogenousProvider;
import com.utdmod.coupling.EndogenousSource;
import com.utdmod.diag.DiagnosticLogs;
import com.utdmod.environment.EnvironmentalInitialization;
import com.utdmod.environment.EnvironmentalProcess;
import com.utdmod.environment.EnvironmentalScheduler;
import com.utdmod.environment.EnvironmentContext;
import com.utdmod.environment.MinecraftEnvironmentContextSource;
import com.utdmod.interpretation.SpatialBehaviorHelper;
import com.utdmod.replay.SemanticTelemetry;
import com.utdmod.tension.TensionThresholds;
import net.fabricmc.fabric.api.event.lifecycle.v1.ServerTickEvents;
import net.minecraft.block.Block;
import net.minecraft.block.Blocks;
import net.minecraft.block.BlockState;
import net.minecraft.registry.RegistryKey;
import net.minecraft.registry.RegistryKeys;
import net.minecraft.registry.tag.BlockTags;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.world.ServerWorld;
import net.minecraft.util.Identifier;
import net.minecraft.util.math.BlockPos;
import net.minecraft.util.math.ChunkPos;
import net.minecraft.world.World;

import java.util.ArrayList;
import java.util.HashMap;
import java.util.HashSet;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.function.Function;

/**
 * Lightweight visual ecological succession driven by region state.
 * This is intentionally decorative and constrained to active-region chunks only.
 */
public final class RegionEcologyManager {
    private static final int REGION_STEP = 4;
    private static final int CHUNKS_PER_REGION = 2;
    private static final int BLOCKS_PER_CHUNK = 2;
    private static final int MAX_STRESS = 20;

    /**
     * AWE-4 neighbourhood geometry: the four cardinal chunk steps. Chunk adjacency is shared edges,
     * not corners, because a corner-only contact has no shared boundary over which material could
     * move and would make the lattice sensitive to diagonal ordering. The order is fixed so every
     * sampler, planner and digest sees the same neighbourhood.
     */
    private static final int[][] CARDINAL_DIRECTIONS = {{1, 0}, {-1, 0}, {0, 1}, {0, -1}};

    /**
     * Bounded attempts to resolve an eligible ground column per visual sample. Columns occupied by a
     * trunk, an ineligible top block, or a protected surface are skipped; the cap keeps a single
     * sample from scanning an unbounded number of columns.
     */
    private static final int VISUAL_SAMPLE_ATTEMPTS = 4;

    /**
     * Minimum consecutive low-tension region steps before recovery support is granted. Matches the
     * existing substrate-mediated recovery gate in {@link #selectPolicy} (40 region steps).
     */
    private static final int RECOVERY_MIN_LOW_TENSION_TICKS = 40;

    /**
     * Substrate-derived regional state used by ecological policy selection.
     * These values are computed from the shared substrate (via Region aggregates)
     * and provide the causal link from substrate state to ecological decisions.
     *
     * @param meanTension   Mean derived tension T(x) across region chunks.
     * @param meanDepth      Mean substrate field depth — historical age of disturbance.
     * @param meanMemory     Mean substrate memory — persistence of disturbance.
     * @param meanActivation Mean substrate activation — current activity level.
     */
    public record RegionalSubstrateState(
        double meanTension,
        double meanDepth,
        double meanMemory,
        double meanActivation
    ) {
        /** Zero state for regions with no substrate activity (untouched). */
        static final RegionalSubstrateState ZERO = new RegionalSubstrateState(0.0, 0.0, 0.0, 0.0);

        static RegionalSubstrateState from(Region region) {
            if (region == null) return ZERO;
            return new RegionalSubstrateState(
                region.getMeanTension(),
                region.getMeanDepth(),
                region.getMeanMemory(),
                region.getMeanActivation()
            );
        }
    }

    /**
     * How a given disturbance type expresses itself on the local surface, independent of the
     * severity/stage ladder. This is the "different types produce different responses" mapping: the
     * dominant disturbance type of a region step selects the treatment the degradation effects
     * apply, so forestry, fire, mining, construction, farming and hunting each leave a
     * distinguishable mark instead of one anonymous degraded look.
     *
     * <p>The mapping is a pure function of the disturbance type (testable without a live world);
     * the block-level realisation lives in the degradation appliers.
     */
    enum SurfaceTreatment {
        /** Forestry: canopy and vegetation loss over exposed dirt. */
        EXPOSE_DIRT,
        /** Fire: scorched ground with dead vegetation, regrowth delayed. */
        BURN,
        /** Mining: scattered stone rubble and gravel rather than soil. */
        EXPOSE_GRAVEL,
        /** Construction: compacted, persistent bare ground. */
        OCCUPY,
        /** Farming: tilled ground that still supports regrowth once abandoned. */
        CULTIVATE,
        /** Hunting: light trampling of ground vegetation only. */
        TRAMPLE
    }

    /**
     * The surface treatment implied by a disturbance type. A {@code null} type (no disturbance this
     * step) falls back to {@link SurfaceTreatment#EXPOSE_DIRT}, the neutral degradation look.
     */
    static SurfaceTreatment treatmentFor(DisturbanceInterpreter.EventType type) {
        if (type == null) {
            return SurfaceTreatment.EXPOSE_DIRT;
        }
        return switch (type) {
            case FORESTRY -> SurfaceTreatment.EXPOSE_DIRT;
            case FIRE -> SurfaceTreatment.BURN;
            case MINING -> SurfaceTreatment.EXPOSE_GRAVEL;
            case CONSTRUCTION -> SurfaceTreatment.OCCUPY;
            case FARMING -> SurfaceTreatment.CULTIVATE;
            case HUNTING -> SurfaceTreatment.TRAMPLE;
        };
    }

    private static final Map<Integer, Integer> stressByRegion = new HashMap<>();
    private static final Map<Integer, RegionHistory> historyByRegion = new HashMap<>();
    private static final Map<Integer, RegionState> previousStateByRegion = new HashMap<>();
    /**
     * Sustained low-tension tick counter per region, used for substrate-mediated recovery.
     * Recovery requires not just a counter reaching zero, but sustained low substrate pressure.
     */
    private static final Map<Integer, Long> lowTensionTicksByRegion = new HashMap<>();
    /**
     * Last tick each identity was observed live (or recorded activity). Transient caches are
     * retained for {@link #IDENTITY_CACHE_RETENTION_TICKS} after an identity stops appearing in
     * the live region list, so a temporarily unloaded region resumes with its state, while a
     * permanently retired identity cannot grow the maps forever.
     */
    private static final Map<Integer, Long> lastSeenTickByIdentity = new HashMap<>();
    /**
     * Progressive succession progression variables per region identity. This is the finer-grained
     * local succession stage layered on top of the broad {@link EcologyPolicy}. Transient here and
     * made durable through {@link com.utdmod.core.RegionPersistentState}.
     */
    private static final Map<Integer, SuccessionState> successionByRegion = new HashMap<>();
    /**
     * Last observed history counters per identity, used to derive the <em>increment</em> of
     * disturbance since the previous region step. Disturbance is an event rate, not a lifetime
     * total, so recovery is possible once activity stops.
     */
    private static final Map<Integer, int[]> lastCountersByRegion = new HashMap<>();
    /**
     * ~5 minutes at 20 TPS. This is a cache-retention grace period, not a gameplay timer and not
     * the durable-history deletion policy. Durable regional identity/history is stored in
     * {@link com.utdmod.core.RegionPersistentState}; a local unit whose environment has been
     * initialized is persistent autonomous state and is retained even after this transient grace.
     */
    static final long IDENTITY_CACHE_RETENTION_TICKS = 6000L;

    /**
     * Chunk-local ecological state (spec PART IV C1). Keyed by world + chunk position, so the local
     * condition belongs to the place rather than to an ephemeral region identity — it survives a
     * region split or merge, and a neighbouring region can never overwrite it.
     */
    private static final Map<LocalKey, LocalEcologyState> localEcologyByChunk = new HashMap<>();
    /** Last tick each local unit's chunk was owned by a live region; drives bounded retention. */
    private static final Map<LocalKey, Long> localLastSeenTick = new HashMap<>();
    /**
     * Fallback bus used only when the server exposes no durable regional store (reference/headless
     * harnesses). It keeps the same dimension-aware, bounded semantics as the production bus but is
     * process-local. The production path always uses the bus embedded in
     * {@link com.utdmod.core.RegionPersistentState}.
     */
    private static final DisturbanceBus fallbackBus = new DisturbanceBus();
    /**
     * AWE-6 duplicate-catch-up guard. A single chunk may be reached by only one region step, but
     * the guard makes the bound explicit: at most one dormant catch-up invocation per local unit
     * per server tick. The entry is transient and is dropped with the unit.
     */
    private static final Map<LocalKey, Long> lastCatchUpTickByChunk = new HashMap<>();

    /** Hard cap on retained local units so the spatial layer cannot grow without bound. */
    static final int MAX_LOCAL_UNITS = 32768;

    /**
     * Per-step decay of the local disturbance accumulator. Recent disturbance fades so an
     * abandoned patch can recover; a sustained disturbance keeps re-adding energy.
     */
    static final double LOCAL_DISTURBANCE_DECAY = 0.5;

    /** Weight of neighbour conditions in transition blending and influence terms. */
    static final double NEIGHBOUR_WEIGHT = SpatialEcology.DEFAULT_NEIGHBOUR_WEIGHT;

    // ---------------------------------------------------------------------------------------------
    // Observational instrumentation. Never read by a decision path.
    // ---------------------------------------------------------------------------------------------

    /** True once the server-tick handler has been subscribed in this process. */
    private static boolean registered;
    /** Gated handler invocations (one per {@link #REGION_STEP} server ticks). */
    private static long regionSteps;
    /** Region steps that actually resolved a live region and world. */
    private static long regionsProcessed;
    /** Calls to {@link SuccessionModel#update} for the regional state. */
    private static long regionalSuccessionUpdates;
    /** Calls to {@link SuccessionModel#update} for a chunk-local unit. */
    private static long localSuccessionUpdates;
    /** Total surface mutations applied by the succession effects. */
    private static long blocksApplied;
    private static long lastProcessedTick = -1L;
    private static int lastProcessedIdentity = -1;

    /** Visual-layer columns visited (observational; never read by a decision path). */
    private static long visualColumns;
    /** Columns left intact by the deterministic intactness/refuge field at a degrading stage. */
    private static long visualRefuges;
    /** Columns in the sparse transition band (cover thinned, ground not exposed). */
    private static long visualTransitional;
    /** Ground-cover blocks removed/replaced by the visual layer. */
    private static long visualThinned;
    /** Ground blocks exposed to the treatment's bare material. */
    private static long visualExposed;
    /** Dead-bush accents placed. */
    private static long visualDeadBushPlaced;
    /** Rubble accents placed. */
    private static long visualScars;
    /** Ground columns restored to grass by recovery. */
    private static long visualRestored;
    /** Undergrowth blocks placed by recovery/colonisation. */
    private static long visualRegrown;
    /** Ancient accent blocks placed. */
    private static long visualAncientAccents;
    /** Nanoseconds spent in the visual decision + application path (observational). */
    private static long visualNanosTotal;
    private static long visualNanosMax;
    /** Last per-vector disturbance breakdown observed for each region identity. */
    private static final Map<Integer, DisturbanceInterpreter.Breakdown> lastBreakdownByRegion = new HashMap<>();
    /** Last scalar disturbance energy consumed by the regional succession step. */
    private static final Map<Integer, Double> lastDisturbanceByRegion = new HashMap<>();
    /** Last dominant regional vector, or {@code null} for a zero step. */
    private static final Map<Integer, DisturbanceInterpreter.EventType> lastDominantByRegion = new HashMap<>();
    /** Accepted companion-integration disturbances deposited into local ecological history. */
    private static long integrationDisturbanceUpdates = 0L;
    /**
     * Persistent Phase A4 selection cursor per region identity. Bounded to live identities and
     * pruned with the other identity caches; never read by a simulation equation.
     */
    private static final Map<Integer, RegionSelectionCursor> selectionCursorByRegion = new HashMap<>();

    // ---------------------------------------------------------------------------------------------
    // AWE-4 spatial instrumentation. Observational only; never read by a decision path.
    // ---------------------------------------------------------------------------------------------
    /** Unordered neighbour pairs for which a litter exchange was committed. */
    private static long spatialExchangePairs;
    /** Exchanges that actually moved a non-zero amount. */
    private static long spatialExchangeEvents;
    /** Total absolute litter moved between units. */
    private static double spatialLitterMoved;
    /** Chunk steps that received a non-zero neighbour propagule pressure. */
    private static long spatialPropaguleSteps;
    /** A4: selection cursors created or rebuilt (membership change or first use). */
    private static long selectionCursorsBuilt;
    /** A4: selections served from a persistent cursor. */
    private static long selectionCalls;
    /** A4: cycle rollovers (each rebuilds one permutation). */
    private static long selectionCycleRollovers;

    /**
     * One planned conservative exchange. The pair is stored in canonical coordinate order and the
     * flux is signed into {@link #a}, so applying plans in any order produces the same result.
     */
    record LitterExchange(LocalKey a, LocalKey b, double deltaIntoA) {}

    /**
     * Identity-independent key for one local ecological unit: the world plus the chunk position.
     * A record so equality/hashCode are value-based and stable across region identity changes.
     */
    record LocalKey(RegistryKey<World> world, int x, int z) {
        static LocalKey of(RegistryKey<World> world, ChunkPos pos) {
            return new LocalKey(world, pos.x, pos.z);
        }
    }

    private RegionEcologyManager() {}

    /**
     * Durable slice of one region's ecology state. The {@link RegionHistory} and
     * {@link SuccessionState} are defensively copied so a persistence capture can never alias the
     * live mutable objects.
     */
    public record EcologySnapshot(int stress, RegionHistory history,
                                  RegionState previousState, long lowTensionTicks,
                                  SuccessionState succession) {}

    /** Snapshot every region ecology entry for durable capture. */
    public static Map<Integer, EcologySnapshot> snapshotForPersistence() {
        Map<Integer, EcologySnapshot> snapshot = new HashMap<>();
        Set<Integer> identities = new HashSet<>();
        identities.addAll(historyByRegion.keySet());
        identities.addAll(stressByRegion.keySet());
        identities.addAll(previousStateByRegion.keySet());
        identities.addAll(lowTensionTicksByRegion.keySet());
        identities.addAll(successionByRegion.keySet());
        for (Integer identity : identities) {
            if (identity == null) continue;
            RegionHistory history = historyByRegion.get(identity);
            SuccessionState succession = successionByRegion.get(identity);
            snapshot.put(identity, new EcologySnapshot(
                stressByRegion.getOrDefault(identity, 0),
                history == null ? new RegionHistory() : history.copy(),
                previousStateByRegion.get(identity),
                lowTensionTicksByRegion.getOrDefault(identity, 0L),
                succession == null ? new SuccessionState() : succession.copy()));
        }
        return snapshot;
    }

    /**
     * Restore one persisted record into the transient ecology maps. Used by
     * {@code RegionManager} hydration on world load. The persisted last-seen tick belongs to a
     * previous process and is deliberately not reused: the transient retention window starts
     * fresh, while long-term retention is governed by the durable record's wall-clock stamp.
     */
    public static void restoreFromPersistence(com.utdmod.core.RegionPersistentState.RegionRecord record) {
        if (record == null || record.getIdentityId() <= 0) return;
        int identity = record.getIdentityId();
        historyByRegion.put(identity, record.getHistory().copy());
        if (record.getStress() != 0) {
            stressByRegion.put(identity, Math.max(0, record.getStress()));
        }
        if (record.getPreviousState() != null && !record.getPreviousState().isEmpty()) {
            try {
                previousStateByRegion.put(identity, RegionState.valueOf(record.getPreviousState()));
            } catch (IllegalArgumentException ignored) {
                // Unknown state name (e.g. a newer schema): leave unset rather than guessing.
            }
        }
        if (record.getLowTensionTicks() > 0) {
            lowTensionTicksByRegion.put(identity, record.getLowTensionTicks());
        }
        if (record.getSuccession() != null) {
            successionByRegion.put(identity, record.getSuccession().copy());
        }
        // Seed the disturbance baseline from the restored counters so the first step after a
        // restart sees zero increment rather than treating the entire lifetime total as new.
        lastCountersByRegion.put(identity, countSnapshot(record.getHistory()));
        lastSeenTickByIdentity.put(identity, TensionServerTick.getTickCounter());
    }

    /** Clear all transient per-identity caches. Called when a new server instance is hydrated. */
    public static void resetTransientCaches() {
        stressByRegion.clear();
        historyByRegion.clear();
        previousStateByRegion.clear();
        lowTensionTicksByRegion.clear();
        lastSeenTickByIdentity.clear();
        successionByRegion.clear();
        lastCountersByRegion.clear();
        localEcologyByChunk.clear();
        localLastSeenTick.clear();
        lastCatchUpTickByChunk.clear();
        fallbackBus.copyFrom(new DisturbanceBus());
        lastBreakdownByRegion.clear();
        lastDisturbanceByRegion.clear();
        lastDominantByRegion.clear();
        integrationDisturbanceUpdates = 0L;
        selectionCursorByRegion.clear();
        visualColumns = 0;
        visualRefuges = 0;
        visualTransitional = 0;
        visualThinned = 0;
        visualExposed = 0;
        visualDeadBushPlaced = 0;
        visualScars = 0;
        visualRestored = 0;
        visualRegrown = 0;
        visualAncientAccents = 0;
        visualNanosTotal = 0;
        visualNanosMax = 0;
        spatialExchangePairs = 0;
        spatialExchangeEvents = 0;
        spatialLitterMoved = 0.0;
        spatialPropaguleSteps = 0;
        selectionCursorsBuilt = 0;
        selectionCalls = 0;
        selectionCycleRollovers = 0;
    }

    public static void register() {
        if (registered) {
            // One server-level handler is correct. Duplicate registration would step every region
            // twice per cadence and is never intended (hot-reload / harness safety).
            return;
        }
        registered = true;
        ServerTickEvents.END_SERVER_TICK.register(RegionEcologyManager::onEndServerTick);
        // AWE-3: the ecology owner installs the sole production endogenous provider. The
        // provider is observational (peekLocal) and returns NONE when a chunk has no local
        // ecological unit, so registration cannot create ecology or force substrate change.
        EndogenousCoupling.installProvider(ENDOGENOUS_PROVIDER);
    }

    /**
     * Production AWE-3 provider: sample the already-owned local ecological unit for the chunk.
     * Never creates state, never loads chunks, never depends on player presence.
     */
    private static final EndogenousProvider ENDOGENOUS_PROVIDER = (world, pos) -> {
        if (world == null || pos == null) {
            return EndogenousSource.NONE;
        }
        RegistryKey<World> key;
        try {
            key = world.getRegistryKey();
        } catch (RuntimeException headlessWorldWithoutRegistryKey) {
            // Constructor-bypassed headless worlds may not expose a registry key. No mapping is
            // available, so the mathematically safe contribution is zero.
            return EndogenousSource.NONE;
        }
        if (key == null) {
            return EndogenousSource.NONE;
        }
        LocalEcologyState local = peekLocal(key, pos);
        if (local == null) {
            return EndogenousSource.NONE;
        }
        return EcologicalEndogenousCoupling.signal(local.environment(), local.succession());
    };

    /** Observational: whether the succession tick is subscribed in this process. */
    public static boolean isRegistered() {
        return registered;
    }

    /** Observational: gated handler invocations since process start. */
    public static long getRegionSteps() {
        return regionSteps;
    }

    /** Observational: region steps that resolved a live region and world. */
    public static long getRegionsProcessed() {
        return regionsProcessed;
    }

    /** Observational: regional {@link SuccessionModel#update} calls (must be nonzero when active). */
    public static long getRegionalSuccessionUpdates() {
        return regionalSuccessionUpdates;
    }

    /** Observational: chunk-local {@link SuccessionModel#update} calls. */
    public static long getLocalSuccessionUpdates() {
        return localSuccessionUpdates;
    }

    /** Observational: total surface mutations applied by succession effects. */
    public static long getBlocksApplied() {
        return blocksApplied;
    }

    /** AWE-4 observational: unordered neighbour pairs that committed a litter exchange. */
    public static long getSpatialExchangePairs() {
        return spatialExchangePairs;
    }

    /** AWE-4 observational: exchanges that moved a non-zero amount. */
    public static long getSpatialExchangeEvents() {
        return spatialExchangeEvents;
    }

    /** AWE-4 observational: total absolute litter moved between units. */
    public static double getSpatialLitterMoved() {
        return spatialLitterMoved;
    }

    /** AWE-4 observational: chunk steps that received non-zero neighbour propagule pressure. */
    public static long getSpatialPropaguleSteps() {
        return spatialPropaguleSteps;
    }

    public static long getLastProcessedTick() {
        return lastProcessedTick;
    }

    public static int getLastProcessedIdentity() {
        return lastProcessedIdentity;
    }

    /** Observational: last per-vector breakdown for a region, or {@code null} if never stepped. */
    public static DisturbanceInterpreter.Breakdown lastBreakdown(int identityId) {
        return lastBreakdownByRegion.get(identityId);
    }

    /** Observational: last scalar disturbance energy consumed for a region. */
    public static Double lastDisturbance(int identityId) {
        return lastDisturbanceByRegion.get(identityId);
    }

    /** Observational: last dominant regional vector for a region. */
    public static DisturbanceInterpreter.EventType lastDominant(int identityId) {
        return lastDominantByRegion.get(identityId);
    }

    /** Observational: current succession state for a region, or {@code null} if never stepped. */
    public static SuccessionState successionState(int identityId) {
        SuccessionState state = successionByRegion.get(identityId);
        return state == null ? null : state.copy();
    }

    /** Observational: current regional history counters for a region, or {@code null}. */
    public static RegionHistory historyState(int identityId) {
        RegionHistory history = historyByRegion.get(identityId);
        return history == null ? null : history.copy();
    }

    /** Observational: current stress for a region (0 when absent). */
    public static int stressState(int identityId) {
        return stressByRegion.getOrDefault(identityId, 0);
    }

    /** Observational: stable snapshot of the manager lifecycle counters. */
    public static Map<String, Object> runtimeSnapshot() {
        Map<String, Object> m = new java.util.LinkedHashMap<>();
        m.put("registered", registered);
        m.put("region_steps", regionSteps);
        m.put("regions_processed", regionsProcessed);
        m.put("regional_succession_updates", regionalSuccessionUpdates);
        m.put("local_succession_updates", localSuccessionUpdates);
        m.put("blocks_applied", blocksApplied);
        m.put("spatial_exchange_pairs", spatialExchangePairs);
        m.put("spatial_exchange_events", spatialExchangeEvents);
        m.put("spatial_litter_moved", spatialLitterMoved);
        m.put("spatial_propagule_steps", spatialPropaguleSteps);
        m.put("selection_cursors", selectionCursorByRegion.size());
        m.put("selection_cursors_built", selectionCursorsBuilt);
        m.put("selection_calls", selectionCalls);
        m.put("selection_cycle_rollovers", selectionCycleRollovers);
        m.put("last_processed_tick", lastProcessedTick);
        m.put("last_processed_identity", lastProcessedIdentity);
        m.put("retained_identities", historyByRegion.size());
        m.put("retained_local_units", localEcologyByChunk.size());
        m.put("visual_columns", visualColumns);
        m.put("visual_refuges", visualRefuges);
        m.put("visual_transitional", visualTransitional);
        m.put("visual_thinned", visualThinned);
        m.put("visual_exposed", visualExposed);
        m.put("visual_dead_bush", visualDeadBushPlaced);
        m.put("visual_scars", visualScars);
        m.put("visual_restored", visualRestored);
        m.put("visual_regrown", visualRegrown);
        m.put("visual_ancient", visualAncientAccents);
        m.put("visual_us_mean", visualColumns == 0 ? 0.0
            : (visualNanosTotal / 1000.0) / visualColumns);
        m.put("visual_us_max", visualNanosMax / 1000.0);
        return m;
    }

    public static void recordMiningHistory(ServerWorld world, BlockPos pos, boolean treeCut) {
        recordHistory(world, pos,
            treeCut ? DisturbanceInterpreter.EventType.FORESTRY : DisturbanceInterpreter.EventType.MINING);
    }

    /** Counts a player-caused passive-animal death exactly once per {@code AFTER_DEATH} event. */
    public static void recordAnimalKilled(ServerWorld world, BlockPos pos) {
        recordHistory(world, pos, DisturbanceInterpreter.EventType.HUNTING);
    }

    /** Counts a mature vanilla crop broken by a player as one harvest. */
    public static void recordCropHarvested(ServerWorld world, BlockPos pos) {
        recordHistory(world, pos, DisturbanceInterpreter.EventType.FARMING);
    }

    /** Counts a fire block confirmed to have been created by a player interaction. */
    public static void recordFireStarted(ServerWorld world, BlockPos pos) {
        recordHistory(world, pos, DisturbanceInterpreter.EventType.FIRE);
    }

    /** Counts a block placement confirmed to have changed the world on the following tick. */
    public static void recordStructureBuilt(ServerWorld world, BlockPos pos) {
        recordHistory(world, pos, DisturbanceInterpreter.EventType.CONSTRUCTION);
    }

    /** Resolve the durable bus for {@code world}, or the process-local fallback. */
    static DisturbanceBus busFor(ServerWorld world) {
        RegionPersistentState state = stateFor(world == null ? null : world.getServer());
        return state == null ? fallbackBus : state.bus();
    }

    /** Mark the durable compound dirty after a bus mutation. */
    private static void markBusMutated(ServerWorld world) {
        RegionPersistentState state = stateFor(world == null ? null : world.getServer());
        if (state != null) {
            state.markMutated();
        }
    }

    private static RegionPersistentState stateFor(MinecraftServer server) {
        if (server == null) {
            return null;
        }
        try {
            return RegionPersistentState.getServerState(server);
        } catch (Throwable ignored) {
            // Reference/headless adapters may not expose a durable persistent-state manager.
            return null;
        }
    }

    private static ServerWorld worldForKey(MinecraftServer server, DisturbanceBus.Key key) {
        if (server == null || key == null) {
            return null;
        }
        Identifier id = Identifier.tryParse(key.world());
        if (id == null) {
            return null;
        }
        return server.getWorld(RegistryKey.of(RegistryKeys.WORLD, id));
    }

    /**
     * Record one physical disturbance event. The event is accepted exactly once into the durable
     * bus, keyed by {@code (world, chunk, sequence)}; the regional counter and the local accumulator
     * then consume it through their independent acknowledgements.
     *
     * <p>If the chunk has no region yet, the packet stays pending for the regional consumer while
     * the local consumer still receives it. Region membership never decides whether a physical event
     * is recorded. When a region later claims the chunk, {@link #replayPending(MinecraftServer)}
     * applies the packet to the regional counter and retires it.
     */
    private static void recordHistory(ServerWorld world, BlockPos pos,
                                      DisturbanceInterpreter.EventType type) {
        if (world == null || pos == null || type == null) {
            return;
        }
        ChunkPos chunk = new ChunkPos(pos);
        long tick = TensionServerTick.getTickCounter();
        DisturbanceBus bus = busFor(world);
        DisturbanceBus.Key key = DisturbanceBus.Key.of(world.getRegistryKey(), chunk);
        DisturbanceBus.Packet accepted = bus.accept(key, tick, type,
            type.weight() / DisturbanceInterpreter.REFERENCE, true);
        if (accepted == null) {
            // Invalid input or sequence exhaustion: already counted and never fabricated.
            return;
        }
        Region region = RegionManager.getRegionForChunk(world, chunk);
        pump(world, bus, key, region, tick);
        // Causal stage: record the mining/forestry perturbation as it lands in region + local history.
        if (region == null) {
            return;
        }
        RegionHistory regHistory = getOrCreateHistory(region.getIdentityId(), tick);
        try {
            Map<String, Object> f = new HashMap<>();
            f.put("disturbanceType", type.name());
            f.put("regionId", region.getIdentityId());
            f.put("chunk", chunk.x + "," + chunk.z);
            f.put("blocksMined", regHistory.getBlocksMined());
            f.put("treesCut", regHistory.getTreesCut());
            WorldMutationAudit.event(world, "ecology", RegionEcologyManager.class.getName(),
                "RegionEcologyManager.recordHistory", "disturbance_recorded", f);
        } catch (Throwable ignored) { /* telemetry must never change simulation */ }
    }

    /**
     * Record a generic disturbance that entered through the companion integration boundary
     * ({@code UTDIntegrationActuation}) rather than through a typed vanilla event.
     *
     * <p>The integration API carries a bounded {@code disturbanceMagnitude}, not an activity type.
     * This method therefore deposits the magnitude as untyped local disturbance energy
     * ({@code type == null}) into the chunk's {@link LocalEcologyState}. It deliberately does
     * <em>not</em> increment any of the six typed regional counters: inventing a type (for example
     * {@code CONSTRUCTION}) would misreport what the companion actually did and would change the
     * region-level breakdown semantics.
     *
     * <p>The packet has no regional counter, so the regional consumer acknowledges it without
     * applying anything while the local consumer receives the energy. Region membership is not a
     * precondition: the local consumer applies the event even when the chunk has no region yet.
     *
     * @param world     target world; must be non-null
     * @param chunk     the chunk the accepted event targeted
     * @param magnitude bounded actuation magnitude
     */
    public static void recordIntegrationDisturbance(ServerWorld world, ChunkPos chunk,
                                                    double magnitude) {
        if (world == null || chunk == null || !(magnitude > 0.0) || Double.isNaN(magnitude)) {
            return;
        }
        double energy = DisturbanceInterpreter.clamp(
            magnitude / DisturbanceInterpreter.REFERENCE, 0.0, DisturbanceInterpreter.MAX_PER_STEP);
        if (energy <= 0.0) {
            return;
        }
        long tick = TensionServerTick.getTickCounter();
        DisturbanceBus bus = busFor(world);
        DisturbanceBus.Key key = DisturbanceBus.Key.of(world.getRegistryKey(), chunk);
        DisturbanceBus.Packet accepted = bus.accept(key, tick, null, energy, false);
        if (accepted == null) {
            return;
        }
        integrationDisturbanceUpdates++;
        Region region = RegionManager.getRegionForChunk(world, chunk);
        pump(world, bus, key, region, tick);
    }

    /**
     * Package-private seam for the integration-disturbance deposit. Kept separate from
     * {@link #recordIntegrationDisturbance(ServerWorld, ChunkPos, double)} so the conversion and
     * single-update semantics can be verified without a live world.
     */
    static void applyIntegrationDisturbance(LocalEcologyState local, double magnitude) {
        if (local == null || !(magnitude > 0.0) || Double.isNaN(magnitude)) {
            return;
        }
        double energy = DisturbanceInterpreter.clamp(
            magnitude / DisturbanceInterpreter.REFERENCE, 0.0, DisturbanceInterpreter.MAX_PER_STEP);
        if (energy <= 0.0) {
            return;
        }
        local.addDisturbance(energy, null);
        integrationDisturbanceUpdates++;
    }

    /**
     * Drive both consumers for one key, then retire every packet both have acknowledged.
     * Regional application is skipped when no region exists; the packet stays pending for replay.
     */
    private static void pump(ServerWorld world, DisturbanceBus bus, DisturbanceBus.Key key,
                             Region region, long tick) {
        if (bus == null) {
            return;
        }
        if (region != null) {
            ensureRegionalBaseline(region.getIdentityId(), tick);
            bus.applyRegional(key,
                packet -> applyRegionalPacket(region.getIdentityId(), packet, tick));
        } else {
            // Advance the regional mark only past packets this consumer is not responsible for.
            // The first responsible packet stops the drain and remains pending until a region exists.
            bus.applyRegional(key, null);
        }
        bus.applyLocal(key, packet -> applyLocalPacket(world, key, packet, tick));
        bus.retire(key);
        markBusMutated(world);
    }

    /**
     * Seed the regional counter baseline before the first replayed packet so the next region step
     * observes the increment. Without this, an event accepted before the region's first step would
     * sit in the lifetime counter and never become disturbance energy.
     */
    private static void ensureRegionalBaseline(int identityId, long tick) {
        if (lastCountersByRegion.containsKey(identityId)) {
            return;
        }
        RegionHistory history = getOrCreateHistory(identityId, tick);
        lastCountersByRegion.put(identityId, countSnapshot(history));
    }

    /** Apply one regional packet to the six-counter history, preserving aggregate multiplicity. */
    private static void applyRegionalPacket(int identityId, DisturbanceBus.Packet packet, long tick) {
        DisturbanceInterpreter.EventType type = packet.type();
        if (type == null) {
            return;
        }
        RegionHistory history = getOrCreateHistory(identityId, tick);
        long events = Math.min(packet.count(), (long) Integer.MAX_VALUE);
        for (long i = 0; i < events; i++) {
            switch (type) {
                case FORESTRY -> history.recordTreeCut();
                case MINING -> history.recordBlocksMined();
                case HUNTING -> history.recordAnimalKilled();
                case FARMING -> history.recordCropHarvested();
                case FIRE -> history.recordFireStarted();
                case CONSTRUCTION -> history.recordStructureBuilt();
            }
        }
    }

    /** Apply one local packet to the chunk-local accumulator, preserving aggregate multiplicity. */
    private static void applyLocalPacket(ServerWorld world, DisturbanceBus.Key key,
                                         DisturbanceBus.Packet packet, long tick) {
        if (world == null) {
            return;
        }
        ChunkPos chunk = new ChunkPos(key.x(), key.z());
        LocalEcologyState local = getOrCreateLocal(world.getRegistryKey(), chunk, tick);
        initializeLocalEnvironment(world, chunk, local);
        // Applying the aggregate's total energy once is equivalent to applying each original event
        // in order because addDisturbance clamps monotonically and every event is non-negative.
        local.addDisturbance(packet.totalEnergy(), packet.type());
    }

    /**
     * Replay every durable packet that a consumer has not acknowledged. Called after a region
     * snapshot is published and on hydration. Packets for chunks without a region stay pending;
     * they are not discarded merely because the chunk is unloaded or the region is absent.
     *
     * @return number of consumer packet operations handled
     */
    public static int replayPending(MinecraftServer server) {
        if (server == null) {
            return 0;
        }
        RegionPersistentState state = stateFor(server);
        DisturbanceBus bus = state == null ? fallbackBus : state.bus();
        int handled = 0;
        for (DisturbanceBus.Key key : bus.pendingKeys()) {
            ServerWorld world = worldForKey(server, key);
            if (world == null) {
                // Dimension unloaded: leave the packet durable and pending.
                continue;
            }
            long tick = TensionServerTick.getTickCounter();
            ChunkPos chunk = new ChunkPos(key.x(), key.z());
            Region region = RegionManager.getRegionForChunk(world, chunk);
            if (region != null) {
                ensureRegionalBaseline(region.getIdentityId(), tick);
                handled += bus.applyRegional(key,
                    packet -> applyRegionalPacket(region.getIdentityId(), packet, tick));
            } else {
                handled += bus.applyRegional(key, null);
            }
            // The local consumer is independent of region membership and remains available.
            handled += bus.applyLocal(key,
                packet -> applyLocalPacket(world, key, packet, tick));
            bus.retire(key);
        }
        if (state != null && handled > 0) {
            state.markMutated();
        }
        return handled;
    }

    /** Count of accepted integration disturbances deposited into local ecological history. */
    public static long integrationDisturbanceUpdates() {
        return integrationDisturbanceUpdates;
    }

    /**
     * Read-only GM/GD/GS observability for one chunk (G-02 / S2-C).
     *
     * <p>Returns the three bounded AWE-3 forcing values together with every ecological input they
     * are derived from, so a control can be constructed and a forcing difference attributed without
     * guessing. Nothing is created or mutated: an absent local unit yields
     * {@code available=false}. This is purely observational and does not alter the coupling model.
     */
    public static Map<String, Object> couplingDiagnostics(ServerWorld world, ChunkPos chunk) {
        Map<String, Object> out = new java.util.LinkedHashMap<>();
        LocalEcologyState local = (world == null || chunk == null)
            ? null : peekLocal(world.getRegistryKey(), chunk);
        if (local == null) {
            out.put("available", false);
            return out;
        }
        com.utdmod.environment.EnvironmentalState env = local.environment();
        SuccessionState succession = local.succession();
        EndogenousSource signal = EcologicalEndogenousCoupling.signal(env, succession);
        out.put("available", true);
        out.put("environmentInitialized", env.isInitialized());
        out.put("litter", env.litter());
        out.put("soilMaturity", succession.soilMaturity());
        out.put("tree", env.tree());
        out.put("shrub", env.shrub());
        out.put("habitatComplexity", env.habitatComplexity());
        out.put("woodyStructure", Math.min(1.0,
            env.tree() + EcologicalEndogenousCoupling.SHRUB_STRUCTURE_WEIGHT * env.shrub()));
        out.put("organicMemoryForcing", signal.organicMemoryForcing());
        out.put("structuralDepthForcing", signal.structuralDepthForcing());
        out.put("structuralResistanceForcing", signal.structuralResistanceForcing());
        return out;
    }

    /** Package-private seam so counter semantics can be tested without a live server. */
    static RegionHistory getOrCreateHistory(int identityId, long tick) {
        lastSeenTickByIdentity.put(identityId, tick);
        return historyByRegion.computeIfAbsent(identityId, ignored -> new RegionHistory());
    }

    // ---------------------------------------------------------------------------------------------
    // Local ecological units (spec PART IV C1).
    // ---------------------------------------------------------------------------------------------

    /** Get (creating a healthy default if absent) the local state for a chunk. */
    static LocalEcologyState getOrCreateLocal(RegistryKey<World> world, ChunkPos pos, long tick) {
        LocalKey key = LocalKey.of(world, pos);
        localLastSeenTick.put(key, tick);
        return localEcologyByChunk.computeIfAbsent(key, ignored -> new LocalEcologyState());
    }

    /**
     * AWE-1: seed the chunk's environmental process state once, from a deterministic function of the
     * world seed, chunk coordinates and sampled context.
     *
     * <p>This is idempotent by construction: {@link EnvironmentalInitialization#ensureInitialized}
     * returns immediately once the state is initialized, so a reload, a second live region touching
     * the chunk, or a retry can never overwrite an evolved state with a fresh seed. If the chunk is
     * not loaded the sampler returns {@code null} and seeding is deferred rather than force-loading
     * the chunk or guessing a context.
     */
    static void initializeLocalEnvironment(ServerWorld world, ChunkPos pos, LocalEcologyState local) {
        if (world == null || pos == null || local == null) {
            return;
        }
        if (local.environment().isInitialized()) {
            return;
        }
        EnvironmentContext context = MinecraftEnvironmentContextSource.sample(world, pos);
        EnvironmentalInitialization.ensureInitialized(
            local.environment(), world.getSeed(), pos.x, pos.z, context);
    }

    /**
     * AWE-2: advance an initialized environmental state by the elapsed simulated time since its last
     * environmental step.
     *
     * <p>Cadence is per-chunk, not global: the existing region round-robin may skip a chunk for a
     * while, so the process receives the actual elapsed interval (clamped by
     * {@link EnvironmentalScheduler}). A first call after initialization only records the baseline
     * tick. Calls within {@link EnvironmentalScheduler#MIN_INTERVAL_TICKS} are ignored, so the same
     * chunk cannot be double-stepped inside one intended interval. A missing or unloaded context
     * defers the step without advancing the tick, so nothing is lost.
     *
     * @return the sampled context if this call actually stepped the environment, otherwise
     *         {@code null}; callers use this to run AWE-2.5 on exactly the same interval and context
     */
    static EnvironmentContext stepLocalEnvironment(ServerWorld world, ChunkPos pos,
                                                   LocalEcologyState local, long tick) {
        if (world == null || pos == null || local == null || !local.environment().isInitialized()) {
            return null;
        }
        long lastTick = local.environmentLastStepTick();
        if (lastTick <= 0L) {
            local.setEnvironmentLastStepTick(tick);
            return null;
        }
        if (!EnvironmentalScheduler.shouldStep(lastTick, tick)) {
            return null;
        }
        EnvironmentContext context = MinecraftEnvironmentContextSource.sample(world, pos);
        if (context == null) {
            return null;
        }
        double elapsed = EnvironmentalScheduler.elapsedSeconds(lastTick, tick);
        EnvironmentalProcess.step(local.environment(), context, elapsed);
        local.setEnvironmentLastStepTick(tick);
        return context;
    }

    /**
     * AWE-2.5: run one succession step immediately after the AWE-2 environmental step, on the same
     * sampled context and the same elapsed interval, so the two processes cannot drift apart and a
     * chunk is never stepped twice in one cadence window.
     *
     * <p>{@code disturbanceEnergy} is the already-interpreted local disturbance for this step. The
     * existing {@link SuccessionModel#update} uses the same value for the progression ladder; this
     * call applies it to actual cover (1:1 into litter) and soil maturity. The two facets are
     * distinct state, so the same event is not consumed twice.
     *
     * @return the elapsed simulated seconds actually applied, or {@code 0} when this call did not
     *         step the environment. AWE-4 uses this to plan litter exchange only for units that
     *         really advanced.
     */
    static double stepLocalEcology(ServerWorld world, ChunkPos pos, LocalEcologyState local,
                                   long tick, double disturbanceEnergy) {
        return stepLocalEcology(world, pos, local, tick, disturbanceEnergy, 0.0);
    }

    /**
     * AWE-4 overload: the same single production local step, with bounded neighbour propagule
     * pressure supplied to the existing establishment gate. Zero pressure is the exact AWE-2.5
     * path. This class still owns the only call site; the spatial layer does not run a second
     * succession process.
     *
     * <p>AWE-6 adds the dormant path here without changing the active-horizon path: an interval at
     * or below {@link EnvironmentalScheduler#MAX_ELAPSED_SECONDS} is passed to the existing
     * AWE-2/AWE-2.5 operators exactly as before. Longer intervals are split into bounded,
     * interleaved slices by {@link DormantEvolution}; the persisted timestamp advances by exactly
     * the processed ticks and any remainder stays represented by that same timestamp. The caller
     * must already have a loaded chunk and a sampled context; this method never force-loads or
     * accesses unloaded blocks.
     */
    static double stepLocalEcology(ServerWorld world, ChunkPos pos, LocalEcologyState local,
                                   long tick, double disturbanceEnergy,
                                   double neighbourPropagulePressure) {
        if (world == null || pos == null || local == null
            || !local.environment().isInitialized()) {
            return 0.0;
        }
        long lastTick = local.environmentLastStepTick();
        if (lastTick <= 0L) {
            // First observation of an initialized unit: establish the baseline, do not invent an
            // interval from before this unit was ever simulated in this clock base.
            local.setEnvironmentLastStepTick(tick);
            return 0.0;
        }
        if (!EnvironmentalScheduler.shouldStep(lastTick, tick)) {
            return 0.0;
        }

        LocalKey key = LocalKey.of(world.getRegistryKey(), pos);
        Long previousInvocation = lastCatchUpTickByChunk.put(key, tick);
        if (previousInvocation != null && previousInvocation == tick) {
            return 0.0; // at most one catch-up invocation per unit per tick
        }

        EnvironmentContext context = MinecraftEnvironmentContextSource.sample(world, pos);
        if (context == null) {
            // Unloaded/invalid context: defer without advancing the timestamp. Nothing is lost.
            lastCatchUpTickByChunk.remove(key);
            return 0.0;
        }

        DormantEvolution.Plan plan = DormantEvolution.plan(lastTick, tick);
        if (!plan.hasWork()) {
            lastCatchUpTickByChunk.remove(key);
            return 0.0;
        }

        String stageBefore = local.succession().stage().name();
        double processed = DormantEvolution.step(local, context, plan, disturbanceEnergy,
            neighbourPropagulePressure);
        // Advance by exactly the processed interval. A deferred remainder remains visible as
        // (tick - environmentLastStepTick) and is drained by later invocations.
        local.setEnvironmentLastStepTick(plan.nextTick());
        // Emit a SUCCESSION_CHANGED event when the stage actually changed.
        String stageAfter = local.succession().stage().name();
        if (!stageBefore.equals(stageAfter)) {
            com.utdmod.api.UTDEventProvider.emit(
                com.utdmod.api.UTDEvent.successionChanged(
                    world.getRegistryKey().getValue().toString(),
                    tick, pos.x, pos.z, stageBefore, stageAfter));
        }
        return processed;
    }

    /** Package-private test/diagnostic view; does not create or refresh an entry. */
    static LocalEcologyState peekLocal(RegistryKey<World> world, ChunkPos pos) {
        return localEcologyByChunk.get(LocalKey.of(world, pos));
    }

    /** Number of retained local units (diagnostic / bound check). */
    static int localUnitCount() {
        return localEcologyByChunk.size();
    }

    /**
     * One local unit captured for persistence, addressed by world + chunk so it can be restored
     * independently of the region identity that happened to own the chunk at capture time.
     */
    public record LocalSnapshot(RegistryKey<World> world, int x, int z, LocalEcologyState state) {}

    /**
     * Snapshot every local unit for durable capture, in a deterministic order and bounded by
     * {@link #MAX_LOCAL_UNITS} so the persisted local layer cannot grow without bound.
     */
    public static List<LocalSnapshot> snapshotLocalForPersistence() {
        List<LocalKey> keys = new ArrayList<>(localEcologyByChunk.keySet());
        keys.sort((a, b) -> {
            int byWorld = a.world().getValue().toString().compareTo(b.world().getValue().toString());
            if (byWorld != 0) return byWorld;
            int byX = Integer.compare(a.x(), b.x());
            if (byX != 0) return byX;
            return Integer.compare(a.z(), b.z());
        });
        List<LocalSnapshot> snapshot = new ArrayList<>(Math.min(keys.size(), MAX_LOCAL_UNITS));
        boolean telem = SuccessionTelemetry.enabled();
        long captureTick = telem ? TensionServerTick.getTickCounter() : 0L;
        for (LocalKey key : keys) {
            if (snapshot.size() >= MAX_LOCAL_UNITS) {
                break;
            }
            LocalEcologyState state = localEcologyByChunk.get(key);
            if (state == null) continue;
            if (telem) {
                // S3-B observation (read-only): the persisted ecology state of this unit. This is a
                // state-layer snapshot: it records the local succession state only. It does NOT claim
                // terrain persistence — the persistence hook has no world handle, so the restoration
                // action, the block mutation and the resulting block are left explicitly unobserved
                // rather than inferred from the succession state (Req C). Terrain-block persistence is
                // observed separately, at the mutation and at a later re-observation of the position.
                SuccessionState succession = state.succession();
                SuccessionTelemetry.recordTerrainPersistenceCapture(captureTick, null,
                    key.world().getValue().toString(), key.x(), key.z(),
                    succession == null || succession.stage() == null ? null : succession.stage().name(),
                    succession == null ? null : succession.degradationProgress(),
                    succession == null ? null : succession.groundDisturbance(),
                    succession == null ? null : succession.vegetationCondition(),
                    state.environment() == null ? null : state.environment().isInitialized(),
                    succession == null ? null : succession.isRecovering());
            }
            snapshot.add(new LocalSnapshot(key.world(), key.x(), key.z(), state.copy()));
        }
        return snapshot;
    }

    /** Restore one persisted local unit. Used by {@code RegionManager} hydration on world load. */
    public static void restoreLocalFromPersistence(RegistryKey<World> world, int x, int z,
                                                   LocalEcologyState state) {
        if (world == null || state == null) {
            return;
        }
        LocalKey key = new LocalKey(world, x, z);
        localEcologyByChunk.put(key, state.copy());
        localLastSeenTick.put(key, TensionServerTick.getTickCounter());
    }

    /**
     * True when a local unit carries persistent autonomous ecology (an initialized AWE-1
     * environment). Such a unit is durable history: its transient cache entry may age out only under
     * the hard cap, never merely because its chunk stayed unloaded for the grace window.
     */
    static boolean isPersistentLocalUnit(LocalEcologyState state) {
        return state != null && state.environment().isInitialized();
    }

    /**
     * Evict local units whose chunk has not been owned by a live region for the retention window,
     * and enforce the hard cap.
     *
     * <p>AWE-6 retention policy:
     * <ul>
     *   <li><strong>Disposable transient state</strong> — an uninitialized unit (never seeded, no
     *       autonomous history) is evicted after the grace window.</li>
     *   <li><strong>Persistent autonomous state</strong> — an initialized unit is retained past the
     *       grace window so an unloaded chunk keeps its history and can catch up on reactivation.</li>
     *   <li><strong>Hard cap</strong> — if the store still exceeds {@link #MAX_LOCAL_UNITS},
     *       transient units are evicted first, then the oldest non-live persistent units in a
     *       deterministic order. Live units are never evicted.</li>
     * </ul>
     */
    static void pruneLocalCaches(Set<LocalKey> liveKeys, long tick) {
        for (LocalKey key : liveKeys) {
            localLastSeenTick.put(key, tick);
        }
        List<LocalKey> retired = new ArrayList<>();
        for (Map.Entry<LocalKey, Long> entry : localLastSeenTick.entrySet()) {
            LocalKey key = entry.getKey();
            if (liveKeys.contains(key)) continue;
            if (tick - entry.getValue() <= IDENTITY_CACHE_RETENTION_TICKS) continue;
            if (isPersistentLocalUnit(localEcologyByChunk.get(key))) continue;
            retired.add(key);
        }
        for (LocalKey key : retired) {
            localLastSeenTick.remove(key);
            localEcologyByChunk.remove(key);
            lastCatchUpTickByChunk.remove(key);
        }
        if (localEcologyByChunk.size() > MAX_LOCAL_UNITS) {
            // Deterministic eviction: transient (unseeded) units first, then oldest non-live
            // persistent units; never drop a live unit.
            List<LocalKey> removable = new ArrayList<>();
            for (LocalKey key : localEcologyByChunk.keySet()) {
                if (!liveKeys.contains(key)) removable.add(key);
            }
            removable.sort((a, b) -> {
                boolean persistentA = isPersistentLocalUnit(localEcologyByChunk.get(a));
                boolean persistentB = isPersistentLocalUnit(localEcologyByChunk.get(b));
                if (persistentA != persistentB) {
                    return persistentA ? 1 : -1;
                }
                long ta = localLastSeenTick.getOrDefault(a, 0L);
                long tb = localLastSeenTick.getOrDefault(b, 0L);
                int byTick = Long.compare(ta, tb);
                if (byTick != 0) return byTick;
                int byWorld = a.world().getValue().toString().compareTo(b.world().getValue().toString());
                if (byWorld != 0) return byWorld;
                int byX = Integer.compare(a.x(), b.x());
                if (byX != 0) return byX;
                return Integer.compare(a.z(), b.z());
            });
            for (LocalKey key : removable) {
                if (localEcologyByChunk.size() <= MAX_LOCAL_UNITS) break;
                localEcologyByChunk.remove(key);
                localLastSeenTick.remove(key);
                lastCatchUpTickByChunk.remove(key);
            }
        }
    }

    /**
     * Bounded severity/vegetation samples from the four cardinal neighbours of a chunk, used for
     * transition zones and neighbour influence. Only chunks owned by a live region in the same
     * world contribute: this respects world boundaries and region ownership, and a unit with no
     * owned neighbour simply gets no neighbour information.
     *
     * @return a two-element array: {@code [0]} = neighbour severities, {@code [1]} = neighbour
     *         vegetation conditions; both sized to the number of contributing neighbours
     */
    static double[][] neighbourSamples(ServerWorld world, ChunkPos chunkPos) {
        return neighbourSamples(world, chunkPos, null);
    }

    /**
     * AWE-4 snapshot variant. When {@code snapshot} is non-null, every neighbour value is read from
     * the pre-step snapshot captured before any local unit is advanced, so one unit's update cannot
     * leak into a later unit's influence calculation. A {@code null} snapshot preserves the
     * historical live-read behaviour for diagnostics and tests.
     *
     * <p>Boundary policy is unchanged from AWE-2.5: an unowned neighbour contributes nothing; an
     * owned neighbour with no local unit is treated as undisturbed vegetation (severity 0,
     * vegetation 1), which is the documented outer-edge convention and never invents a zero-litter
     * or zero-severity observation for a missing world location.
     */
    static double[][] neighbourSamples(ServerWorld world, ChunkPos chunkPos,
                                       Map<LocalKey, LocalEcologyState> snapshot) {
        double[] severities = new double[SpatialEcology.MAX_NEIGHBOURS];
        double[] vegetation = new double[SpatialEcology.MAX_NEIGHBOURS];
        int count = 0;
        for (int[] dir : CARDINAL_DIRECTIONS) {
            if (count >= SpatialEcology.MAX_NEIGHBOURS) break;
            ChunkPos neighbourPos = new ChunkPos(chunkPos.x + dir[0], chunkPos.z + dir[1]);
            if (RegionManager.getRegionForChunk(world, neighbourPos) == null) {
                continue; // unowned wilderness: no ecological influence, no invented data
            }
            LocalEcologyState neighbour = snapshot == null
                ? peekLocal(world.getRegistryKey(), neighbourPos)
                : snapshot.get(LocalKey.of(world.getRegistryKey(), neighbourPos));
            if (neighbour == null) {
                // Owned but never disturbed: it is undisturbed vegetation, not unknown. This is what
                // produces the outer edge of a transition zone.
                severities[count] = 0.0;
                vegetation[count] = 1.0;
            } else {
                severities[count] = SpatialEcology.severity(neighbour.succession());
                vegetation[count] = neighbour.succession().vegetationCondition();
            }
            count++;
        }
        return new double[][] {
            java.util.Arrays.copyOf(severities, count),
            java.util.Arrays.copyOf(vegetation, count)
        };
    }

    /**
     * AWE-4: bounded woody propagule pressure supplied by the owned cardinal neighbours, read from
     * the pre-step snapshot.
     *
     * <p>Only a neighbour with an actual, initialized ecological unit contributes a source. An
     * unowned, absent, uninitialized or unloaded neighbour supplies <em>no</em> propagules: the
     * transport layer must never fabricate a seed source from a missing state. This differs
     * deliberately from the severity/vegetation influence convention above, where an owned-but-empty
     * neighbour is the documented healthy default; that convention describes condition, while
     * propagule supply requires established woody cover.
     */
    static double neighbourPropagulePressure(ServerWorld world, ChunkPos chunkPos,
                                             Map<LocalKey, LocalEcologyState> snapshot) {
        if (world == null || chunkPos == null || snapshot == null) {
            return 0.0;
        }
        RegistryKey<World> worldKey = world.getRegistryKey();
        return propagulePressureFrom(world, chunkPos,
            neighbourPos -> snapshot.get(LocalKey.of(worldKey, neighbourPos)));
    }

    /**
     * AWE-5: the same bounded AWE-4 propagule pressure, read from the live local units instead of a
     * pre-step snapshot.
     *
     * <p>This is the read-only accessor the field actuator uses. It never creates a local unit: a
     * chunk with no recorded ecology supplies no source, and an uninitialised environment supplies
     * no source. It does not consume or advance any ecological state.
     */
    public static double localPropagulePressure(ServerWorld world, ChunkPos chunkPos) {
        if (world == null || chunkPos == null) {
            return 0.0;
        }
        RegistryKey<World> worldKey = world.getRegistryKey();
        return propagulePressureFrom(world, chunkPos,
            neighbourPos -> peekLocal(worldKey, neighbourPos));
    }

    private static double propagulePressureFrom(ServerWorld world, ChunkPos chunkPos,
                                                Function<ChunkPos, LocalEcologyState> lookup) {
        double[] sources = new double[SpatialEcology.MAX_NEIGHBOURS];
        int count = 0;
        for (int[] dir : CARDINAL_DIRECTIONS) {
            if (count >= SpatialEcology.MAX_NEIGHBOURS) break;
            ChunkPos neighbourPos = new ChunkPos(chunkPos.x + dir[0], chunkPos.z + dir[1]);
            if (RegionManager.getRegionForChunk(world, neighbourPos) == null) {
                continue;
            }
            LocalEcologyState neighbour = lookup.apply(neighbourPos);
            if (neighbour == null || !neighbour.environment().isInitialized()) {
                continue;
            }
            sources[count++] = SpatialEcologyTransport.propaguleSource(neighbour.environment());
        }
        if (count == 0) {
            return 0.0;
        }
        return SpatialEcologyTransport.propagulePressure(
            java.util.Arrays.copyOf(sources, count));
    }

    /**
     * AWE-5: immutable read-only view of the local ecological unit that drives visible
     * establishment. Returns {@code null} when the chunk has no recorded unit; the caller must not
     * create one merely to ask this question. All values are copies, so the snapshot cannot be
     * used to mutate ecological state.
     */
    public static LocalEcologySnapshot localEcologySnapshot(ServerWorld world, ChunkPos pos) {
        if (world == null || pos == null) {
            return null;
        }
        LocalEcologyState local = peekLocal(world.getRegistryKey(), pos);
        if (local == null) {
            return null;
        }
        SuccessionState succession = local.succession();
        com.utdmod.environment.EnvironmentalState environment = local.environment();
        double woody = environment.isInitialized()
            ? Math.min(1.0, environment.shrub() + environment.tree()) : 0.0;
        return new LocalEcologySnapshot(
            succession.stage().name(),
            succession.stage().index(),
            succession.isMature(),
            succession.isRecovering(),
            succession.vegetationCondition(),
            succession.regenerationPotential(),
            succession.soilMaturity(),
            succession.groundDisturbance(),
            local.localDisturbance(),
            environment.litter(),
            environment.totalCover(),
            woody);
    }

    /**
     * Phase F: a targeted, defensive copy of the full local ecological unit for the read-only state
     * provider. Returns {@code null} when the chunk has no recorded unit; the caller must not create
     * one merely to ask this question. Unlike {@link #localEcologySnapshot}, this exposes the whole
     * {@link LocalEcologyState} (all succession and environmental fields), and the copy cannot be
     * used to mutate ecological state.
     */
    public static LocalEcologyState localEcologyStateFor(ServerWorld world, ChunkPos pos) {
        if (world == null || pos == null) {
            return null;
        }
        LocalEcologyState local = peekLocal(world.getRegistryKey(), pos);
        return local == null ? null : local.copy();
    }

    /** Immutable actuator-facing view of one local ecological unit. */
    public record LocalEcologySnapshot(
        String stage,
        int stageIndex,
        boolean mature,
        boolean recovering,
        double vegetationCondition,
        double regenerationPotential,
        double soilMaturity,
        double groundDisturbance,
        double localDisturbance,
        double litter,
        double totalCover,
        double woodyCover) {}

    /**
     * Capture the participating units and their owned cardinal neighbours <em>before</em> any local
     * step. The snapshot is the only input to cross-chunk influence and to the litter-flux
     * calculation, which is what makes the step independent of chunk processing order.
     */
    static Map<LocalKey, LocalEcologyState> captureSpatialSnapshot(
            ServerWorld world, List<ChunkPos> activeChunks) {
        Map<LocalKey, LocalEcologyState> snapshot = new HashMap<>();
        RegistryKey<World> worldKey = world.getRegistryKey();
        for (ChunkPos chunkPos : activeChunks) {
            LocalEcologyState state = peekLocal(worldKey, chunkPos);
            if (state != null) {
                snapshot.put(LocalKey.of(worldKey, chunkPos), state.copy());
            }
        }
        for (ChunkPos chunkPos : activeChunks) {
            for (int[] dir : CARDINAL_DIRECTIONS) {
                ChunkPos neighbourPos = new ChunkPos(chunkPos.x + dir[0], chunkPos.z + dir[1]);
                LocalKey key = LocalKey.of(worldKey, neighbourPos);
                if (snapshot.containsKey(key)) {
                    continue;
                }
                if (RegionManager.getRegionForChunk(world, neighbourPos) == null) {
                    continue; // unowned: no snapshot, no influence, no transport
                }
                if (!world.isChunkLoaded(neighbourPos.x, neighbourPos.z)) {
                    continue; // unloaded: retained state may exist, but AWE-4 never mutates it
                }
                LocalEcologyState neighbour = peekLocal(worldKey, neighbourPos);
                if (neighbour != null) {
                    snapshot.put(key, neighbour.copy());
                }
            }
        }
        return snapshot;
    }

    /**
     * Plan one conservative exchange per unordered adjacent pair where at least one endpoint
     * actually stepped this region step. Both endpoints must be owned, loaded, initialized and have
     * a positive elapsed interval; otherwise there is no defensible flux and the pair is skipped.
     * The plan is canonicalised by coordinate order and sorted, so it is independent of the order
     * in which the selected chunks were visited.
     */
    static List<LitterExchange> planLitterExchanges(
            ServerWorld world, List<ChunkPos> steppedChunks,
            Map<LocalKey, LocalEcologyState> snapshot, long tick) {
        List<LitterExchange> plan = new ArrayList<>();
        if (steppedChunks.isEmpty()) {
            return plan;
        }
        Set<String> seen = new HashSet<>();
        RegistryKey<World> worldKey = world.getRegistryKey();
        for (ChunkPos aPos : steppedChunks) {
            LocalKey aKey = LocalKey.of(worldKey, aPos);
            LocalEcologyState a = snapshot.get(aKey);
            if (a == null || !a.environment().isInitialized()) {
                continue;
            }
            double dtA = exchangeElapsed(a, tick);
            if (dtA <= 0.0) {
                continue;
            }
            for (int[] dir : CARDINAL_DIRECTIONS) {
                ChunkPos bPos = new ChunkPos(aPos.x + dir[0], aPos.z + dir[1]);
                if (!world.isChunkLoaded(bPos.x, bPos.z)) {
                    continue; // never exchange with an unloaded neighbour
                }
                if (RegionManager.getRegionForChunk(world, bPos) == null) {
                    continue; // unowned wilderness is not a transport partner
                }
                LocalKey bKey = LocalKey.of(worldKey, bPos);
                LocalEcologyState b = snapshot.get(bKey);
                if (b == null || !b.environment().isInitialized()) {
                    continue;
                }
                double dtB = exchangeElapsed(b, tick);
                if (dtB <= 0.0) {
                    continue;
                }
                boolean aFirst = compareKeys(aKey, bKey) <= 0;
                LocalKey first = aFirst ? aKey : bKey;
                LocalKey second = aFirst ? bKey : aKey;
                String pair = pairKey(first, second);
                if (!seen.add(pair)) {
                    continue; // both endpoints stepped: the pair is exchanged exactly once
                }
                double dt = Math.min(dtA, dtB);
                double deltaIntoA = SpatialEcologyTransport.litterFluxIntoI(
                    a.environment().litter(), b.environment().litter(), dt);
                if (deltaIntoA == 0.0) {
                    continue;
                }
                plan.add(new LitterExchange(first, second, aFirst ? deltaIntoA : -deltaIntoA));
            }
        }
        plan.sort((x, y) -> {
            int byFirst = compareKeys(x.a(), y.a());
            return byFirst != 0 ? byFirst : compareKeys(x.b(), y.b());
        });
        return plan;
    }

    /** Commit every planned exchange exactly once. The plan contains unique unordered pairs. */
    static void commitLitterExchanges(List<LitterExchange> plan) {
        for (LitterExchange exchange : plan) {
            LocalEcologyState a = localEcologyByChunk.get(exchange.a());
            LocalEcologyState b = localEcologyByChunk.get(exchange.b());
            if (a == null || b == null) {
                continue; // state evicted between planning and commit: no exchange
            }
            if (!a.environment().isInitialized() || !b.environment().isInitialized()) {
                continue;
            }
            double applied = SpatialEcologyTransport.applyLitterExchange(
                a.environment(), b.environment(), exchange.deltaIntoA());
            spatialExchangePairs++;
            if (applied != 0.0) {
                spatialExchangeEvents++;
                spatialLitterMoved += Math.abs(applied);
            }
        }
    }

    /**
     * Elapsed interval available to a transport endpoint, from its snapshot. A unit that has never
     * stepped has no defensible baseline and therefore cannot exchange; this also prevents a
     * freshly seeded chunk from acquiring litter before any local process has run.
     */
    private static double exchangeElapsed(LocalEcologyState state, long tick) {
        if (state == null || !state.environment().isInitialized()) {
            return 0.0;
        }
        return EnvironmentalScheduler.elapsedSeconds(state.environmentLastStepTick(), tick);
    }

    private static int compareKeys(LocalKey a, LocalKey b) {
        int byX = Integer.compare(a.x(), b.x());
        if (byX != 0) return byX;
        return Integer.compare(a.z(), b.z());
    }

    private static String pairKey(LocalKey a, LocalKey b) {
        return a.x() + ":" + a.z() + "|" + b.x() + ":" + b.z();
    }


    /** Package-private test/diagnostic view; does not create or refresh an entry. */
    static RegionHistory peekHistory(int identityId) {
        return historyByRegion.get(identityId);
    }

    /** Get (creating a healthy default if absent) the succession state for an identity. */
    static SuccessionState getOrCreateSuccession(int identityId) {
        return successionByRegion.computeIfAbsent(identityId, ignored -> new SuccessionState());
    }

    /** Package-private test/diagnostic view; does not create an entry. */
    static SuccessionState peekSuccession(int identityId) {
        return successionByRegion.get(identityId);
    }

    /**
     * Flatten a {@link RegionHistory} into its six counters in the fixed order used by
     * {@link DisturbanceInterpreter}: {treesCut, blocksMined, firesStarted, structuresBuilt,
     * animalsKilled, cropsHarvested}. Age is deliberately excluded — it is not a disturbance.
     */
    static int[] countSnapshot(RegionHistory history) {
        if (history == null) {
            return new int[6];
        }
        return new int[] {
            history.getTreesCut(),
            history.getBlocksMined(),
            history.getFiresStarted(),
            history.getStructuresBuilt(),
            history.getAnimalsKilled(),
            history.getCropsHarvested()
        };
    }

    /**
     * Interpret the counter <em>increment</em> since the previous region step into a per-type
     * disturbance breakdown. This is the manager's seam onto the canonical
     * {@link DisturbanceInterpreter}; the interpretation itself is owned there so the succession
     * step and the type-specific responses share one definition of "how much disturbance is one
     * felled tree / one fire / one mined block".
     *
     * @param previous counters observed at the previous step, or {@code null} for the first
     *                 observation (which yields no disturbance, not the lifetime total)
     * @param current  counters observed now
     */
    static DisturbanceInterpreter.Breakdown disturbanceBreakdown(int[] previous, int[] current) {
        return DisturbanceInterpreter.interpret(previous, current);
    }

    /**
     * Normalized recovery support in {@code [0, 1]}. Zero until the region has sustained
     * {@link #RECOVERY_MIN_LOW_TENSION_TICKS} consecutive low-tension steps, then scales down as
     * substrate tension rises toward the strained threshold. Ties succession recovery to the same
     * substrate causality that already gates {@link EcologyPolicy#RECOVERY}.
     */
    static double recoverySupport(RegionalSubstrateState substrate, long lowTensionTicks) {
        if (substrate == null || lowTensionTicks < RECOVERY_MIN_LOW_TENSION_TICKS) {
            return 0.0;
        }
        double normalized = substrate.meanTension() / TensionThresholds.CHUNK_STRAINED_THRESHOLD;
        return SuccessionModel.clamp(1.0 - normalized, 0.0, 1.0);
    }

    /**
     * Advance the per-region stress counter by one region step. Package-private so the stress
     * evolution rule can be tested without a live server.
     *
     * <p>Recovery drains the counter. Otherwise the broad region state drives it, saturating at
     * {@link #MAX_STRESS}. The caller invokes this exactly once per {@link #REGION_STEP}, never per
     * surface column — the per-column accumulation was the S3-B latch.
     */
    static int nextStress(RegionState state, boolean recoveryPolicy, int currentStress) {
        int stress = Math.max(0, Math.min(MAX_STRESS, currentStress));
        if (recoveryPolicy) {
            return Math.max(0, stress - 1);
        }
        if (state == RegionState.STRAINED) {
            return Math.min(MAX_STRESS, stress + 1);
        }
        if (state == RegionState.FRACTURED) {
            return Math.min(MAX_STRESS, stress + 2);
        }
        if (state == RegionState.ANCIENT) {
            return Math.min(MAX_STRESS, stress + 1);
        }
        if (state == RegionState.GROWING || state == RegionState.DORMANT) {
            return Math.max(0, stress - 1);
        }
        return stress;
    }

    /**
     * Evicts transient per-identity caches for identities that have not been live for the
     * retention window. Live identities are always retained. This never touches durable data
     * because RegionHistory is currently in-memory only (see PHASE7_REMAINING_CAPABILITY_GAPS).
     */
    static void pruneRetiredIdentityCaches(Set<Integer> liveIdentities, long tick) {
        for (Integer identity : liveIdentities) {
            lastSeenTickByIdentity.put(identity, tick);
        }
        List<Integer> retired = new ArrayList<>();
        for (Map.Entry<Integer, Long> entry : lastSeenTickByIdentity.entrySet()) {
            int identity = entry.getKey();
            if (liveIdentities.contains(identity)) continue;
            if (tick - entry.getValue() <= IDENTITY_CACHE_RETENTION_TICKS) continue;
            retired.add(identity);
        }
        for (int identity : retired) {
            lastSeenTickByIdentity.remove(identity);
            stressByRegion.remove(identity);
            historyByRegion.remove(identity);
            previousStateByRegion.remove(identity);
            lowTensionTicksByRegion.remove(identity);
            successionByRegion.remove(identity);
            lastCountersByRegion.remove(identity);
            lastBreakdownByRegion.remove(identity);
            lastDisturbanceByRegion.remove(identity);
            lastDominantByRegion.remove(identity);
            selectionCursorByRegion.remove(identity);
        }
    }

    private static void onEndServerTick(MinecraftServer server) {
        long tick = TensionServerTick.getTickCounter();
        if (tick % REGION_STEP != 0) {
            return;
        }
        regionSteps++;

        List<Region> regions = RegionManager.getRegions();
        if (regions.isEmpty()) {
            return;
        }

        int index = (int) (tick / REGION_STEP % Math.max(1, regions.size()));
        Region region = regions.get(index);
        if (region == null) {
            return;
        }

        ServerWorld world = server.getWorld(region.getWorldKey());
        if (world == null) {
            return;
        }
        // AWE-6: the local ecology clock is persisted Minecraft world simulation time, not the
        // session-scoped server tick counter. World time survives a server restart, so a local unit
        // that was unloaded in a previous session still has a meaningful interval on reactivation.
        long simulationTick = world.getTime();
        regionsProcessed++;
        lastProcessedTick = tick;
        lastProcessedIdentity = region.getIdentityId();

        int decorationsApplied = 0;
        int recoveriesApplied = 0;
        RegionState previousState = previousStateByRegion.get(region.getIdentityId());
        int currentStress = stressByRegion.getOrDefault(region.getIdentityId(), 0);
        boolean coolingTransition = false;
        boolean recoveringTransition = false;
        boolean healedTransition = false;
        boolean recoveryPolicyApplied = false;

        // Substrate-derived regional state — the causal link from substrate to ecology.
        RegionalSubstrateState substrateState = RegionalSubstrateState.from(region);

        // Track sustained low substrate pressure for recovery causality.
        // Recovery requires declining substrate pressure, not just a stress counter reaching zero.
        long lowTensionTicks = lowTensionTicksByRegion.getOrDefault(region.getIdentityId(), 0L);
        if (substrateState.meanTension() < TensionThresholds.CHUNK_STRAINED_THRESHOLD) {
            lowTensionTicks++;
        } else {
            lowTensionTicks = 0;
        }
        lowTensionTicksByRegion.put(region.getIdentityId(), lowTensionTicks);

        // --- Progressive succession step: exactly one model step per region per REGION_STEP ---
        // Disturbance is the increment of the six history counters since the previous step, so a
        // region that has been left alone delivers zero energy and can begin recovering.
        RegionHistory successionHistory = getOrCreateHistory(region.getIdentityId(), tick);
        if (successionHistory.getAge() < region.getAge()) {
            successionHistory.setAge(region.getAge());
        }
        SuccessionState succession = getOrCreateSuccession(region.getIdentityId());
        // S3-B observation: the shared opt-in telemetry gate is resolved once per region step. When
        // false, none of the instrumentation below performs an extra read or allocates anything.
        boolean telem = SuccessionTelemetry.enabled();
        String telemDimension = telem ? region.getWorldKey().getValue().toString() : null;
        if (telem) {
            SemanticTelemetry.openSessionIfPersisting();
        }
        int[] currentCounters = countSnapshot(successionHistory);
        int[] previousCounters = lastCountersByRegion.put(region.getIdentityId(), currentCounters);
        DisturbanceInterpreter.Breakdown breakdown = disturbanceBreakdown(previousCounters, currentCounters);
        double disturbance = DisturbanceInterpreter.clamp(
            breakdown.total(), 0.0, DisturbanceInterpreter.MAX_PER_STEP);
        double recoverySupport = recoverySupport(substrateState, lowTensionTicks);
        SuccessionTelemetry.StateView regionPre = telem ? SuccessionTelemetry.StateView.of(succession) : null;
        SuccessionModel.Transition regionBranch = SuccessionModel.update(
            succession, disturbance, recoverySupport, tick);
        regionalSuccessionUpdates++;
        if (telem) {
            SuccessionTelemetry.recordSuccessionTransition(tick, "region", telemDimension,
                region.getIdentityId(), null, null, regionBranch, disturbance, recoverySupport,
                regionPre, SuccessionTelemetry.StateView.of(succession));
        }
        lastBreakdownByRegion.put(region.getIdentityId(), breakdown);
        lastDisturbanceByRegion.put(region.getIdentityId(), disturbance);
        lastDominantByRegion.put(region.getIdentityId(), breakdown.dominant());
        SurfaceTreatment treatment = treatmentFor(breakdown.dominant());

        long visualSeed = world.getSeed();
        List<ChunkPos> selectedChunks = selectChunks(region, CHUNKS_PER_REGION,
            VisualPattern.stepSeed(visualSeed, region.getIdentityId(), tick / REGION_STEP));

        // Req D: the scheduler decision boundary. The candidate set is the region membership and the
        // budget is CHUNKS_PER_REGION; both are observed only. Cadence, ranking, budget and ordering
        // are unchanged.
        int candidateCount = telem ? region.getChunkCount() : 0;
        int selectedCount = telem ? selectedChunks.size() : 0;

        // AWE-4: create/initialize every participant first, then freeze a pre-step snapshot. No
        // local unit is advanced until the snapshot exists, so chunk processing order cannot change
        // what any unit sees. Unloaded chunks are skipped, never force-loaded.
        List<ChunkPos> activeChunks = new ArrayList<>(selectedChunks.size());
        int queuePosition = 0;
        for (ChunkPos chunkPos : selectedChunks) {
            boolean chunkLoaded = world.isChunkLoaded(chunkPos.x, chunkPos.z);
            if (telem) {
                SuccessionTelemetry.recordSchedulerSelection(tick, region.getIdentityId(),
                    telemDimension, chunkPos.x, chunkPos.z, queuePosition, Boolean.TRUE,
                    chunkLoaded, !chunkLoaded, chunkLoaded ? null : "chunk_not_loaded",
                    chunkLoaded ? SuccessionTelemetry.SELECTION_SELECTED_EXECUTED
                                : SuccessionTelemetry.SELECTION_SELECTED_SKIPPED,
                    candidateCount, selectedCount);
            }
            queuePosition++;
            if (!chunkLoaded) {
                continue;
            }
            LocalEcologyState local = getOrCreateLocal(region.getWorldKey(), chunkPos, tick);
            initializeLocalEnvironment(world, chunkPos, local);
            activeChunks.add(chunkPos);
        }
        // Req D negative coverage: members of the candidate set that this step's budget did not
        // select. Emitted at the selection boundary itself, so a chunk is never inferred to be
        // selected from a later state record. (Members of no processed region cannot be enumerated
        // here; a queried target absent from every record of a step is classified
        // NOT_IN_CANDIDATE_SET by the offline analysis, never guessed.)
        if (telem) {
            Set<ChunkPos> selectedSet = new HashSet<>(selectedChunks);
            for (ChunkPos member : region.getChunks()) {
                if (member == null || selectedSet.contains(member)) {
                    continue;
                }
                SuccessionTelemetry.recordSchedulerSelection(tick, region.getIdentityId(),
                    telemDimension, member.x, member.z, null, Boolean.FALSE,
                    false, false, "not_selected_this_step_region_budget",
                    SuccessionTelemetry.SELECTION_NOT_SELECTED, candidateCount, selectedCount);
            }
        }
        Map<LocalKey, LocalEcologyState> spatialSnapshot =
            captureSpatialSnapshot(world, activeChunks);
        List<ChunkPos> steppedChunks = new ArrayList<>(activeChunks.size());

        for (ChunkPos chunkPos : activeChunks) {
            // Chunk-local ecological unit: the disturbance, stage and treatment driving this chunk's
            // mutation are local (plus bounded neighbour influence), so a disturbed patch cannot
            // strip vegetation from unrelated parts of the region (spec PART IV C5, C2).
            LocalEcologyState local = getOrCreateLocal(region.getWorldKey(), chunkPos, tick);
            double[][] neighbours = neighbourSamples(world, chunkPos, spatialSnapshot);
            double propagulePressure = neighbourPropagulePressure(world, chunkPos, spatialSnapshot);
            if (propagulePressure > 0.0) {
                spatialPropaguleSteps++;
            }
            // Bounded neighbour disturbance pressure, gated by the spread-into-undisturbed
            // transition-zone rule (owner-authorized S3-B uniform-recovery correction): neighbour
            // pressure may degrade only an undisturbed unit that is strictly healthier than its
            // neighbourhood. Already-degraded / recovering units (including a uniform clearing and
            // a unit that has begun to heal inside one) receive 0 neighbour pressure, so endogenous
            // recovery is not ping-ponged by the contrast its own progress creates. Only the
            // neighbour term is gated here; fresh own disturbance still degrades, and recovery
            // still requires positive recovery support through SuccessionModel.update.
            double neighbourPressure = SpatialEcology.neighbourDisturbance(neighbours[0], NEIGHBOUR_WEIGHT);
            Double neighbourMean = SpatialEcology.boundedMean(neighbours[0]);
            double gatedPressure = neighbourMean == null
                ? neighbourPressure
                : SuccessionModel.transitionZoneNeighbourPressure(
                    SpatialEcology.severity(local.succession()), neighbourMean, neighbourPressure);
            // Active disturbance only: the energy observed since the previous local step, plus the
            // gated neighbour spread. The decaying historical memory (local.localDisturbance()) is
            // deliberately excluded, so a disturbance that has stopped can no longer hold the unit
            // degraded through its own residual memory. The memory is still decayed below and kept
            // for treatment selection and observability.
            //
            // S3-B observation (read-only): capture the pre-update values the ladder is about to
            // consume BEFORE the accumulator is consumed and the state is mutated. Nothing here
            // mutates state or consumes an accumulator; when telem is false none of these reads run.
            Double ownSeverityForLog = null;
            Double decayingMemoryForLog = null;
            SuccessionTelemetry.StateView preView = null;
            if (telem) {
                ownSeverityForLog = neighbourMean == null
                    ? null : SpatialEcology.severity(local.succession());
                decayingMemoryForLog = local.localDisturbance();
                preView = SuccessionTelemetry.StateView.of(local.succession());
            }
            double freshDisturbance = local.consumeFreshDisturbance();
            double activeDisturbance = freshDisturbance + gatedPressure;
            double neighbourRecovery = SpatialEcology.neighbourRecoverySupport(neighbours[1], NEIGHBOUR_WEIGHT);
            double localRecovery = DisturbanceInterpreter.clamp(
                recoverySupport + neighbourRecovery,
                0.0, 1.0);
            SuccessionModel.Transition branch = SuccessionModel.update(local.succession(),
                activeDisturbance, localRecovery, simulationTick);
            localSuccessionUpdates++;
            if (telem) {
                Integer regionIdForLog = region.getIdentityId();
                SuccessionTelemetry.recordDisturbanceDecomposition(tick, telemDimension, regionIdForLog,
                    chunkPos.x, chunkPos.z, freshDisturbance, decayingMemoryForLog,
                    neighbourPressure, gatedPressure, activeDisturbance, null, null,
                    ownSeverityForLog, neighbourMean, gatedPressure > 0.0);
                SuccessionTelemetry.recordRecoverySupport(tick, telemDimension, regionIdForLog,
                    chunkPos.x, chunkPos.z,
                    substrateState == null ? null : substrateState.meanTension(),
                    lowTensionTicks, RECOVERY_MIN_LOW_TENSION_TICKS,
                    recoverySupport, neighbourRecovery, localRecovery,
                    preView == null ? null : preView.regenerationPotential(),
                    TensionThresholds.CHUNK_STRAINED_THRESHOLD);
                SuccessionTelemetry.recordSuccessionTransition(tick, "local", telemDimension, regionIdForLog,
                    chunkPos.x, chunkPos.z, branch, activeDisturbance, localRecovery,
                    preView, SuccessionTelemetry.StateView.of(local.succession()));
            }
            local.decayDisturbance(LOCAL_DISTURBANCE_DECAY);
            local.setLastUpdateTick(simulationTick);
            // AWE-2 + AWE-2.5: bounded environmental process step, then ecological succession on
            // the same context and interval. This is the only production call site; it consumes the
            // AWE-1 seed, never reseeds and never force-loads. AWE-4 supplies only the bounded
            // neighbour propagule pressure. AWE-6 extends the interval handling with bounded
            // dormant catch-up. The disturbance pulse is the same active energy applied to the
            // ladder, so a stopped disturbance leaves neither a ladder hold nor a repeated cover
            // pulse behind.
            double steppedSeconds = stepLocalEcology(world, chunkPos, local, simulationTick,
                activeDisturbance, propagulePressure);
            if (steppedSeconds > 0.0) {
                steppedChunks.add(chunkPos);
            }
            SuccessionModel.Stage effectiveStage = SpatialEcology.effectiveStage(
                local.succession(), neighbours[0], NEIGHBOUR_WEIGHT);
            SurfaceTreatment localTreatment = local.dominantType() == null
                ? treatment : treatmentFor(local.dominantType());

            for (int i = 0; i < BLOCKS_PER_CHUNK; i++) {
                BlockPos surfacePos = findSurfacePos(world, chunkPos, i, tick);
                if (surfacePos == null) {
                    // Req B: this local update happened, but no eligible surface column was resolved,
                    // so the ground-restoration branch was never reached. Record the exact
                    // source-level reason instead of dropping the opportunity silently.
                    if (telem) {
                        SuccessionTelemetry.GroundTrace noSurface = SuccessionTelemetry.groundTraceOrNull();
                        if (noSurface != null) {
                            noSurface.branch = "no_surface";
                            noSurface.evaluated = false;
                            noSurface.notEvaluatedReason = "no_eligible_surface_column";
                            SuccessionTelemetry.recordGroundRestoration(tick, telemDimension,
                                region.getIdentityId(), chunkPos.x, chunkPos.z,
                                null, null, null, noSurface);
                        }
                    }
                    continue;
                }
                // Req C: before this visit can re-mutate the column, re-observe the block the last
                // accepted ground mutation left here. This establishes same-session persistence
                // across updates (in-memory only; disk save/reload is never claimed).
                if (telem) {
                    SuccessionTelemetry.observeTerrainAfterMutation(
                        surfacePos.getX(), surfacePos.getY(), surfacePos.getZ(), tick,
                        region.getIdentityId(), telemDimension, blockId(world, surfacePos));
                }
                RegionState state = region.getState();
                RegionHistory history = getOrCreateHistory(region.getIdentityId(), tick);
                if (history.getAge() < region.getAge()) {
                    history.setAge(region.getAge());
                }
                history.advanceAge();

                EcologyPolicy policy = selectPolicy(state, history, substrateState, currentStress, lowTensionTicks);
                visualColumns++;
                long visualStart = System.nanoTime();
                int applied = applySuccessionAction(world, surfacePos, policy, local.succession(),
                    effectiveStage, history, localTreatment, visualSeed, tick,
                    telem ? region.getIdentityId() : null, telemDimension);
                long visualElapsed = System.nanoTime() - visualStart;
                visualNanosTotal += visualElapsed;
                if (visualElapsed > visualNanosMax) {
                    visualNanosMax = visualElapsed;
                }
                blocksApplied += Math.max(0, applied);
                if (policy == EcologyPolicy.RECOVERY) {
                    recoveriesApplied += applied;
                    recoveryPolicyApplied = true;
                    recoveringTransition = true;
                } else {
                    decorationsApplied += applied;
                }
            }
        }

        // Stress evolves at most once per region step, not once per surface column. The old
        // per-column increment reached MAX_STRESS within a couple of steps after degradation
        // began, which then made recovery eligibility (currentStress < 4) unreachable. One step
        // of accumulation per REGION_STEP keeps the same qualitative pressure without the latch.
        currentStress = nextStress(region.getState(), recoveryPolicyApplied, currentStress);

        // AWE-4: commit conservative litter exchange only after every local unit has advanced.
        // Fluxes were computed from the pre-step snapshot; every unordered pair is applied once.
        commitLitterExchanges(planLitterExchanges(world, steppedChunks, spatialSnapshot,
            simulationTick));

        RegionState state = region.getState();
        if (previousState != null && !previousState.equals(state)) {
            if (previousState == RegionState.STRAINED && state == RegionState.GROWING) {
                coolingTransition = true;
            } else if (previousState != RegionState.DORMANT && state == RegionState.DORMANT && currentStress <= 0) {
                healedTransition = true;
            }
        }
        if (coolingTransition) {
            DiagnosticLogs.regionCooling(region.getIdentityId(), state, region.getAverageTension(), region.getMaturity(), currentStress);
        } else if (recoveringTransition && recoveriesApplied > 0) {
            DiagnosticLogs.regionRecovering(region.getIdentityId(), state, region.getAverageTension(), region.getMaturity(), currentStress);
        } else if (healedTransition) {
            DiagnosticLogs.regionRehealed(region.getIdentityId(), state, region.getAverageTension(), region.getMaturity(), currentStress);
        }

        stressByRegion.put(region.getIdentityId(), Math.max(0, currentStress));
        previousStateByRegion.put(region.getIdentityId(), state);

        if (tick % 1200 == 0) {
            // Observational runtime heartbeat. Never read by a decision path. It exists so a
            // headless gameplay run can prove the succession tick is live from its own log.
            com.utdmod.UTDMod.LOGGER.info(
                "[ECOLOGY-RUNTIME] registered={} regionSteps={} regionsProcessed={}"
                    + " regionalUpdates={} localUpdates={} blocksApplied={} regions={}"
                    + " identity={} state={} stage={} T={} breakdown={}",
                registered, regionSteps, regionsProcessed, regionalSuccessionUpdates,
                localSuccessionUpdates, blocksApplied, RegionManager.getRegions().size(),
                region.getIdentityId(), state, succession.stage(), region.getAverageTension(),
                lastBreakdownByRegion.getOrDefault(region.getIdentityId(),
                    DisturbanceInterpreter.Breakdown.NONE));
        }

        if (tick % 200 == 0) {
            DiagnosticLogs.ecologySummary(
                region.getIdentityId(),
                state,
                region.getAverageTension(),
                region.getMaturity(),
                coolingTransition ? "Cooling" : (recoveriesApplied > 0 ? "Recovering" : "Steady"),
                currentStress,
                decorationsApplied,
                recoveriesApplied,
                region.getStormChunks() > 0
            );

            // Separate cache lifecycle from persistent history. Live identities and local units are
            // always kept; identities/chunks absent for the retention window are evicted from the
            // transient maps, so neither layer can grow without bound.
            Set<Integer> liveIdentities = new HashSet<>();
            Set<LocalKey> liveChunks = new HashSet<>();
            for (Region liveRegion : RegionManager.getRegions()) {
                liveIdentities.add(liveRegion.getIdentityId());
                for (ChunkPos chunk : liveRegion.getChunks()) {
                    liveChunks.add(LocalKey.of(liveRegion.getWorldKey(), chunk));
                }
            }
            pruneRetiredIdentityCaches(liveIdentities, tick);
            pruneLocalCaches(liveChunks, tick);
        }
    }

    /**
     * Select up to {@code limit} member chunks for this region step.
     *
     * <p>Small regions (membership at or below the budget) keep the old "return all" behaviour.
     * Larger regions use a persistent per-identity cursor over a shuffled cycle: normal calls are
     * O(limit), and only a cycle rollover or a membership change rebuilds the permutation. The
     * cycle permutation is generated by the exact old Fisher–Yates sequence for the cycle seed, so
     * the first selection of each cycle is equivalent to the old {@code selectChunks} result for
     * that seed. See {@link RegionSelectionCursor} for the full contract.
     */
    static List<ChunkPos> selectChunks(Region region, int limit, long seed) {
        int memberCount = region.getChunkCount();
        if (memberCount <= limit) {
            return new ArrayList<>(region.getChunks());
        }
        if (limit <= 0) {
            return new ArrayList<>();
        }

        int identity = region.getIdentityId();
        RegionSelectionCursor cursor = selectionCursorByRegion.get(identity);
        if (cursor == null || !cursor.isValidFor(region)) {
            cursor = RegionSelectionCursor.fresh(
                region.getChunks(), region.getMembershipFingerprint(), seed);
            selectionCursorByRegion.put(identity, cursor);
            selectionCursorsBuilt++;
        }

        int previousCycles = cursor.cyclesCompleted();
        List<ChunkPos> selected = cursor.next(limit, seed, region.getChunks());
        selectionCalls++;
        selectionCycleRollovers += cursor.cyclesCompleted() - previousCycles;
        return selected;
    }

    /**
     * Resolve a deterministic, ecologically eligible ground column inside a chunk.
     *
     * <p>The column is chosen from stable world coordinates plus the chunk/sample/tick salt, not
     * from {@code world.random}. The choice therefore decides only <em>when</em> a column is
     * visited; the visual outcome at that column is decided by {@link VisualPattern} from the
     * coordinate and the persistent ecological state, which is what makes the result stable across
     * reload. Up to {@link #VISUAL_SAMPLE_ATTEMPTS} columns are tried so an ineligible column
     * (trunk, protected surface, unloaded height) does not consume the whole per-step budget.
     */
    private static BlockPos findSurfacePos(ServerWorld world, ChunkPos chunkPos, int sampleIndex,
                                           long tick) {
        int baseX = chunkPos.getStartX();
        int baseZ = chunkPos.getStartZ();
        for (int attempt = 0; attempt < VISUAL_SAMPLE_ATTEMPTS; attempt++) {
            long salt = 0x5EEDL
                ^ (tick * 0x9E3779B97F4A7C15L)
                ^ (sampleIndex * 0x2545F4914F6CDD1DL)
                ^ (attempt * 0xD6E8FEB86659FD93L);
            long h = VisualPattern.hash(world.getSeed(), chunkPos.x, sampleIndex, chunkPos.z, salt);
            int x = baseX + (int) Math.floorMod(h, 16L);
            int z = baseZ + (int) Math.floorMod(h >>> 8, 16L);
            int y = world.getTopY();
            BlockPos resolved = null;
            while (y >= world.getBottomY()) {
                BlockPos candidate = new BlockPos(x, y, z);
                BlockState state = world.getBlockState(candidate);
                // Skip air and decorative cover (ground vegetation, flowers, leaves, snow): cover is
                // not the ground and would otherwise hide every vegetated column from succession.
                if (state.isAir() || SpatialBehaviorHelper.isDecorativeCover(state)) {
                    y--;
                    continue;
                }
                // Terrain safety: only return positions where the surface block is
                // natural terrain eligible for ecological mutation. This prevents
                // mutating player-placed blocks, containers, functional blocks, etc.
                if (isEcologyEligibleSurface(state.getBlock())) {
                    resolved = candidate;
                }
                break;
            }
            if (resolved != null) {
                return resolved;
            }
        }
        return null;
    }

    /**
     * Terrain safety check for ecological mutations. Only natural surface blocks
     * are eligible — player-placed blocks, containers, functional blocks, valuable
     * blocks, and structural blocks are excluded. Delegates to the shared
     * {@link TerrainMutationSafety} contract so road wear and ecological succession agree on
     * terrain eligibility and on road-surface protection.
     *
     * Limitation: Without block-placement provenance, we cannot distinguish
     * player-placed GRASS_BLOCK from natural GRASS_BLOCK. This is a conservative
     * check based on block type only.
     */
    static boolean isEcologyEligibleSurface(Block block) {
        return TerrainMutationSafety.isNaturalSoil(block);
    }

    /**
     * Substrate-mediated ecological policy selection.
     *
     * Policy is driven by BOTH substrate-derived regional state (meanTension, meanDepth,
     * meanMemory, meanActivation) AND historical counters (treesCut, blocksMined).
     * The substrate state provides the primary causal signal; counters add historical
     * context but cannot independently trigger policy changes.
     *
     * Recovery is substrate-mediated: it requires sustained low tension (tracked by
     * lowTensionTicks), not just the stress counter reaching zero. Renewed pressure
     * resets the low-tension counter and interrupts recovery.
     *
     * This method is package-private for test access.
     */
    static EcologyPolicy selectPolicy(RegionState state, RegionHistory history,
                                       RegionalSubstrateState substrate, int currentStress,
                                       long lowTensionTicks) {
        EcologyPolicy selected = selectPolicyInternal(state, history, substrate, currentStress, lowTensionTicks);
        // Causal stage: record the policy evaluation and its exact inputs so the intervention →
        // policy → mutation chain is observable in the causal telemetry stream.
        try {
            Map<String, Object> f = new HashMap<>();
            f.put("tick", TensionServerTick.getTickCounter());
            f.put("regionState", state == null ? "null" : state.name());
            f.put("meanTension", substrate == null ? -1.0 : substrate.meanTension());
            f.put("meanDepth", substrate == null ? -1.0 : substrate.meanDepth());
            f.put("meanMemory", substrate == null ? -1.0 : substrate.meanMemory());
            f.put("currentStress", currentStress);
            f.put("lowTensionTicks", lowTensionTicks);
            f.put("treesCut", history == null ? -1 : history.getTreesCut());
            f.put("blocksMined", history == null ? -1 : history.getBlocksMined());
            f.put("selectedPolicy", selected == null ? "null" : selected.name());
            WorldMutationAudit.event(null, "ecology", RegionEcologyManager.class.getName(),
                "RegionEcologyManager.selectPolicy", "policy_evaluation", f);
        } catch (Throwable ignored) { /* telemetry must never change simulation */ }
        return selected;
    }

    static EcologyPolicy selectPolicyInternal(RegionState state, RegionHistory history,
                                       RegionalSubstrateState substrate, int currentStress,
                                       long lowTensionTicks) {
        double meanTension = substrate.meanTension();
        double meanDepth = substrate.meanDepth();
        double meanMemory = substrate.meanMemory();

        if (state == RegionState.ANCIENT) {
            return EcologyPolicy.ANCIENT;
        }
        if (state == RegionState.FRACTURED) {
            return EcologyPolicy.FRACTURED;
        }
        if (state == RegionState.STRAINED) {
            // Escalation requires substrate confirmation: high tension, or deep disturbance memory
            // together with elevated tension. Lifetime history counters alone are insufficient:
            // they never decay, so letting them escalate on memory alone pinned old regions in
            // STRAINED forever (S3-B defect).
            boolean substrateStressed = meanTension >= TensionThresholds.CHUNK_FRACTURED_THRESHOLD * 0.7
                || (meanMemory > 0.05 && meanTension >= TensionThresholds.CHUNK_STRAINED_THRESHOLD);
            if (substrateStressed && (currentStress >= 8 || history.getTreesCut() >= 28)) {
                return EcologyPolicy.STRAINED;
            }
            // Recovery is substrate-gated and must not wait only for the stress counter to drain:
            // the counter can only drain while RECOVERY/GROWING/DORMANT is selected. Sustained low
            // tension is the authoritative signal that the disturbance is over (S3-B correction).
            if (lowTensionTicks >= RECOVERY_MIN_LOW_TENSION_TICKS && !substrateStressed) {
                return EcologyPolicy.RECOVERY;
            }
            // Recovery requires sustained low tension, not just low stress counter.
            // At least 40 region ticks (160 server ticks ≈ 8s) of low tension.
            if (currentStress < 4 && lowTensionTicks >= 40) {
                return EcologyPolicy.RECOVERY;
            }
            return EcologyPolicy.GROWING;
        }
        if (state == RegionState.GROWING) {
            // Escalation to strained requires both history and substrate confirmation.
            if (history.getTreesCut() >= 30 && meanTension >= 0.78) {
                return EcologyPolicy.STRAINED;
            }
            // Recovery when substrate pressure has declined sustainedly.
            if ((currentStress > 2 || history.getTreesCut() >= 55 || history.getBlocksMined() >= 140)
                && lowTensionTicks >= 40 && meanTension < TensionThresholds.CHUNK_STRAINED_THRESHOLD) {
                return EcologyPolicy.RECOVERY;
            }
            // Growing stays growing unless substrate pressure is high.
            if (meanTension >= TensionThresholds.ECOLOGY_ESCALATION_THRESHOLD) {
                return EcologyPolicy.STRAINED;
            }
            return EcologyPolicy.GROWING;
        }
        if (state == RegionState.DORMANT) {
            // Recovery from dormant requires sustained low tension.
            if ((currentStress > 2 || history.getTreesCut() >= 16 || history.getBlocksMined() >= 80)
                && lowTensionTicks >= 40 && meanTension < TensionThresholds.CHUNK_STRAINED_THRESHOLD) {
                return EcologyPolicy.RECOVERY;
            }
            // Escalation from dormant requires substrate pressure, not just history.
            if (meanTension >= TensionThresholds.CHUNK_STRAINED_THRESHOLD) {
                return EcologyPolicy.GROWING;
            }
            return EcologyPolicy.GROWING;
        }
        return EcologyPolicy.GROWING;
    }

    /**
     * Route a single surface position's ecological mutation from the broad {@link EcologyPolicy}
     * and the finer local effective {@link SuccessionModel.Stage} (the local stage after bounded
     * neighbour blending, i.e. the transition-zone resolution).
     *
     * <p>Ownership rules:
     * <ul>
     *   <li>ANCIENT (broad policy or the mature local stage) is a distinct, mature condition
     *       and always receives the ANCIENT composition — it is never treated as degradation.</li>
     *   <li>A local recovery-family effective stage drives progressive recovery effects scaled by
     *       its index; a degraded patch whose neighbourhood is healthier thus forms a recovering
     *       perimeter rather than a hard edge (spec PART IV C3).</li>
     *   <li><b>Rule R:</b> a unit whose <em>own</em> succession state is recovery-family is always
     *       treated as recovering, even when the blended effective stage is degradation-family
     *       (its still-degraded neighbours pulled the blend up). Routing consults the authoritative
     *       local succession state, so a genuinely recovering unit is never re-presented as
     *       degradation. The blended index is still used when the blend itself is recovery-family
     *       (the healthier-neighbour perimeter case).</li>
     *   <li>Otherwise the degradation severity is the greater of the broad-policy severity and the
     *       effective stage index, so a local degradation is never masked by a milder broad policy
     *       and the broad policy still applies where the local stage has not yet advanced.</li>
     * </ul>
     *
     * <p>All effects remain subject to the same natural-surface eligibility that guards
     * {@link #findSurfacePos}; none of them may overwrite player-placed, container or functional
     * blocks. The {@code treatment} derived from the dominant local disturbance type selects how
     * degraded ground is realised, so different disturbance types leave distinguishable marks.
     */
    private static int applySuccessionAction(ServerWorld world, BlockPos surfacePos, EcologyPolicy policy,
                                             SuccessionState succession, SuccessionModel.Stage effectiveStage,
                                             RegionHistory history, SurfaceTreatment treatment,
                                             long seed, long tick, Integer regionId, String dimension) {
        if (policy == EcologyPolicy.ANCIENT || succession.isMature()) {
            // Req B: this route never evaluates ground restoration. Emit an explicit not-evaluated
            // record with the exact source-level reason instead of dropping the opportunity.
            SuccessionTelemetry.GroundTrace trace = SuccessionTelemetry.groundTraceOrNull();
            if (trace != null) {
                trace.branch = "ancient_or_mature";
                trace.evaluated = false;
                trace.notEvaluatedReason = policy == EcologyPolicy.ANCIENT
                    ? "ancient_policy_route_restoration_not_evaluated"
                    : "mature_stage_route_restoration_not_evaluated";
            }
            int applied = applyAncient(world, surfacePos, seed);
            recordGroundTrace(tick, dimension, regionId, surfacePos, succession, trace);
            return applied;
        }
        if (succession.isRecovering() || effectiveStage.isRecovery()) {
            // Rule R: the authoritative local succession state decides recovery routing. A genuinely
            // recovering unit is not re-presented as degradation merely because its still-degraded
            // neighbours pulled the blended effective stage into the degradation family. When the
            // blend itself is recovery-family (the healthier-neighbour perimeter case) its blended
            // index still selects the recovery intensity.
            int recoveryIndex = effectiveStage.isRecovery()
                ? effectiveStage.index()
                : succession.stage().index();
            SuccessionTelemetry.GroundTrace trace = SuccessionTelemetry.groundTraceOrNull();
            if (trace != null) {
                trace.branch = "recovery_stage";
            }
            int applied = applyRecoveryStage(world, surfacePos, recoveryIndex, succession, seed, trace);
            recordGroundTrace(tick, dimension, regionId, surfacePos, succession, trace);
            return applied;
        }
        int severity = Math.max(policySeverity(policy), effectiveStage.index());
        if (severity <= 0) {
            // Healthy local stage: a broad RECOVERY policy still restores degraded ground, while
            // GROWING maintains and lightly colonises existing grass.
            SuccessionTelemetry.GroundTrace trace = SuccessionTelemetry.groundTraceOrNull();
            if (trace != null) {
                trace.branch = policy == EcologyPolicy.RECOVERY ? "recovery_settled" : "growing";
            }
            int applied = policy == EcologyPolicy.RECOVERY
                ? applyRecovery(world, surfacePos, seed, trace)
                : applyGrowing(world, surfacePos, history, succession, seed, trace);
            recordGroundTrace(tick, dimension, regionId, surfacePos, succession, trace);
            return applied;
        }
        // Req B: the degradation routes never evaluate ground restoration. Emit an explicit
        // not-evaluated record carrying the degradation severity and the source-level reason.
        SuccessionTelemetry.GroundTrace trace = SuccessionTelemetry.groundTraceOrNull();
        if (trace != null) {
            trace.branch = "degradation";
            trace.evaluated = false;
            trace.selectedAction = "degrade_severity_" + severity;
            trace.notEvaluatedReason = "degradation_route_restoration_not_evaluated";
        }
        int applied = switch (severity) {
            case 1 -> applyEarlyDisturbance(world, surfacePos, treatment, succession, seed);
            case 2 -> applyStrained(world, surfacePos, treatment, succession, seed);
            case 3 -> applySevereDegradation(world, surfacePos, treatment, succession, seed);
            default -> applyFractured(world, surfacePos, treatment, succession, seed);
        };
        recordGroundTrace(tick, dimension, regionId, surfacePos, succession, trace);
        return applied;
    }

    /**
     * S3-B observation (read-only): emit one ground-restoration opportunity record for every
     * relevant local update — including the routes that do not evaluate restoration (Req B) — and,
     * when the opportunity actually produced a block mutation, the terrain-persistence mutation
     * observation that a later re-observation can confirm (Req C). Allocates and emits nothing when
     * telemetry is disabled ({@code trace == null}).
     */
    private static void recordGroundTrace(long tick, String dimension, Integer regionId,
                                          BlockPos surfacePos, SuccessionState succession,
                                          SuccessionTelemetry.GroundTrace trace) {
        if (trace == null) {
            return;
        }
        SuccessionTelemetry.recordGroundRestoration(tick, dimension, regionId,
            surfacePos.getX() >> 4, surfacePos.getZ() >> 4,
            surfacePos.getX(), surfacePos.getY(), surfacePos.getZ(), trace);
        if (Boolean.TRUE.equals(trace.accepted)) {
            SuccessionTelemetry.recordGroundMutationPersistence(tick, regionId, dimension,
                surfacePos.getX(), surfacePos.getY(), surfacePos.getZ(),
                succession == null || succession.stage() == null ? null : succession.stage().name(),
                succession == null ? null : succession.isRecovering(),
                trace.selectedAction, trace.attempted, trace.preBlock, trace.resultingBlock);
        }
    }

    /** Registry id of the block at a position (e.g. {@code minecraft:grass_block}); read-only. */
    private static String blockId(ServerWorld world, BlockPos pos) {
        return net.minecraft.registry.Registries.BLOCK.getId(world.getBlockState(pos).getBlock()).toString();
    }

    /** Per-column visual plan for a degrading column; also feeds the observational counters. */
    private static VisualPattern.DegradationPlan degradationPlan(BlockPos surfacePos, int severity,
                                                                 SurfaceTreatment treatment,
                                                                 SuccessionState succession, long seed) {
        VisualPattern.DegradationPlan plan = VisualPattern.degradationPlan(
            seed, surfacePos.getX(), surfacePos.getZ(), severity,
            succession.groundDisturbance(), succession.vegetationCondition(),
            treatment == SurfaceTreatment.EXPOSE_GRAVEL);
        if (plan.refugeProtected()) {
            visualRefuges++;
        }
        if (plan.transitional()) {
            visualTransitional++;
        }
        return plan;
    }

    /** Place one single-block cover at an air position; never overwrites an existing block. */
    private static boolean placeCover(ServerWorld world, BlockPos above, VisualPattern.Cover cover,
                                      long seed) {
        if (cover == VisualPattern.Cover.NONE || !world.getBlockState(above).isAir()) {
            return false;
        }
        Block block = coverBlock(cover, seed, above.getX(), above.getZ());
        if (block == null) {
            return false;
        }
        BlockState prev = world.getBlockState(above);
        BlockState result = block.getDefaultState();
        world.setBlockState(above, result);
        WorldMutationAudit.mutation(world, "ecology", RegionEcologyManager.class.getName(),
            "RegionEcologyManager.placeCover", above, "COVER_PLACEMENT", prev, result);
        visualRegrown++;
        return true;
    }

    /** Block mapping for the pure cover palette. */
    private static Block coverBlock(VisualPattern.Cover cover, long seed, int x, int z) {
        return switch (cover) {
            case NONE -> null;
            case SHORT_GRASS -> Blocks.SHORT_GRASS;
            case FERN -> Blocks.FERN;
            case FLOWER -> switch (VisualPattern.flowerVariety(seed, x, z)) {
                case 0 -> Blocks.DANDELION;
                case 1 -> Blocks.POPPY;
                case 2 -> Blocks.CORNFLOWER;
                default -> Blocks.OXEYE_DAISY;
            };
            case SAPLING -> Blocks.OAK_SAPLING;
            case MOSS_CARPET -> Blocks.MOSS_CARPET;
            case MUSHROOM -> VisualPattern.index(seed, x, z, 0x5A17A3C9L, 2) == 0
                ? Blocks.RED_MUSHROOM : Blocks.BROWN_MUSHROOM;
        };
    }

    /** Remove ground cover; flowers are deliberately preserved (see {@link #isGroundVegetation}). */
    private static boolean thinCover(ServerWorld world, BlockPos above) {
        if (!isGroundVegetation(world.getBlockState(above))) {
            return false;
        }
        BlockState prev = world.getBlockState(above);
        world.setBlockState(above, Blocks.AIR.getDefaultState());
        WorldMutationAudit.mutation(world, "ecology", RegionEcologyManager.class.getName(),
            "RegionEcologyManager.thinCover", above, "COVER_THINNED", prev, Blocks.AIR.getDefaultState());
        visualThinned++;
        return true;
    }

    /**
     * The bare-ground block a treatment exposes where it strips vegetation. Mining scatters
     * gravel rubble, construction and cultivation leave tilled/compacted dirt, and fire,
     * forestry and hunting expose coarse (scorched/trampled) dirt.
     */
    private static Block bareGroundFor(SurfaceTreatment treatment) {
        return switch (treatment) {
            case EXPOSE_GRAVEL -> Blocks.GRAVEL;
            case OCCUPY, CULTIVATE -> Blocks.DIRT;
            default -> Blocks.COARSE_DIRT;
        };
    }

    /**
     * True when a flower occupies the position directly above the surface column.
     *
     * <p>Excluding flowers from {@link #thinCover} is not sufficient on its own: a flower block
     * cannot survive once its supporting block is replaced by gravel or coarse dirt, and vanilla
     * support physics then removes it as a side effect of the ground write. During the
     * 2026-11-18 campaign this destroyed two dandelion/cornflower columns that had been replaced
     * by mining gravel, even though no code path selected the flower itself. The conservative,
     * species-aware rule is therefore to leave the whole column intact when a flower is above it.
     */
    private static boolean flowerAbove(ServerWorld world, BlockPos surfacePos) {
        BlockState above = world.getBlockState(surfacePos.up());
        return above.isIn(BlockTags.SMALL_FLOWERS) || above.isIn(BlockTags.TALL_FLOWERS);
    }

    /**
     * Natural ground cover this system may thin. Flowers are deliberately excluded: they are a
     * common player-placed decorative block, and with no block-placement provenance the only
     * conservative rule is never to remove them. Ferns, short grass and tall grass are natural
     * ground cover and are the vegetation layer the visual system thins.
     */
    private static boolean isGroundVegetation(BlockState state) {
        return state.isOf(Blocks.SHORT_GRASS) || state.isOf(Blocks.TALL_GRASS)
            || state.isOf(Blocks.FERN) || state.isOf(Blocks.LARGE_FERN);
    }

    /** Degradation severity implied by the broad ecological policy (0 = none). */
    private static int policySeverity(EcologyPolicy policy) {
        return switch (policy) {
            case STRAINED -> 2;
            case FRACTURED -> 4;
            default -> 0;
        };
    }

    /**
     * EARLY_DISTURBANCE: initial environmental stress — limited vegetation loss and minor ground
     * changes. Deliberately subtle: a single disturbing event must not look like a road.
     * Hunting pressure ({@link SurfaceTreatment#TRAMPLE}) only tamps down ground vegetation and
     * never makes a durable ground change.
     */
    private static int applyEarlyDisturbance(ServerWorld world, BlockPos surfacePos, SurfaceTreatment treatment,
                                             SuccessionState succession, long seed) {
        VisualPattern.DegradationPlan plan = degradationPlan(surfacePos, 1, treatment, succession, seed);
        if (!plan.thinCover() && !plan.exposeGround()) {
            return 0;
        }
        int applied = 0;
        if (plan.thinCover() && thinCover(world, surfacePos.up())) {
            applied++;
            if (treatment == SurfaceTreatment.BURN && plan.deadBush()) {
                BlockPos bushPos = surfacePos.up();
                BlockState prev = world.getBlockState(bushPos);
                world.setBlockState(bushPos, Blocks.DEAD_BUSH.getDefaultState());
                WorldMutationAudit.mutation(world, "ecology", RegionEcologyManager.class.getName(),
                    "RegionEcologyManager.applyEarlyDisturbance", bushPos, "DEAD_BUSH_PLACEMENT",
                    prev, Blocks.DEAD_BUSH.getDefaultState());
                visualDeadBushPlaced++;
                applied++;
            }
        } else if (plan.exposeGround() && !flowerAbove(world, surfacePos)
            && world.getBlockState(surfacePos).isOf(Blocks.GRASS_BLOCK)) {
            BlockState prev = world.getBlockState(surfacePos);
            BlockState result = bareGroundFor(treatment).getDefaultState();
            world.setBlockState(surfacePos, result);
            WorldMutationAudit.mutation(world, "ecology", RegionEcologyManager.class.getName(),
                "RegionEcologyManager.applyEarlyDisturbance", surfacePos, "GROUND_EXPOSURE", prev, result);
            visualExposed++;
            applied++;
        }
        return applied;
    }

    /**
     * SEVERELY_DEGRADED: substantial vegetation loss and persistent exposed ground, short of the
     * FRACTURED condition. Exposes bare ground and leaves dead vegetation behind, except on
     * cultivated ground which is left clear so it can regrow.
     */
    private static int applySevereDegradation(ServerWorld world, BlockPos surfacePos, SurfaceTreatment treatment,
                                              SuccessionState succession, long seed) {
        VisualPattern.DegradationPlan plan = degradationPlan(surfacePos, 3, treatment, succession, seed);
        int applied = 0;
        BlockState surface = world.getBlockState(surfacePos);
        if (plan.exposeGround() && !flowerAbove(world, surfacePos)
            && (surface.isOf(Blocks.GRASS_BLOCK) || surface.isOf(Blocks.DIRT))) {
            BlockState result = bareGroundFor(treatment).getDefaultState();
            world.setBlockState(surfacePos, result);
            WorldMutationAudit.mutation(world, "ecology", RegionEcologyManager.class.getName(),
                "RegionEcologyManager.applySevereDegradation", surfacePos, "GROUND_EXPOSURE", surface, result);
            visualExposed++;
            applied++;
        }
        BlockPos above = surfacePos.up();
        BlockState aboveState = world.getBlockState(above);
        if (plan.thinCover() && thinCover(world, above)) {
            applied++;
        } else if (plan.deadBush() && aboveState.isAir() && treatment != SurfaceTreatment.CULTIVATE) {
            world.setBlockState(above, Blocks.DEAD_BUSH.getDefaultState());
            WorldMutationAudit.mutation(world, "ecology", RegionEcologyManager.class.getName(),
                "RegionEcologyManager.applySevereDegradation", above, "DEAD_BUSH_PLACEMENT",
                aboveState, Blocks.DEAD_BUSH.getDefaultState());
            visualDeadBushPlaced++;
            applied++;
        }
        return applied;
    }

    /**
     * Progressive recovery effects scaled by the recovery ladder index (1 EARLY .. 4 MATURE).
     * Ground is restored first; vegetation re-establishes in later stages only, so recovery is
     * visibly staged rather than an abrupt switch back to healthy terrain.
     */
    private static int applyRecoveryStage(ServerWorld world, BlockPos surfacePos, int index,
                                          SuccessionState succession, long seed,
                                          SuccessionTelemetry.GroundTrace groundTrace) {
        VisualPattern.RecoveryPlan plan = VisualPattern.recoveryPlan(
            seed, surfacePos.getX(), surfacePos.getZ(), index,
            succession.regenerationPotential(), succession.ecologicalStability());
        int applied = 0;
        boolean restore = plan.restoreGround();
        if (groundTrace != null) {
            groundTrace.evaluated = true;
            groundTrace.eligible = restore;
            groundTrace.rejectionReason = restore ? null : "recovery_plan_restore_ground_false";
            if (restore) {
                groundTrace.selectedAction = "restore_ground_to_grass";
                groundTrace.intendedBlock = "minecraft:grass_block";
                groundTrace.preBlock = blockId(world, surfacePos);
            }
        }
        if (restore) {
            boolean accepted = TerrainMutationSafety.restoreGroundToGrass(world, surfacePos);
            if (groundTrace != null) {
                groundTrace.attempted = true;
                groundTrace.accepted = accepted;
                groundTrace.resultingBlock = blockId(world, surfacePos);
            }
            if (accepted) {
                visualRestored++;
                applied++;
            }
        }
        BlockPos above = surfacePos.up();
        BlockState aboveState = world.getBlockState(above);
        if (plan.clearDeadBush() && aboveState.isOf(Blocks.DEAD_BUSH)) {
            world.setBlockState(above, Blocks.AIR.getDefaultState());
            WorldMutationAudit.mutation(world, "ecology", RegionEcologyManager.class.getName(),
                "RegionEcologyManager.applyRecoveryStage", above, "DEAD_BUSH_CLEARED",
                aboveState, Blocks.AIR.getDefaultState());
            applied++;
        } else if (aboveState.isAir() && placeCover(world, above, plan.cover(), seed)) {
            applied++;
        }
        return applied;
    }

    private static int applyGrowing(ServerWorld world, BlockPos surfacePos, RegionHistory history,
                                    SuccessionState succession, long seed,
                                    SuccessionTelemetry.GroundTrace groundTrace) {
        int applied = 0;
        BlockState surface = world.getBlockState(surfacePos);
        BlockPos above = surfacePos.up();
        BlockState aboveState = world.getBlockState(above);
        if (surface.isOf(Blocks.GRASS_BLOCK) && aboveState.isAir()) {
            if (groundTrace != null) {
                groundTrace.evaluated = true;
                groundTrace.eligible = false;
                groundTrace.rejectionReason = "surface_already_grass_block";
            }
            if (VisualPattern.colonisationGate(seed, surfacePos.getX(), surfacePos.getZ(),
                succession.vegetationCondition())) {
                VisualPattern.Cover cover = VisualPattern.healthyCover(
                    seed, surfacePos.getX(), surfacePos.getZ(), succession.vegetationCondition());
                if (placeCover(world, above, cover, seed)) {
                    applied++;
                }
            }
        } else if (surface.isOf(Blocks.DIRT) || surface.isOf(Blocks.COARSE_DIRT)) {
            if (groundTrace != null) {
                groundTrace.evaluated = true;
                groundTrace.eligible = true;
                groundTrace.selectedAction = "restore_ground_to_grass";
                groundTrace.intendedBlock = "minecraft:grass_block";
                groundTrace.preBlock = blockId(world, surfacePos);
            }
            boolean accepted = TerrainMutationSafety.restoreGroundToGrass(world, surfacePos);
            if (groundTrace != null) {
                groundTrace.attempted = true;
                groundTrace.accepted = accepted;
                groundTrace.resultingBlock = blockId(world, surfacePos);
            }
            if (accepted) {
                visualRestored++;
                applied++;
            }
        } else if (groundTrace != null) {
            groundTrace.evaluated = true;
            groundTrace.eligible = false;
            groundTrace.rejectionReason = "surface_not_transitional_soil";
        }
        return applied;
    }

    private static int applyStrained(ServerWorld world, BlockPos surfacePos, SurfaceTreatment treatment,
                                     SuccessionState succession, long seed) {
        VisualPattern.DegradationPlan plan = degradationPlan(surfacePos, 2, treatment, succession, seed);
        BlockState surface = world.getBlockState(surfacePos);
        int applied = 0;
        if (plan.exposeGround() && !flowerAbove(world, surfacePos)
            && surface.isOf(Blocks.GRASS_BLOCK)) {
            BlockState result = bareGroundFor(treatment).getDefaultState();
            world.setBlockState(surfacePos, result);
            WorldMutationAudit.mutation(world, "ecology", RegionEcologyManager.class.getName(),
                "RegionEcologyManager.applyStrained", surfacePos, "GROUND_EXPOSURE", surface, result);
            visualExposed++;
            applied++;
        }
        BlockPos above = surfacePos.up();
        BlockState aboveState = world.getBlockState(above);
        if (plan.thinCover() && thinCover(world, above)) {
            applied++;
        } else if (plan.deadBush() && aboveState.isAir() && treatment != SurfaceTreatment.CULTIVATE) {
            world.setBlockState(above, Blocks.DEAD_BUSH.getDefaultState());
            WorldMutationAudit.mutation(world, "ecology", RegionEcologyManager.class.getName(),
                "RegionEcologyManager.applyStrained", above, "DEAD_BUSH_PLACEMENT",
                aboveState, Blocks.DEAD_BUSH.getDefaultState());
            visualDeadBushPlaced++;
            applied++;
        }
        return applied;
    }

    private static int applyFractured(ServerWorld world, BlockPos surfacePos, SurfaceTreatment treatment,
                                      SuccessionState succession, long seed) {
        VisualPattern.DegradationPlan plan = degradationPlan(surfacePos, 4, treatment, succession, seed);
        int applied = 0;
        BlockState surface = world.getBlockState(surfacePos);
        if (plan.exposeGround() && !flowerAbove(world, surfacePos)
            && (surface.isOf(Blocks.GRASS_BLOCK) || surface.isOf(Blocks.DIRT)
            || surface.isOf(Blocks.COARSE_DIRT))) {
            BlockState result = bareGroundFor(treatment).getDefaultState();
            world.setBlockState(surfacePos, result);
            WorldMutationAudit.mutation(world, "ecology", RegionEcologyManager.class.getName(),
                "RegionEcologyManager.applyFractured", surfacePos, "GROUND_EXPOSURE", surface, result);
            visualExposed++;
            applied++;
        }
        BlockPos above = surfacePos.up();
        BlockState aboveState = world.getBlockState(above);
        if (plan.thinCover() && thinCover(world, above)) {
            applied++;
        } else if (plan.deadBush() && aboveState.isAir()) {
            world.setBlockState(above, Blocks.DEAD_BUSH.getDefaultState());
            WorldMutationAudit.mutation(world, "ecology", RegionEcologyManager.class.getName(),
                "RegionEcologyManager.applyFractured", above, "DEAD_BUSH_PLACEMENT",
                aboveState, Blocks.DEAD_BUSH.getDefaultState());
            visualDeadBushPlaced++;
            applied++;
        }
        // Mining breaches the surface with rubble far more readily than other disturbances.
        if (plan.thinCover() && plan.scar() && world.getBlockState(surfacePos.east()).isAir()) {
            BlockPos scarPos = surfacePos.east();
            BlockState prev = world.getBlockState(scarPos);
            world.setBlockState(scarPos, Blocks.COBBLESTONE.getDefaultState());
            WorldMutationAudit.mutation(world, "ecology", RegionEcologyManager.class.getName(),
                "RegionEcologyManager.applyFractured", scarPos, "SCAR_COBBLESTONE",
                prev, Blocks.COBBLESTONE.getDefaultState());
            visualScars++;
            applied++;
        }
        return applied;
    }

    private static int applyAncient(ServerWorld world, BlockPos surfacePos, long seed) {
        int x = surfacePos.getX();
        int z = surfacePos.getZ();
        int applied = 0;
        BlockPos above = surfacePos.up();
        if (VisualPattern.ancientAccent(seed, x, z, 0) && world.getBlockState(above).isAir()) {
            BlockState prev = world.getBlockState(above);
            world.setBlockState(above, Blocks.AMETHYST_CLUSTER.getDefaultState());
            WorldMutationAudit.mutation(world, "ecology", RegionEcologyManager.class.getName(),
                "RegionEcologyManager.applyAncient", above, "ANCIENT_ACCENT",
                prev, Blocks.AMETHYST_CLUSTER.getDefaultState());
            visualAncientAccents++;
            applied++;
        }
        if (VisualPattern.ancientAccent(seed, x, z, 1)
            && !flowerAbove(world, surfacePos)
            && world.getBlockState(surfacePos).isOf(Blocks.COARSE_DIRT)) {
            BlockState prev = world.getBlockState(surfacePos);
            world.setBlockState(surfacePos, Blocks.MOSSY_COBBLESTONE.getDefaultState());
            WorldMutationAudit.mutation(world, "ecology", RegionEcologyManager.class.getName(),
                "RegionEcologyManager.applyAncient", surfacePos, "ANCIENT_ACCENT",
                prev, Blocks.MOSSY_COBBLESTONE.getDefaultState());
            visualAncientAccents++;
            applied++;
        }
        if (world.getBlockState(above).isAir()
            && placeCover(world, above, VisualPattern.ancientCover(seed, x, z), seed)) {
            visualAncientAccents++;
            applied++;
        }
        return applied;
    }

    private static int applyRecovery(ServerWorld world, BlockPos surfacePos, long seed,
                                     SuccessionTelemetry.GroundTrace groundTrace) {
        int applied = 0;
        boolean inRecoveryPatch = VisualPattern.settledRecoveryGate(
            seed, surfacePos.getX(), surfacePos.getZ());
        if (groundTrace != null) {
            groundTrace.evaluated = true;
            groundTrace.eligible = inRecoveryPatch;
            groundTrace.rejectionReason = inRecoveryPatch ? null : "settled_recovery_gate_false";
            if (inRecoveryPatch) {
                groundTrace.selectedAction = "restore_ground_to_grass";
                groundTrace.intendedBlock = "minecraft:grass_block";
                groundTrace.preBlock = blockId(world, surfacePos);
            }
        }
        if (inRecoveryPatch) {
            boolean accepted = TerrainMutationSafety.restoreGroundToGrass(world, surfacePos);
            if (groundTrace != null) {
                groundTrace.attempted = true;
                groundTrace.accepted = accepted;
                groundTrace.resultingBlock = blockId(world, surfacePos);
            }
            if (accepted) {
                visualRestored++;
                applied++;
            }
        }
        BlockPos above = surfacePos.up();
        BlockState aboveState = world.getBlockState(above);
        if (inRecoveryPatch && aboveState.isOf(Blocks.DEAD_BUSH)) {
            world.setBlockState(above, Blocks.AIR.getDefaultState());
            WorldMutationAudit.mutation(world, "ecology", RegionEcologyManager.class.getName(),
                "RegionEcologyManager.applyRecovery", above, "DEAD_BUSH_CLEARED",
                aboveState, Blocks.AIR.getDefaultState());
            applied++;
        } else if (aboveState.isAir()
            && VisualPattern.colonisationGate(seed, surfacePos.getX(), surfacePos.getZ(), 1.0)) {
            VisualPattern.Cover cover = VisualPattern.recoveryCover(
                seed, surfacePos.getX(), surfacePos.getZ(), 4);
            if (placeCover(world, above, cover, seed)) {
                applied++;
            }
        }
        return applied;
    }
}
