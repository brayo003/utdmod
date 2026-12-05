package com.utdmod.field;

import com.utdmod.core.TerrainMutationSafety;
import com.utdmod.diag.DiagnosticLogs;
import com.utdmod.ecology.RegionEcologyManager;
import com.utdmod.ecology.SuccessionTelemetry;
import com.utdmod.experiment.ActuatorOutcome;
import com.utdmod.experiment.ExperimentLogger;
import com.utdmod.experiment.WorldMutationAudit;
import com.utdmod.interpretation.ChunkInterpretation;
import com.utdmod.interpretation.SpatialBehaviorHelper;
import com.utdmod.interpretation.SubstrateSemantics;
import net.minecraft.block.Block;
import net.minecraft.block.BlockState;
import net.minecraft.block.Blocks;
import net.minecraft.server.world.ServerWorld;
import net.minecraft.util.math.BlockPos;
import net.minecraft.util.math.ChunkPos;
import net.minecraft.world.Heightmap;

import java.util.LinkedHashMap;
import java.util.Locale;
import java.util.Map;

/**
 * AWE-5: substrate-driven visible vegetation establishment.
 *
 * <p>This is the first actuator whose <em>decision</em> is a direct function of the interpreted
 * UTD substrate (Memory, Depth, Activation) rather than of the coarse regional state alone. It
 * completes the player-facing causal chain
 * {@code substrate -> interpretation -> actuator -> Minecraft world} for the ecological vegetation
 * layer:
 *
 * <pre>
 *   A/M/D field  ->  SubstrateInterpretationEngine  ->  ChunkInterpretation.semantics
 *                ->  VegetationEstablishment.decide  ->  this actuator  ->  one air block replaced
 *                ^                                                   by a vanilla plant
 *                +-- LocalEcologyState (succession, soil, vegetation) + AWE-4 propagule pressure
 * </pre>
 *
 * <h2>Relationship to the existing ecological visual layer</h2>
 * {@link RegionEcologyManager} already expresses disturbance, degradation and recovery as ground
 * and cover changes on its own region cadence. This actuator is deliberately additive and does not
 * reproduce that layer: it establishes a column of vegetation only where the <em>interpreted
 * substrate</em> authorises it, and it only ever writes an air position. It never removes cover,
 * never replaces a ground block and never restores degraded terrain; those remain owned by the
 * region ecology layer. The two layers therefore compose without either overwriting the other's
 * work: whichever layer reaches an air column first wins, and the other observes a non-air target
 * and does nothing.
 *
 * <h2>World-mutation safety</h2>
 * <ul>
 *   <li>Server-side only: the actuator contract receives a {@link ServerWorld}.</li>
 *   <li>No forced loading: the chunk and every 3x3 neighbour used by the site guard must already
 *       be loaded; an unloaded neighbour rejects the site.</li>
 *   <li>No replacement: the only write site is guarded by {@code targetState.isAir()}, and the
 *       resolved target is the first air position above plantable natural soil. Existing
 *       vegetation, flowers, structures and player blocks make the column ineligible.</li>
 *   <li>No repeated placement: the target column must have no existing non-air block above its
 *       soil, and a successful placement makes the target non-air, so a repeated evaluation of an
 *       unchanged chunk is idempotent by construction. A per-chunk cooldown additionally bounds
 *       the rate.</li>
 *   <li>Bounded work: at most {@link VegetationEstablishment#MAX_CANDIDATES} columns and
 *       {@link VegetationEstablishment#MAX_PLACEMENTS_PER_EVALUATION} writes per evaluation, and
 *       an evaluation at most once per {@link VegetationEstablishment#EVALUATION_INTERVAL_TICKS}
 *       ticks per chunk.</li>
 *   <li>No world RNG: candidate columns and composition are deterministic functions of the world
 *       seed, chunk and interpreted state.</li>
 * </ul>
 *
 * <p><b>Documented limitation.</b> Minecraft does not expose block-placement provenance to the
 * mod, so a player-placed grass/dirt block is indistinguishable from natural soil. The feature is
 * therefore restricted to <em>verified air positions</em> and never overwrites any existing block;
 * a player structure can only be affected if it occupies an otherwise empty column above natural
 * soil, and the open-neighbourhood guard rejects walls, ceilings and non-decorative blocks.
 */
