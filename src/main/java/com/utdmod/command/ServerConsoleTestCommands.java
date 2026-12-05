package com.utdmod.command;

import com.mojang.brigadier.arguments.IntegerArgumentType;
import com.mojang.brigadier.arguments.StringArgumentType;
import com.mojang.brigadier.context.CommandContext;
import com.utdmod.core.Region;
import com.utdmod.core.RegionManager;
import com.utdmod.core.TensionServerTick;
import com.utdmod.ecology.RegionEcologyManager;
import com.utdmod.ecology.RegionHistory;
import com.utdmod.experiment.harness.ServerSideMiningRunner;
import com.utdmod.interpretation.ChunkInterpretation;
import com.utdmod.interpretation.InterpretationService;
import com.utdmod.tension.ChunkTensionData;
import com.utdmod.tension.SpatialTrafficLedger;
import com.utdmod.tension.SubstrateState;
import net.fabricmc.fabric.api.command.v2.CommandRegistrationCallback;
import net.minecraft.server.command.CommandManager;
import net.minecraft.server.command.ServerCommandSource;
import net.minecraft.server.world.ServerWorld;
import net.minecraft.text.Text;
import net.minecraft.util.math.BlockPos;
import net.minecraft.util.math.ChunkPos;

import java.util.Comparator;
import java.util.LinkedHashMap;
import java.util.Map;

/**
 * Server console test commands for validation.
 *
 * <p>SYNTHETIC_INTERVENTION: {@code mine} and {@code walk} drive the production integration /
 * actuator pathways but do not represent genuine player events. They are used to validate the
 * downstream half of a pathway (substrate → actuator → world mutation) independently of the
 * Fabric event capture that a real player supplies.
 */
public final class ServerConsoleTestCommands {

    private ServerConsoleTestCommands() {}

    public static void register() {
        CommandRegistrationCallback.EVENT.register((dispatcher, registry, env) ->
            dispatcher.register(CommandManager.literal("utdserver")
                .requires(source -> source.hasPermissionLevel(2))
                .then(CommandManager.literal("mine")
                    .executes(ctx -> serverMine(ctx, "minecraft:stone", 64))
                    .then(CommandManager.argument("block", StringArgumentType.string())
                        .executes(ctx -> serverMine(ctx,
                            StringArgumentType.getString(ctx, "block"), 64))
                        .then(CommandManager.argument("count", IntegerArgumentType.integer(1, 1000))
                            .executes(ctx -> serverMine(ctx,
                                StringArgumentType.getString(ctx, "block"),
                                IntegerArgumentType.getInteger(ctx, "count"))))))
                .then(CommandManager.literal("walk")
                    .executes(ctx -> serverWalk(ctx, 2, 40))
                    .then(CommandManager.argument("passes", IntegerArgumentType.integer(1, 100))
                        .executes(ctx -> serverWalk(ctx,
                            IntegerArgumentType.getInteger(ctx, "passes"), 40))
                        .then(CommandManager.argument("length", IntegerArgumentType.integer(4, 256))
                            .executes(ctx -> serverWalk(ctx,
                                IntegerArgumentType.getInteger(ctx, "passes"),
                                IntegerArgumentType.getInteger(ctx, "length"))))))
                .then(CommandManager.literal("mineat")
                    .then(CommandManager.argument("cx", IntegerArgumentType.integer())
                        .then(CommandManager.argument("cz", IntegerArgumentType.integer())
                            .then(CommandManager.argument("block", StringArgumentType.string())
                                .then(CommandManager.argument("count", IntegerArgumentType.integer(1, 5000))
                                    .executes(ctx -> serverMineAt(ctx,
                                        IntegerArgumentType.getInteger(ctx, "cx"),
                                        IntegerArgumentType.getInteger(ctx, "cz"),
                                        StringArgumentType.getString(ctx, "block"),
                                        IntegerArgumentType.getInteger(ctx, "count"))))))))
                .then(CommandManager.literal("regions")
                    .executes(ServerConsoleTestCommands::printRegions))
                .then(CommandManager.literal("ecology")
                    .executes(ServerConsoleTestCommands::printEcologyRuntime))
                .then(CommandManager.literal("regioninfo")
                    .executes(ServerConsoleTestCommands::printRegionInfo))
                .then(CommandManager.literal("chunkinfo")
                    .then(CommandManager.argument("x", IntegerArgumentType.integer())
                        .then(CommandManager.argument("z", IntegerArgumentType.integer())
                            .executes(ctx -> printChunkInfo(ctx,
                                IntegerArgumentType.getInteger(ctx, "x"),
                                IntegerArgumentType.getInteger(ctx, "z"))))))
                .then(CommandManager.literal("coupling")
                    .executes(ctx -> printCoupling(ctx, null, null))
                    .then(CommandManager.argument("x", IntegerArgumentType.integer())
                        .then(CommandManager.argument("z", IntegerArgumentType.integer())
                            .executes(ctx -> printCoupling(ctx,
                                IntegerArgumentType.getInteger(ctx, "x"),
                                IntegerArgumentType.getInteger(ctx, "z"))))))
                .then(CommandManager.literal("perf")
                    .executes(ServerConsoleTestCommands::printPerf)
                    .then(CommandManager.literal("reset")
                        .executes(ServerConsoleTestCommands::resetPerf)))));
    }