public final class EcologicalVegetationActuator implements FieldActuator {

    public static final String ID = "ecological_vegetation";

    private static final int CLEANUP_INTERVAL_TICKS = 6000;
    private static final long CLEANUP_MARGIN_TICKS = 2400L;
    private static final int SURFACE_SCAN_DEPTH = 3;

    /** world+chunk -> earliest tick at which the chunk may be evaluated again. */
    private static final Map<String, Long> nextEvaluationTick = new LinkedHashMap<>();
    private static long lastCleanupTick = Long.MIN_VALUE;

    private static long evaluations;
    private static long plans;
    private static long placements;
    private static long skippedOccupied;
    private static long skippedUnsafe;
    private static long skippedUnsupported;
    private static long missingLocalState;
    private static long nanosTotal;
    private static long nanosMax;

    @Override
    public ActuatorOutcome actuate(ServerWorld world, ChunkInterpretation interpretation) {
        // S3-B observation (read-only): when telemetry is disabled the trace is null and the
        // instrumented path performs no extra reads and records nothing, so the actuator decision
        // and every counter are byte-for-byte identical to the uninstrumented actuator.
        SuccessionTelemetry.Awe5Trace trace = SuccessionTelemetry.awe5TraceOrNull();
        try {
            ActuatorOutcome outcome = actuateInstrumented(world, interpretation, trace);
            if (trace != null) {
                trace.outcome = outcome.name();
            }
            return outcome;
        } finally {
            if (trace != null) {
                if (trace.outcome == null) {
                    trace.outcome = "EXCEPTION";
                }
                SuccessionTelemetry.recordVegetationActuator(trace);
            }
        }
    }