    private static int serverMineAt(
        CommandContext<ServerCommandSource> ctx, int chunkX, int chunkZ, String block, int count) {
        ServerCommandSource source = ctx.getSource();
        ServerWorld world = source.getWorld();
        ChunkPos targetChunk = new ChunkPos(chunkX, chunkZ);

        ServerSideMiningRunner runner = new ServerSideMiningRunner(world, targetChunk, block, count);
        runner.start(null, TensionServerTick.getTickCounter());
        var outcome = runner.poll(TensionServerTick.getTickCounter());

        source.sendFeedback(() -> Text.literal(
            "[UTD Server] SYNTHETIC_INTERVENTION mineat chunk=" + chunkX + "," + chunkZ
                + " block=" + block + " mined=" + outcome.blocksMined
                + " status=" + outcome.status), true);
        return outcome.blocksMined;
    }

    private static int serverMine(
        CommandContext<ServerCommandSource> ctx, String block, int count) {
        ServerCommandSource source = ctx.getSource();
        ServerWorld world = source.getWorld();

        // Use chunk (0,0) for testing
        ChunkPos targetChunk = new ChunkPos(0, 0);

        ServerSideMiningRunner runner = new ServerSideMiningRunner(world, targetChunk, block, count);

        source.sendFeedback(() -> Text.literal(
            "[UTD Server] SYNTHETIC_INTERVENTION mining in chunk (0,0): " +
            count + " " + block + " blocks"), true);
        source.sendFeedback(() -> Text.literal(
            "[UTD Server] Mode: SYNTHETIC_INTERVENTION (not genuine player event)"), true);

        long startTick = world.getTime();
        runner.start(null, startTick);

        // Immediate completion
        var outcome = runner.poll(startTick);

        source.sendFeedback(() -> Text.literal(
            "[UTD Server] Mining complete. Blocks broken: " +
            outcome.blocksMined + " / " + count), true);

        if (outcome.blocksMined > 0) {
            source.sendFeedback(() -> Text.literal(
                "[UTD Server] Check logs for crystallization actuator output"), true);
        }

        return 1;
    }

    /**
     * Deposits a straight walked corridor into the production traversal ledger.
     *
     * <p>This exercises the persisted exposure → interpretation → GrassWearActuator →
     * block-mutation half of the movement pathway. It does not emit Fabric movement events;
     * a genuine player is still required to prove the capture half.
     */
    private static int serverWalk(CommandContext<ServerCommandSource> ctx, int passes, int length) {
        ServerCommandSource source = ctx.getSource();
        ServerWorld world = source.getWorld();
        BlockPos origin = BlockPos.ofFloored(source.getPosition());
        ChunkTensionData data = ChunkTensionData.getServerState(world);

        final double step = 0.5;
        Map<ChunkPos, Double> deposited = new LinkedHashMap<>();
        for (int pass = 0; pass < passes; pass++) {
            for (int direction = 1; direction >= -1; direction -= 2) {
                for (double travelled = 0.0; travelled <= length; travelled += step) {
                    ChunkPos chunk = new ChunkPos(BlockPos.ofFloored(
                        origin.getX() + direction * travelled, origin.getY(), origin.getZ()));
                    data.addTraversalExposure(chunk, direction * step, 0.0);
                    deposited.merge(chunk, step, Double::sum);
                }
            }
        }

        source.sendFeedback(() -> Text.literal(
            "[UTD Server] SYNTHETIC_INTERVENTION walk: passes=" + passes + " length=" + length
                + " axis=+X/-X origin=" + origin.toShortString()), true);
        for (Map.Entry<ChunkPos, Double> entry : deposited.entrySet()) {
            double exposure = data.getTraversalExposure(entry.getKey());
            ChunkInterpretation interpretation = InterpretationService.get(world, entry.getKey());
            double corridor = interpretation == null ? 0.0 : interpretation.semantics.corridorStrength;
            double road = interpretation == null ? 0.0 : interpretation.semantics.roadFormationTendency;
            boolean eligible = com.utdmod.field.GrassWearActuator.isPathEligible(
                corridor, road, null, exposure);
            source.sendFeedback(() -> Text.literal(String.format(
                "[UTD Server] chunk=%d,%d deposited=%.2f exposure=%.2f corridor=%.3e road=%.6f eligible=%s",
                entry.getKey().x, entry.getKey().z, entry.getValue(), exposure, corridor, road, eligible)), true);
        }
        source.sendFeedback(() -> Text.literal(
            "[UTD Server] Ledger injected; GrassWearActuator runs on the next integration step"), true);
        return deposited.size();
    }

    private static int printRegions(CommandContext<ServerCommandSource> ctx) {
        ServerCommandSource source = ctx.getSource();
        Map<Integer, RegionEcologyManager.EcologySnapshot> ecology =
            RegionEcologyManager.snapshotForPersistence();
        int count = 0;
        for (Region region : RegionManager.getRegions()) {
            RegionEcologyManager.EcologySnapshot snap = ecology.get(region.getIdentityId());
            RegionHistory history = snap == null ? new RegionHistory() : snap.history();
            final int stress = snap == null ? 0 : snap.stress();
            source.sendFeedback(() -> Text.literal(String.format(
                "[UTD-REGION] ephemeralId=%d identity=%d world=%s chunks=%d age=%d maturity=%.4f state=%s"
                    + " trees=%d mined=%d fires=%d structures=%d animals=%d crops=%d stress=%d",
                region.getId(), region.getIdentityId(), region.getWorldKey().getValue(),
                region.getChunkCount(), region.getAge(), region.getMaturity(), region.getState().name(),
                history.getTreesCut(), history.getBlocksMined(), history.getFiresStarted(),
                history.getStructuresBuilt(), history.getAnimalsKilled(), history.getCropsHarvested(),
                stress)), true);
            count++;
        }
        final int total = count;
        source.sendFeedback(() -> Text.literal("[UTD-REGION] total=" + total), true);
        return count;
    }

    /**
     * Read-only persistent-membership dump. {@code regions} reports counts; lifecycle and
     * persistence validation also need the exact chunk set so two regions cannot be confused.
     */
    private static int printRegionInfo(CommandContext<ServerCommandSource> ctx) {
        ServerCommandSource source = ctx.getSource();
        int count = 0;
        for (Region region : RegionManager.getRegions()) {
            StringBuilder members = new StringBuilder();
            region.getChunks().stream()
                .sorted(Comparator.comparingInt((ChunkPos p) -> p.x).thenComparingInt(p -> p.z))
                .forEach(p -> {
                    if (members.length() > 0) members.append(' ');
                    members.append(p.x).append(',').append(p.z);
                });
            final String membersText = members.toString();
            source.sendFeedback(() -> Text.literal(String.format(
                "[UTD-REGION-INFO] identity=%d world=%s chunks=%d age=%d maturity=%.4f"
                    + " state=%s centroid=%.2f,%.2f members=%s",
                region.getIdentityId(), region.getWorldKey().getValue(),
                region.getChunkCount(), region.getAge(), region.getMaturity(),
                region.getState().name(), region.getCentroidX(), region.getCentroidZ(),
                membersText)), true);
            count++;
        }
        final int total = count;
        source.sendFeedback(() -> Text.literal("[UTD-REGION-INFO] total=" + total), true);
        return count;
    }