    private ActuatorOutcome actuateInstrumented(ServerWorld world, ChunkInterpretation interpretation,
                                                SuccessionTelemetry.Awe5Trace trace) {
        if (world == null || interpretation == null || interpretation.semantics == null
            || interpretation.chunkPos == null) {
            if (trace != null) {
                trace.gateArgsValid = Boolean.FALSE;
                trace.rejectionReason = "missing_invocation_arguments";
            }
            return ActuatorOutcome.THRESHOLD_NOT_MET;
        }
        if (trace != null) {
            trace.gateArgsValid = Boolean.TRUE;
            trace.tick = world.getTime();
            trace.dimension = world.getRegistryKey().getValue().toString();
            trace.chunkX = interpretation.chunkPos.x;
            trace.chunkZ = interpretation.chunkPos.z;
        }
        if (!SpatialBehaviorHelper.isChunkLoaded(world, interpretation.chunkPos)) {
            if (trace != null) {
                trace.gateChunkLoaded = Boolean.FALSE;
                trace.rejectionReason = "chunk_not_loaded";
            }
            return ActuatorOutcome.THRESHOLD_NOT_MET;
        }
        if (trace != null) {
            trace.gateChunkLoaded = Boolean.TRUE;
        }
        SubstrateSemantics semantics = interpretation.semantics;
        if (trace != null) {
            trace.deepHistory = semantics.deepHistory;
            trace.memory = semantics.memory;
            trace.ecologicalStress = semantics.ecologicalStress;
            trace.activation = semantics.activation;
            trace.minVegetationCondition = VegetationEstablishment.MIN_VEGETATION_CONDITION;
        }
        if (!VegetationEstablishment.isSubstrateAuthorised(
            semantics.deepHistory, semantics.activation, semantics.ecologicalStress)) {
            if (trace != null) {
                trace.gateSubstrateAuthorised = Boolean.FALSE;
                trace.rejectionReason = "substrate_not_authorised";
            }
            return ActuatorOutcome.THRESHOLD_NOT_MET;
        }
        if (trace != null) {
            trace.gateSubstrateAuthorised = Boolean.TRUE;
        }

        long now = world.getTime();
        cleanupIfDue(now);
        String key = cooldownKey(world, interpretation.chunkPos);
        if (!shouldEvaluate(key, now, interpretation.chunkPos)) {
            if (trace != null) {
                trace.gateCooldown = Boolean.FALSE;
                trace.rejectionReason = "evaluation_cooldown_active";
            }
            return ActuatorOutcome.THRESHOLD_NOT_MET;
        }
        if (trace != null) {
            trace.gateCooldown = Boolean.TRUE;
        }

        long start = System.nanoTime();
        try {
            evaluations++;
            RegionEcologyManager.LocalEcologySnapshot local =
                RegionEcologyManager.localEcologySnapshot(world, interpretation.chunkPos);
            if (local == null) {
                missingLocalState++;
                nextEvaluationTick.put(key, now + VegetationEstablishment.EVALUATION_INTERVAL_TICKS);
                if (trace != null) {
                    trace.gateLocalState = Boolean.FALSE;
                    trace.rejectionReason = "local_state_unavailable";
                }
                return ActuatorOutcome.NO_TARGET;
            }
            if (trace != null) {
                trace.gateLocalState = Boolean.TRUE;
                trace.vegetationCondition = local.vegetationCondition();
                trace.regenerationPotential = local.regenerationPotential();
                trace.soilMaturity = local.soilMaturity();
                trace.stageIndex = local.stageIndex();
            }

            double propagule = RegionEcologyManager.localPropagulePressure(
                world, interpretation.chunkPos);
            if (trace != null) {
                trace.propagule = propagule;
            }
            VegetationEstablishment.State state = new VegetationEstablishment.State(
                semantics.activation,
                semantics.memory,
                semantics.deepHistory,
                semantics.ecologicalStress,
                semantics.recoveryState,
                semantics.prosperityPotential,
                semantics.localDensity,
                propagule,
                local.vegetationCondition(),
                local.regenerationPotential(),
                local.soilMaturity(),
                local.stageIndex(),
                local.mature(),
                local.recovering());

            VegetationEstablishment.Decision decision = VegetationEstablishment.decide(state);
            if (trace != null) {
                trace.decisionRationale = decision.rationale();
            }
            if (!decision.establishes()) {
                nextEvaluationTick.put(key, now + VegetationEstablishment.EVALUATION_INTERVAL_TICKS);
                if (trace != null) {
                    trace.gateEstablishes = Boolean.FALSE;
                    trace.rejectionReason = decision.rationale();
                }
                return ActuatorOutcome.THRESHOLD_NOT_MET;
            }
            if (trace != null) {
                trace.gateEstablishes = Boolean.TRUE;
                trace.selectedAction = "place:" + decision.cover().name();
            }
            plans++;

            int variant = VegetationEstablishment.variant(state);
            long seed = world.getSeed();

            int placed = 0;
            boolean candidateFound = false;
            for (int attempt = 0;
                 attempt < VegetationEstablishment.MAX_CANDIDATES
                     && placed < VegetationEstablishment.MAX_PLACEMENTS_PER_EVALUATION;
                 attempt++) {
                int offset = VegetationEstablishment.candidateOffset(
                    seed, interpretation.chunkPos.x, interpretation.chunkPos.z, variant, attempt);
                int x = interpretation.chunkPos.getStartX() + (offset & 15);
                int z = interpretation.chunkPos.getStartZ() + ((offset >>> 4) & 15);
                if (!SpatialBehaviorHelper.isChunkLoaded(world, x, z)) {
                    skippedUnsafe++;
                    if (trace != null) {
                        trace.lastSiteRejection = "NEIGHBOUR_NOT_LOADED";
                    }
                    continue;
                }
                BlockPos target = resolveTarget(world, x, z);
                if (target == null) {
                    skippedOccupied++;
                    if (trace != null) {
                        trace.lastSiteRejection = "NO_TARGET_POSITION";
                    }
                    continue;
                }
                BlockState targetState = world.getBlockState(target);
                BlockState groundState = world.getBlockState(target.down());
                if (targetState == null || groundState == null) {
                    skippedUnsafe++;
                    if (trace != null) {
                        trace.lastSiteRejection = "UNREADABLE_STATE";
                    }
                    continue;
                }
                boolean obstructed = neighbourhoodObstructed(world, target);
                int light = world.getLightLevel(target);
                VegetationEstablishment.SiteRejection rejection = VegetationEstablishment.checkSite(
                    TerrainMutationSafety.classify(groundState.getBlock()),
                    true,
                    inHeight(world, target),
                    targetState.isAir(),
                    obstructed,
                    light);
                if (trace != null) {
                    trace.targetX = target.getX();
                    trace.targetY = target.getY();
                    trace.targetZ = target.getZ();
                    trace.lastLight = light;
                    trace.lastSiteRejection = rejection.name();
                }
                if (rejection == VegetationEstablishment.SiteRejection.TARGET_NOT_AIR
                    || rejection == VegetationEstablishment.SiteRejection.SURFACE_NOT_PLANTABLE) {
                    skippedOccupied++;
                    continue;
                }
                if (!VegetationEstablishment.isEligible(rejection)) {
                    skippedUnsafe++;
                    continue;
                }
                candidateFound = true;
                if (trace != null) {
                    trace.gateSiteEligible = Boolean.TRUE;
                }

                // Re-read immediately before the single write. The target must still be air: this
                // is the TOCTOU guard that makes replacing an existing block impossible.
                BlockState current = world.getBlockState(target);
                if (current == null || !current.isAir()) {
                    skippedOccupied++;
                    if (trace != null) {
                        trace.lastSiteRejection = "TOCTOU_NO_LONGER_AIR";
                    }
                    continue;
                }
                Block cover = coverBlock(decision.cover());
                if (cover == null) {
                    if (trace != null) {
                        trace.lastSiteRejection = "NO_COVER_BLOCK";
                    }
                    continue;
                }
                // Vanilla survival check: never write a plant the game itself would reject on the
                // next neighbour update. This is the last read before the single write.
                if (!cover.getDefaultState().canPlaceAt(world, target)) {
                    skippedUnsupported++;
                    if (trace != null) {
                        trace.lastSiteRejection = "UNSUPPORTED_AT_TARGET";
                    }
                    continue;
                }
                BlockState prevCover = world.getBlockState(target);
                world.setBlockState(target, cover.getDefaultState());
                WorldMutationAudit.mutation(world, "ecology", getClass().getName(),
                    "EcologicalVegetationActuator.establish", target, "VEGETATION_ESTABLISHMENT",
                    prevCover, cover.getDefaultState());
                if (!world.getBlockState(target).isAir()) {
                    placed++;
                    placements++;
                    if (trace != null) {
                        trace.selectedAction = "place:" + cover.getTranslationKey();
                    }
                    ExperimentLogger.logActuatorDecision(now, world, interpretation.chunkPos, ID,
                        interpretation.substrate, "VEGETATION_ESTABLISHMENT",
                        decision.rationale(), "setBlockState(" + cover.getTranslationKey() + ")",
                        cover.getTranslationKey(), target, 0L, ActuatorOutcome.SUCCESS);
                    DiagnosticLogs.causalInfo(
                        "[CAUSAL-CHAIN] Vegetation establishment tick={} chunk={},{} pos={} cover={} score={}"
                            + " deepHistory={} memory={} stress={} propagule={} stage={}",
                        now, interpretation.chunkPos.x, interpretation.chunkPos.z, target,
                        cover.getTranslationKey(), String.format(Locale.ROOT, "%.4f", decision.score()),
                        String.format(Locale.ROOT, "%.4f", semantics.deepHistory),
                        String.format(Locale.ROOT, "%.4f", semantics.memory),
                        String.format(Locale.ROOT, "%.4f", semantics.ecologicalStress),
                        String.format(Locale.ROOT, "%.4f", propagule), local.stage());
                }
            }

            if (placed > 0) {
                nextEvaluationTick.put(key,
                    now + VegetationEstablishment.PLACEMENT_COOLDOWN_TICKS);
                return ActuatorOutcome.SUCCESS;
            }
            nextEvaluationTick.put(key, now + VegetationEstablishment.EVALUATION_INTERVAL_TICKS);
            if (trace != null) {
                if (candidateFound) {
                    trace.gateSiteEligible = Boolean.TRUE;
                    if (trace.rejectionReason == null) {
                        trace.rejectionReason = "site_eligible_no_placement";
                    }
                } else {
                    trace.gateSiteEligible = Boolean.FALSE;
                    trace.rejectionReason = "no_eligible_site";
                }
            }
            return candidateFound ? ActuatorOutcome.NO_CHANGE : ActuatorOutcome.NO_TARGET;
        } catch (RuntimeException failure) {
            nextEvaluationTick.put(key, now + VegetationEstablishment.EVALUATION_INTERVAL_TICKS);
            throw failure;
        } finally {
            long elapsed = System.nanoTime() - start;
            nanosTotal += elapsed;
            if (elapsed > nanosMax) {
                nanosMax = elapsed;
            }
        }
    }