    private static int printPerf(CommandContext<ServerCommandSource> ctx) {
        ServerCommandSource source = ctx.getSource();
        var tick = com.utdmod.diag.TickTimeProfiler.snapshot();
        source.sendFeedback(() -> Text.literal("[UTD-PERF] " + tick.toLine()), false);
        source.sendFeedback(() -> Text.literal("[UTD-PERF] "
            + com.utdmod.field.ResourceRegenerationActuator.ACTUATE_TIMING.snapshot().toLine()), false);
        source.sendFeedback(() -> Text.literal("[UTD-PERF] "
            + com.utdmod.field.ResourceRegenerationActuator.ORE_TIMING.snapshot().toLine()), false);
        source.sendFeedback(() -> Text.literal("[UTD-PERF] "
            + com.utdmod.field.ResourceRegenerationActuator.CROP_TIMING.snapshot().toLine()), false);
        source.sendFeedback(() -> Text.literal("[UTD-PERF] "
            + com.utdmod.field.ResourceRegenerationActuator.SURFACE_TIMING.snapshot().toLine()), false);
        return 1;
    }

    private static int resetPerf(CommandContext<ServerCommandSource> ctx) {
        com.utdmod.diag.TickTimeProfiler.reportAndMaybeReset(true);
        com.utdmod.field.ResourceRegenerationActuator.ACTUATE_TIMING.reset();
        com.utdmod.field.ResourceRegenerationActuator.ORE_TIMING.reset();
        com.utdmod.field.ResourceRegenerationActuator.CROP_TIMING.reset();
        com.utdmod.field.ResourceRegenerationActuator.SURFACE_TIMING.reset();
        ctx.getSource().sendFeedback(() -> Text.literal("[UTD-PERF] reset complete"), false);
        return 1;
    }

    private static int printEcologyRuntime(CommandContext<ServerCommandSource> ctx) {
        ServerCommandSource source = ctx.getSource();
        Map<String, Object> snapshot = RegionEcologyManager.runtimeSnapshot();
        StringBuilder line = new StringBuilder("[UTD-ECOLOGY]");
        for (Map.Entry<String, Object> entry : snapshot.entrySet()) {
            line.append(' ').append(entry.getKey()).append('=').append(entry.getValue());
        }
        source.sendFeedback(() -> Text.literal(line.toString()), false);

        for (Region region : RegionManager.getRegions()) {
            int identity = region.getIdentityId();
            var succession = RegionEcologyManager.successionState(identity);
            var history = RegionEcologyManager.historyState(identity);
            var breakdown = RegionEcologyManager.lastBreakdown(identity);
            String successionText = succession == null
                ? "none"
                : String.format("stage=%s degradation=%.4f ground=%.4f vegetation=%.4f"
                        + " regeneration=%.4f stability=%.4f lastTick=%d",
                    succession.stage(), succession.degradationProgress(),
                    succession.groundDisturbance(), succession.vegetationCondition(),
                    succession.regenerationPotential(), succession.ecologicalStability(),
                    succession.lastSuccessionUpdate());
            String historyText = history == null
                ? "none"
                : String.format("trees=%d mined=%d fire=%d built=%d killed=%d crops=%d",
                    history.getTreesCut(), history.getBlocksMined(), history.getFiresStarted(),
                    history.getStructuresBuilt(), history.getAnimalsKilled(),
                    history.getCropsHarvested());
            String breakdownText = breakdown == null
                ? "none"
                : String.format("F=%.4f M=%.4f B=%.4f C=%.4f H=%.4f A=%.4f total=%.4f",
                    breakdown.forestry(), breakdown.mining(), breakdown.fire(),
                    breakdown.construction(), breakdown.hunting(), breakdown.farming(),
                    breakdown.total());
            Double disturbance = RegionEcologyManager.lastDisturbance(identity);
            source.sendFeedback(() -> Text.literal(String.format(
                "[UTD-ECOLOGY-REGION] identity=%d id=%d state=%s chunks=%d meanT=%.4f"
                    + " maturity=%.4f age=%d stress=%d succession=%s history=%s"
                    + " lastDisturbance=%s dominant=%s breakdown=%s",
                identity, region.getId(), region.getState(), region.getChunkCount(),
                region.getMeanTension(), region.getMaturity(), region.getAge(),
                RegionEcologyManager.stressState(identity), successionText, historyText,
                disturbance == null ? "none" : String.format("%.4f", disturbance),
                RegionEcologyManager.lastDominant(identity), breakdownText)), false);
        }
        return 1;
    }