    @Override
    public String getId() {
        return ID;
    }

    // ---------------------------------------------------------------------------------------------
    // World inspection helpers (bounded, read-only).
    // ---------------------------------------------------------------------------------------------

    /**
     * Resolve the first air position above plantable natural soil in a column.
     *
     * <p>The scan starts at the heightmap's first air position above the highest motion-blocking
     * block and walks down at most {@link #SURFACE_SCAN_DEPTH} steps. A column that already carries
     * ground cover, a trunk, a wall or any other obstruction never yields a target: the air above
     * such a column does not sit directly on plantable soil.
     */
    static BlockPos resolveTarget(ServerWorld world, int x, int z) {
        BlockPos top = world.getTopPosition(
            Heightmap.Type.MOTION_BLOCKING_NO_LEAVES, new BlockPos(x, 0, z));
        if (top == null) {
            return null;
        }
        BlockPos candidate = top;
        for (int step = 0; step < SURFACE_SCAN_DEPTH; step++) {
            BlockState state = world.getBlockState(candidate);
            if (state == null) {
                return null;
            }
            if (state.isAir()) {
                BlockState below = world.getBlockState(candidate.down());
                if (below != null && TerrainMutationSafety.isPlantableSoil(below.getBlock())) {
                    return candidate;
                }
            }
            candidate = candidate.down();
        }
        return null;
    }