    /**
     * Read-only GM/GD/GS observability (G-02 / S2-C). Prints the three endogenous forcing values and
     * every ecological input they derive from for one chunk. No state is created or changed.
     */
    private static int printCoupling(CommandContext<ServerCommandSource> ctx, Integer x, Integer z) {
        ServerCommandSource source = ctx.getSource();
        ServerWorld world = source.getWorld();
        ChunkPos pos = (x == null || z == null)
            ? new ChunkPos(BlockPos.ofFloored(source.getPosition()))
            : new ChunkPos(x, z);
        Map<String, Object> diagnostics = RegionEcologyManager.couplingDiagnostics(world, pos);
        if (!Boolean.TRUE.equals(diagnostics.get("available"))) {
            source.sendFeedback(() -> Text.literal(String.format(
                "[UTD-COUPLING] chunk=%d,%d available=false (no local ecological unit)",
                pos.x, pos.z)), false);
            return 1;
        }
        source.sendFeedback(() -> Text.literal(String.format(
            "[UTD-COUPLING] chunk=%d,%d GM=%.6f GD=%.6f GS=%.6f"
                + " litter=%.6f soilMaturity=%.6f tree=%.6f shrub=%.6f"
                + " woodyStructure=%.6f habitatComplexity=%.6f environmentInitialized=%s",
            pos.x, pos.z,
            diagnostics.get("organicMemoryForcing"),
            diagnostics.get("structuralDepthForcing"),
            diagnostics.get("structuralResistanceForcing"),
            diagnostics.get("litter"), diagnostics.get("soilMaturity"),
            diagnostics.get("tree"), diagnostics.get("shrub"),
            diagnostics.get("woodyStructure"), diagnostics.get("habitatComplexity"),
            diagnostics.get("environmentInitialized"))), false);
        return 1;
    }