    /**
     * Bounded open-neighbourhood guard: the 3x3 columns around the target at the target level and
     * one block above must be air or natural decorative cover. An unloaded neighbour, a wall, a
     * ceiling, a container, a torch or a player block rejects the site. This is what prevents the
     * actuator from placing vegetation inside or against a player structure.
     */
    static boolean neighbourhoodObstructed(ServerWorld world, BlockPos target) {
        for (int dx = -1; dx <= 1; dx++) {
            for (int dz = -1; dz <= 1; dz++) {
                for (int dy = 0; dy <= 1; dy++) {
                    if (dx == 0 && dz == 0 && dy == 0) {
                        continue;
                    }
                    BlockPos pos = target.add(dx, dy, dz);
                    if (!SpatialBehaviorHelper.isChunkLoaded(world, pos.getX(), pos.getZ())) {
                        return true;
                    }
                    BlockState state = world.getBlockState(pos);
                    if (state == null) {
                        return true;
                    }
                    if (!state.isAir() && !SpatialBehaviorHelper.isDecorativeCover(state)) {
                        return true;
                    }
                }
            }
        }
        return false;
    }

    static boolean inHeight(ServerWorld world, BlockPos pos) {
        return pos.getY() >= world.getBottomY() && pos.getY() < world.getTopY();
    }

    /** Map the pure cover enum to the vanilla block. */
    static Block coverBlock(VegetationEstablishment.Cover cover) {
        return switch (cover) {
            case NONE -> null;
            case SHORT_GRASS -> Blocks.SHORT_GRASS;
            case FERN -> Blocks.FERN;
            case OAK_SAPLING -> Blocks.OAK_SAPLING;
            case MOSS_CARPET -> Blocks.MOSS_CARPET;
        };
    }

    // ---------------------------------------------------------------------------------------------
    // Cadence and observable counters.
    // ---------------------------------------------------------------------------------------------

    private static boolean shouldEvaluate(String key, long now, ChunkPos pos) {
        Long next = nextEvaluationTick.get(key);
        if (next == null) {
            long jitter = Math.floorMod(
                VegetationEstablishment.candidateOffset(0L, pos.x, pos.z, 0, 0),
                VegetationEstablishment.EVALUATION_INTERVAL_TICKS);
            nextEvaluationTick.put(key, now + jitter);
            return false;
        }
        return now >= next;
    }

    private static String cooldownKey(ServerWorld world, ChunkPos pos) {
        return world.getRegistryKey().getValue() + ":" + pos.x + "," + pos.z;
    }

    private static void cleanupIfDue(long now) {
        if (lastCleanupTick != Long.MIN_VALUE
            && now - lastCleanupTick < CLEANUP_INTERVAL_TICKS) {
            return;
        }
        lastCleanupTick = now;
        nextEvaluationTick.entrySet().removeIf(
            entry -> entry.getValue() + CLEANUP_MARGIN_TICKS < now);
    }

    /** Observational counters for the performance report and live diagnosis. */
    public static Map<String, Object> runtimeSnapshot() {
        Map<String, Object> snapshot = new LinkedHashMap<>();
        snapshot.put("ecological_vegetation_evaluations", evaluations);
        snapshot.put("ecological_vegetation_plans", plans);
        snapshot.put("ecological_vegetation_placements", placements);
        snapshot.put("ecological_vegetation_skipped_occupied", skippedOccupied);
        snapshot.put("ecological_vegetation_skipped_unsafe", skippedUnsafe);
        snapshot.put("ecological_vegetation_skipped_unsupported", skippedUnsupported);
        snapshot.put("ecological_vegetation_missing_local_state", missingLocalState);
        snapshot.put("ecological_vegetation_nanos_total", nanosTotal);
        snapshot.put("ecological_vegetation_nanos_max", nanosMax);
        snapshot.put("ecological_vegetation_us_mean", evaluations == 0 ? 0.0
            : (nanosTotal / 1000.0) / evaluations);
        snapshot.put("ecological_vegetation_us_max", nanosMax / 1000.0);
        snapshot.put("ecological_vegetation_cooldown_entries", nextEvaluationTick.size());
        return snapshot;
    }

    /** Test/diagnostic reset. Does not touch world blocks or ecological state. */
    public static void resetDiagnostics() {
        nextEvaluationTick.clear();
        lastCleanupTick = Long.MIN_VALUE;
        evaluations = 0;
        plans = 0;
        placements = 0;
        skippedOccupied = 0;
        skippedUnsafe = 0;
        skippedUnsupported = 0;
        missingLocalState = 0;
        nanosTotal = 0;
        nanosMax = 0;
    }
}