    private static int printChunkInfo(CommandContext<ServerCommandSource> ctx, int x, int z) {
        ServerCommandSource source = ctx.getSource();
        ServerWorld world = source.getWorld();
        ChunkPos pos = new ChunkPos(x, z);
        ChunkTensionData data = ChunkTensionData.getServerState(world);
        ChunkInterpretation interpretation = InterpretationService.get(world, pos);
        double corridor = interpretation == null ? 0.0 : interpretation.semantics.corridorStrength;
        double road = interpretation == null ? 0.0 : interpretation.semantics.roadFormationTendency;
        double exposure = data.getTraversalExposure(pos);
        double axisX = data.getTraversalAxisX(pos);
        double axisZ = data.getTraversalAxisZ(pos);
        boolean eligible = com.utdmod.field.GrassWearActuator.isPathEligible(
            corridor, road, null, exposure);
        Region region = RegionManager.getRegionForChunk(world, pos);
        String regionalIdentity = region == null ? "none" : String.valueOf(region.getIdentityId());
        String regionalState = region == null ? "" : (" state=" + region.getState().name());
        double localDisturbance = (data != null) ? data.getTraversalExposure(pos) : 0.0;
        source.sendFeedback(() -> Text.literal(String.format(
            "[UTD-CHUNK] chunk=%d,%d exposure=%.3f axisX=%.3f axisZ=%.3f corridor=%.3e road=%.6f"
                + " traversalThreshold=%.1f eligible=%s regionalIdentity=%s%s localDisturbance=%.3f",
            x, z, exposure, axisX, axisZ, corridor, road,
            com.utdmod.field.GrassWearActuator.TRAVERSAL_WEAR_THRESHOLD, eligible,
            regionalIdentity, regionalState, localDisturbance)), true);

        // Substrate field: missing state is reported as absent, never as zero.
        SubstrateState substrate = data.getSubstrateState(pos);
        if (substrate == null) {
            source.sendFeedback(() -> Text.literal(
                "[UTD-CHUNK-FIELD] absent (no substrate state for this chunk)"), false);
        } else {
            double t = com.utdmod.tension.SubstrateObservationModel.computeLocalTension(substrate);
            source.sendFeedback(() -> Text.literal(String.format(
                "[UTD-CHUNK-FIELD] A=%.6f M=%.6f D=%.6f B=%.6f S=%.6f T=%.6f",
                substrate.getActivation(), substrate.getMemory(), substrate.getFieldDepth(),
                substrate.getBaseline(), substrate.getStructuralResistance(), t)), false);
        }

        // Endogenous coupling observability (G-02): GM/GD/GS plus their ecological inputs.
        Map<String, Object> coupling = RegionEcologyManager.couplingDiagnostics(world, pos);
        if (Boolean.TRUE.equals(coupling.get("available"))) {
            source.sendFeedback(() -> Text.literal(String.format(
                "[UTD-CHUNK-COUPLING] GM=%.6f GD=%.6f GS=%.6f litter=%.6f soil=%.6f"
                    + " tree=%.6f shrub=%.6f habitat=%.6f",
                coupling.get("organicMemoryForcing"),
                coupling.get("structuralDepthForcing"),
                coupling.get("structuralResistanceForcing"),
                coupling.get("litter"), coupling.get("soilMaturity"),
                coupling.get("tree"), coupling.get("shrub"),
                coupling.get("habitatComplexity"))), false);
        } else {
            source.sendFeedback(() -> Text.literal(
                "[UTD-CHUNK-COUPLING] absent (no local ecological unit)"), false);
        }

        // Spatial road-wear ledger: per-cell stage, exposure/wear and sampler cursor (D2 proof).
        SpatialTrafficLedger ledger = data.getSpatialTraffic(pos);
        if (ledger == null) {
            source.sendFeedback(() -> Text.literal(
                "[UTD-CHUNK-SPATIAL] absent (no spatial traffic ledger)"), false);
        } else {
            StringBuilder cells = new StringBuilder("[UTD-CHUNK-SPATIAL]");
            for (int i = 0; i < SpatialTrafficLedger.CELLS; i++) {
                double cellExposure = ledger.getExposure(i);
                double wear = ledger.getDurableWear(i);
                double effective = com.utdmod.field.RoadWearModel.effectiveValue(ledger, i);
                var stage = com.utdmod.field.RoadWearModel.stageFor(effective);
                cells.append(' ').append(i).append('=')
                    .append(stage).append(':')
                    .append(String.format("%.3f/%.3f", cellExposure, wear)).append(':')
                    .append(ledger.getSampleCursor(i));
            }
            source.sendFeedback(() -> Text.literal(cells.toString()), false);
        }

        if (region != null) {
            int identity = region.getIdentityId();
            var succession = RegionEcologyManager.successionState(identity);
            var breakdown = RegionEcologyManager.lastBreakdown(identity);
            String successionText = succession == null
                ? "none"
                : String.format("stage=%s degradation=%.4f ground=%.4f vegetation=%.4f"
                        + " regeneration=%.4f stability=%.4f",
                    succession.stage(), succession.degradationProgress(),
                    succession.groundDisturbance(), succession.vegetationCondition(),
                    succession.regenerationPotential(), succession.ecologicalStability());
            String breakdownText = breakdown == null
                ? "none"
                : String.format("F=%.4f M=%.4f B=%.4f C=%.4f H=%.4f A=%.4f",
                    breakdown.forestry(), breakdown.mining(), breakdown.fire(),
                    breakdown.construction(), breakdown.hunting(), breakdown.farming());
            source.sendFeedback(() -> Text.literal(String.format(
                "[UTD-CHUNK-ECO] identity=%d state=%s stress=%d succession=%s"
                    + " localUpdates=%d regionalUpdates=%d blocksApplied=%d"
                    + " dominant=%s breakdown=%s",
                identity, region.getState(), RegionEcologyManager.stressState(identity),
                successionText, RegionEcologyManager.getLocalSuccessionUpdates(),
                RegionEcologyManager.getRegionalSuccessionUpdates(),
                RegionEcologyManager.getBlocksApplied(),
                RegionEcologyManager.lastDominant(identity), breakdownText)), false);
        }
        return 1;
    }
}
