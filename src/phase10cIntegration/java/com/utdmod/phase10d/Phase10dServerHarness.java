package com.utdmod.phase10d;

import com.google.gson.Gson;
import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import com.utdmod.interpretation.ChunkInterpretation;
import com.utdmod.interpretation.SubstrateSemantics;
import com.utdmod.marl.MarlSkeletonConfig;
import com.utdmod.marl.MarlSkeletonService;
import com.utdmod.marl.phase10.Phase10ExecutionTracker;
import com.utdmod.marl.phase10.Phase10ObservationConfig;
import com.utdmod.marl.phase10.Phase10PolicyModel;
import com.utdmod.marl.phase10.Phase10ReciprocalRuntime;
import com.utdmod.marl.phase10.Phase10Telemetry;
import com.utdmod.marl.comm.SkeletonContributionConfig;
import com.utdmod.marl.comm.SkeletonContributionService;
import com.utdmod.tension.ChunkTensionData;
import net.fabricmc.api.ModInitializer;
import net.fabricmc.fabric.api.event.lifecycle.v1.ServerLifecycleEvents;
import net.fabricmc.fabric.api.event.lifecycle.v1.ServerTickEvents;
import net.fabricmc.loader.api.FabricLoader;
import net.minecraft.block.BlockState;
import net.minecraft.entity.Entity;
import net.minecraft.entity.EntityType;
import net.minecraft.entity.EquipmentSlot;
import net.minecraft.entity.attribute.EntityAttributes;
import net.minecraft.entity.mob.MobEntity;
import net.minecraft.item.ItemStack;
import net.minecraft.item.Items;
import net.minecraft.registry.tag.BlockTags;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.world.ServerWorld;
import net.minecraft.util.math.BlockPos;
import net.minecraft.util.math.Box;
import net.minecraft.util.math.ChunkPos;
import net.minecraft.world.GameRules;
import net.minecraft.world.Heightmap;

import java.io.BufferedWriter;
import java.io.RandomAccessFile;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.StandardOpenOption;
import java.util.ArrayList;
import java.util.Comparator;
import java.util.List;
import java.util.UUID;

/**
 * Phase 10D dedicated-server harness for natural-terrain, production-path evaluation.
 *
 * <p>This runner does not edit terrain, place blocks, disable collision, clear vanilla
 * goals, teleport agents after actions, or fabricate stage evidence. It selects an open
 * natural chunk-center location, force-loads only the experiment's 9x9 candidate region,
 * spawns two persistent bow-holding skeletons at the selected natural surface, and
 * drives the existing production Phase 10 runtime and services.
 */
public final class Phase10dServerHarness implements ModInitializer {
    private static final Gson GSON = new Gson();
    private static final List<double[]> CUES = parseCues(System.getProperty(
        "utd.phase10d.cues", "0.2,0.2;0.2,0.9;0.9,0.2;0.9,0.9"));
    private static final Path ARTIFACT_DIR = Path.of(System.getProperty(
        "utd.phase10d.artifactDir", "build/phase10d-server-artifacts")).toAbsolutePath();
    private static final String RUN_ID = System.getProperty("utd.phase10d.runId", "phase10d-run");
    private static final String CONDITION = System.getProperty(
        "utd.phase10d.condition", "FULL");
    private static final boolean SINGLE_EPISODE = Boolean.parseBoolean(System.getProperty(
        "utd.phase10d.singleEpisode", "false"));
    private static final boolean SCAN_ONLY = Boolean.parseBoolean(System.getProperty(
        "utd.phase10d.scanOnly", "false"));
    private static final int SCAN_RADIUS = 20;

    private MinecraftServer server;
    private ServerWorld world;
    private MobEntity agentA;
    private MobEntity agentB;
    private double originX, originY, originZ;
    private int originChunkX, originChunkZ;
    private int cueIndex;
    private long episodeStart;
    private String episodeId;
    private String candidateId;
    private Path candidatePath;
    private String candidateHash;
    private int lastStage = -1;
    private BufferedWriter trace;
    private boolean finished;
    private boolean startPending;
    private boolean activationPending;
    private int activationDelayTicks;
    private int activationWaitTicks;
    private long telemetryPosition;
    private String telemetryPartial = "";
    private JsonObject lastTerminalForEpisode;
    private String rejectionReason;

    @Override public void onInitialize() {
        if (!Boolean.getBoolean("utd.phase10d.integration")) return;
        ServerLifecycleEvents.SERVER_STARTED.register(this::start);
        ServerTickEvents.END_SERVER_TICK.register(this::tick);
        ServerLifecycleEvents.SERVER_STOPPING.register(ignored -> closeTrace());
    }

    private void start(MinecraftServer running) {
        server = running;
        try {
            Files.createDirectories(ARTIFACT_DIR);
            trace = Files.newBufferedWriter(ARTIFACT_DIR.resolve("server_episode_trace.jsonl"),
                StandardCharsets.UTF_8, StandardOpenOption.CREATE, StandardOpenOption.TRUNCATE_EXISTING);
            candidatePath = Path.of(required("utd.phase10d.candidatePath")).toAbsolutePath().normalize();
            candidateHash = required("utd.phase10d.candidateSha256");
            if (!Files.isRegularFile(candidatePath)) throw new IllegalStateException("candidate missing: " + candidatePath);
            candidateId = Phase10PolicyModel.loadVerified(candidatePath, candidateHash).modelId();
            String requestedCandidateId = System.getProperty("utd.phase10d.candidateId", "");
            if (!requestedCandidateId.isBlank() && !requestedCandidateId.equals(candidateId)) {
                throw new IllegalStateException("candidate id mismatch requested=" + requestedCandidateId
                    + " artifact=" + candidateId);
            }

            MarlSkeletonConfig.enabled = true;
            MarlSkeletonConfig.policyMode = MarlSkeletonConfig.MODE_PHASE10;
            MarlSkeletonConfig.decisionCooldownTicks = 0;
            MarlSkeletonConfig.maxEntitiesPerChunk = 16;
            Phase10ObservationConfig.modelPath = candidatePath.toString();
            Phase10ObservationConfig.modelSha256 = candidateHash;
            Phase10ObservationConfig.ordinaryEnabled = true;
            Phase10ObservationConfig.substrateEnabled = true;
            Phase10ObservationConfig.ledgerEnabled = true;
            SkeletonContributionConfig.reset();
            SkeletonContributionConfig.setEnabled(true);
            SkeletonContributionConfig.setTtlTicks(1200);
            SkeletonContributionConfig.setDecayFactor(0.85);
            SkeletonContributionConfig.setImpulseScale(0.5);
            SkeletonContributionConfig.setCooldownTicks(0);
            SkeletonContributionConfig.setPropagationEnabled(false);
            SkeletonContributionConfig.setPropagationMaxHops(1);
            SkeletonContributionConfig.setPropagationDecay(0.5);
            SkeletonContributionConfig.setCoordinationEnabled(false);
            var controller = MarlSkeletonService.controller();
            if (!controller.isPhase10()) throw new IllegalStateException("Phase 10 controller did not load");

            world = server.getOverworld();
            world.getGameRules().get(GameRules.DO_MOB_SPAWNING).set(false, server);
            world.getGameRules().get(GameRules.DO_DAYLIGHT_CYCLE).set(false, server);
            world.setTimeOfDay(18000L);

            TerrainChoice choice = chooseOrigin(world);
            if (choice == null) {
                throw new IllegalStateException("NO_SUITABLE_NATURAL_TERRAIN_WITHIN_SCAN");
            }
            originChunkX = choice.cx;
            originChunkZ = choice.cz;
            originX = choice.x;
            originY = choice.y;
            originZ = choice.z;
            forceLoadExperimentRegion(originChunkX, originChunkZ);
            int naturalSurface = world.getTopY(Heightmap.Type.MOTION_BLOCKING_NO_LEAVES,
                (int)Math.floor(originX), (int)Math.floor(originZ));
            if (Math.abs(naturalSurface - originY) > 0.5) {
                throw new IllegalStateException("ORIGIN_SURFACE_CHANGED_AFTER_FORCE_LOAD expected="
                    + originY + " actual=" + naturalSurface);
            }
            originY = naturalSurface;

            int removed = removePreexistingMobs();
            agentA = createSkeleton("A", originX, originY, originZ);
            agentB = createSkeleton("B", originX, originY, originZ);
            record("server_started", env("server started"), null);
            recordEnvironment(choice, removed);
            recordAgent("agent_spawned", "A", agentA);
            recordAgent("agent_spawned", "B", agentB);
            if (SCAN_ONLY) {
                record("scan_only_completed", env("terrain preflight completed without starting an episode"), null);
                finished = true;
                server.stop(false);
                return;
            }
            startPending = true;
        } catch (Throwable failure) {
            fail("HARNESS_START_FAILED:" + failure, failure);
        }
    }

    private JsonObject env(String message) {
        JsonObject o = new JsonObject();
        o.addProperty("message", message);
        o.addProperty("run_id", RUN_ID);
        o.addProperty("candidate_id", candidateId);
        o.addProperty("candidate_sha256", candidateHash);
        o.addProperty("condition", CONDITION);
        return o;
    }

    private void recordEnvironment(TerrainChoice choice, int removed) {
        JsonObject o = new JsonObject();
        o.addProperty("run_id", RUN_ID);
        o.addProperty("candidate_id", candidateId);
        o.addProperty("candidate_path", candidatePath.toString());
        o.addProperty("candidate_sha256", candidateHash);
        o.addProperty("condition", CONDITION);
        o.addProperty("world_name", world.getRegistryKey().getValue().toString());
        o.addProperty("level_name", world.getServer().getSaveProperties().getLevelName());
        o.addProperty("world_seed", world.getSeed());
        o.addProperty("difficulty", world.getDifficulty().name());
        o.addProperty("time_of_day", world.getTimeOfDay());
        o.addProperty("do_daylight_cycle", world.getGameRules().getBoolean(GameRules.DO_DAYLIGHT_CYCLE));
        o.addProperty("do_mob_spawning", world.getGameRules().getBoolean(GameRules.DO_MOB_SPAWNING));
        o.addProperty("do_weather_cycle", world.getGameRules().getBoolean(GameRules.DO_WEATHER_CYCLE));
        o.addProperty("weather_override", false);
        o.addProperty("artificial_blocks_placed", 0);
        o.addProperty("collision_disabled", false);
        o.addProperty("agent_ai_goals_cleared", false);
        o.addProperty("operator", "none");
        o.addProperty("operator_mode", "N/A (automated dedicated-server harness; no player client connected)");
        o.addProperty("minecraft_version", server.getVersion());
        o.addProperty("fabric_loader_version", FabricLoader.getInstance()
            .getModContainer("fabricloader").map(c -> c.getMetadata().getVersion().getFriendlyString()).orElse("unknown"));
        o.addProperty("utdmod_version", FabricLoader.getInstance()
            .getModContainer("utdmod").map(c -> c.getMetadata().getVersion().getFriendlyString()).orElse("unknown"));
        o.addProperty("force_loaded_experiment_region", "9x9 chunks centred on origin chunk");
        o.addProperty("removed_preexisting_mobs", removed);
        BlockPos spawn = world.getSpawnPos();
        o.add("world_spawn", vector(spawn.getX(), spawn.getY(), spawn.getZ()));
        o.add("origin", vector(originX, originY, originZ));
        o.add("origin_chunk", vector(originChunkX, originChunkZ, 0));
        o.addProperty("scan_radius_blocks", SCAN_RADIUS);
        o.addProperty("selected_terrain_height_range", choice.range);
        o.addProperty("selected_endpoint_max_delta", choice.endpointDelta);
        o.addProperty("selected_candidate_distance_chunks", choice.distanceChunks);
        o.addProperty("selected_block_under_origin", choice.groundBlock);
        o.addProperty("selected_obstructed_columns", choice.blockedColumns);
        o.addProperty("selected_near_fluid_columns", choice.nearFluid);
        o.addProperty("selection_rule",
            "natural terrain selection: solid non-tree ground, clear 2-block headroom at origin and all four "
                + "branch endpoints, no surface fluid within radius 6, terrain height range <=10, "
                + "and endpoint height delta <=5 across a 41x41 block scan; prefers flatter and open terrain");
        record("environment", o, null);
    }

    private int removePreexistingMobs() {
        Box box = new Box(originX - 48, world.getBottomY(), originZ - 48,
            originX + 48, world.getTopY(), originZ + 48);
        List<MobEntity> mobs = new ArrayList<>(world.getEntitiesByClass(MobEntity.class, box, e -> true));
        mobs.sort(Comparator.comparing(e -> e.getUuid().toString()));
        int removed = 0;
        for (MobEntity mob : mobs) {
            JsonObject o = new JsonObject();
            o.addProperty("run_id", RUN_ID);
            o.addProperty("uuid", mob.getUuidAsString());
            o.addProperty("type", mob.getType().toString());
            o.add("position", vector(mob.getX(), mob.getY(), mob.getZ()));
            record("preexisting_mob_removed", o, mob.getUuid());
            mob.discard();
            removed++;
        }
        return removed;
    }

    private TerrainChoice chooseOrigin(ServerWorld w) {
        ChunkPos spawnChunk = new ChunkPos(w.getSpawnPos());
        List<int[]> offsets = new ArrayList<>();
        for (int dx = -4; dx <= 4; dx++) {
            for (int dz = -4; dz <= 4; dz++) offsets.add(new int[]{dx, dz});
        }
        offsets.sort(Comparator.comparingInt(a -> Math.abs(a[0]) + Math.abs(a[1])));
        TerrainChoice best = null;
        int evaluated = 0;
        int rejected = 0;
        var diagnostics = new com.google.gson.JsonArray();
        for (int[] offset : offsets) {
            int cx = spawnChunk.x + offset[0];
            int cz = spawnChunk.z + offset[1];
            for (int gx = cx - 1; gx <= cx + 1; gx++) {
                for (int gz = cz - 1; gz <= cz + 1; gz++) w.getChunk(gx, gz);
            }
            rejectionReason = null;
            TerrainChoice choice = inspectCandidate(w, cx, cz, spawnChunk);
            evaluated++;
            JsonObject diag = new JsonObject();
            diag.addProperty("cx", cx);
            diag.addProperty("cz", cz);
            if (choice == null) {
                rejected++;
                diag.addProperty("accepted", false);
                diag.addProperty("reason", rejectionReason == null ? "unknown" : rejectionReason);
            } else {
                diag.addProperty("accepted", true);
                diag.addProperty("score", choice.score());
                diag.addProperty("range", choice.range);
                diag.addProperty("endpoint_delta", choice.endpointDelta);
                diag.addProperty("blocked", choice.blockedColumns);
                diag.addProperty("near_fluid", choice.nearFluid);
                diag.addProperty("y", choice.y);
            }
            diagnostics.add(diag);
            if (choice == null) continue;
            if (best == null || choice.score() < best.score()) best = choice;
        }
        JsonObject scan = new JsonObject();
        scan.addProperty("run_id", RUN_ID);
        scan.addProperty("candidates_evaluated", evaluated);
        scan.addProperty("candidates_rejected", rejected);
        scan.add("diagnostics", diagnostics);
        scan.addProperty("selected", best != null);
        if (best != null) {
            scan.add("origin", vector(best.x, best.y, best.z));
            scan.addProperty("height_range", best.range);
            scan.addProperty("endpoint_delta", best.endpointDelta);
            scan.addProperty("obstructed_columns", best.blockedColumns);
            scan.addProperty("near_fluid_columns", best.nearFluid);
            scan.addProperty("ground", best.groundBlock);
        }
        record("origin_scan", scan, null);
        return best;
    }

    private TerrainChoice inspectCandidate(ServerWorld w, int cx, int cz, ChunkPos spawnChunk) {
        int x = cx * 16 + 8;
        int z = cz * 16 + 8;
        ColumnInfo origin = groundColumn(w, x, z);
        if (origin == null) { rejectionReason = "origin_no_ground"; return null; }
        if (origin.fluid) { rejectionReason = "origin_fluid"; return null; }
        if (!origin.headroomClear) { rejectionReason = "origin_no_headroom"; return null; }
        int originFeetY = origin.groundY + 1;
        int minY = Integer.MAX_VALUE, maxY = Integer.MIN_VALUE;
        int blocked = 0;
        int nearFluid = 0;
        for (int dx = -SCAN_RADIUS; dx <= SCAN_RADIUS; dx++) {
            for (int dz = -SCAN_RADIUS; dz <= SCAN_RADIUS; dz++) {
                int bx = x + dx, bz = z + dz;
                ColumnInfo info = groundColumn(w, bx, bz);
                if (info == null) { rejectionReason = "scan_no_ground"; return null; }
                boolean near = Math.hypot(dx, dz) <= 6.0;
                if (info.fluid && near) { rejectionReason = "fluid_near"; return null; }
                if (info.fluid) nearFluid++;
                if (!info.fluid) {
                    minY = Math.min(minY, info.groundY);
                    maxY = Math.max(maxY, info.groundY);
                    if (maxY - minY > 10) { rejectionReason = "height_range_gt_10"; return null; }
                }
                if (!info.headroomClear) blocked++;
            }
        }
        int range = maxY - minY;
        int[][] endpointCoords = {
            {x + 16, z}, {x - 16, z}, {x, z + 16}, {x, z - 16}
        };
        int endpointDelta = 0;
        for (int[] ep : endpointCoords) {
            ColumnInfo info = groundColumn(w, ep[0], ep[1]);
            if (info == null) { rejectionReason = "endpoint_no_ground"; return null; }
            if (info.fluid) { rejectionReason = "endpoint_fluid"; return null; }
            if (!info.headroomClear) { rejectionReason = "endpoint_no_headroom"; return null; }
            endpointDelta = Math.max(endpointDelta, Math.abs((info.groundY + 1) - originFeetY));
        }
        if (endpointDelta > 5) { rejectionReason = "endpoint_delta_gt_5"; return null; }
        int dist = Math.abs(cx - spawnChunk.x) + Math.abs(cz - spawnChunk.z);
        return new TerrainChoice(cx, cz, x, originFeetY, z, range, endpointDelta, dist,
            blocked, nearFluid, origin.groundBlock);
    }

    private ColumnInfo groundColumn(ServerWorld w, int x, int z) {
        int top = w.getTopY(Heightmap.Type.WORLD_SURFACE, x, z);
        boolean fluidAbove = false;
        for (int y = top; y > w.getBottomY() + 1; y--) {
            BlockPos pos = new BlockPos(x, y, z);
            BlockState state = w.getBlockState(pos);
            if (state.isAir()) continue;
            if (!state.getFluidState().isEmpty()) { fluidAbove = true; continue; }
            if (state.isIn(BlockTags.LEAVES) || state.isIn(BlockTags.LOGS)) continue;
            if (!state.isSolidBlock(w, pos)) continue;
            boolean headroom = true;
            BlockState upper1 = w.getBlockState(new BlockPos(x, y + 1, z));
            BlockState upper2 = w.getBlockState(new BlockPos(x, y + 2, z));
            if (!upper1.getFluidState().isEmpty() || !upper1.getCollisionShape(w, new BlockPos(x, y + 1, z)).isEmpty()) headroom = false;
            if (!upper2.getFluidState().isEmpty() || !upper2.getCollisionShape(w, new BlockPos(x, y + 2, z)).isEmpty()) headroom = false;
            return new ColumnInfo(y, state.getBlock().toString(), fluidAbove, headroom);
        }
        return null;
    }

    private void forceLoadExperimentRegion(int cx, int cz) {
        for (int dx = -4; dx <= 4; dx++) {
            for (int dz = -4; dz <= 4; dz++) {
                world.setChunkForced(cx + dx, cz + dz, true);
            }
        }
        for (int dx = -4; dx <= 4; dx++) {
            for (int dz = -4; dz <= 4; dz++) {
                world.getChunk(cx + dx, cz + dz);
            }
        }
    }

    private MobEntity createSkeleton(String label, double x, double y, double z) {
        MobEntity mob = EntityType.SKELETON.create(world);
        if (mob == null) throw new IllegalStateException("Minecraft did not create skeleton entity");
        mob.refreshPositionAndAngles(x, y, z, 0.0f, 0.0f);
        mob.equipStack(EquipmentSlot.MAINHAND, new ItemStack(Items.BOW));
        var follow = mob.getAttributeInstance(EntityAttributes.GENERIC_FOLLOW_RANGE);
        if (follow != null) follow.setBaseValue(32.0);
        mob.setPersistent();
        mob.setAiDisabled(false);
        if (!world.spawnEntity(mob)) throw new IllegalStateException("Minecraft rejected skeleton spawn");
        return mob;
    }

    private void recordAgent(String event, String label, MobEntity mob) {
        JsonObject o = new JsonObject();
        o.addProperty("run_id", RUN_ID);
        o.addProperty("label", label);
        o.addProperty("uuid", mob.getUuidAsString());
        o.addProperty("type", mob.getType().toString());
        o.add("position", vector(mob.getX(), mob.getY(), mob.getZ()));
        o.add("chunk", vector(mob.getChunkPos().x, mob.getChunkPos().z, 0));
        o.addProperty("health", mob.getHealth());
        o.addProperty("max_health", mob.getMaxHealth());
        o.addProperty("mainhand", mob.getMainHandStack().getItem().toString());
        o.addProperty("persistent", mob.isPersistent());
        o.addProperty("ai_disabled", mob.isAiDisabled());
        o.addProperty("on_ground", mob.isOnGround());
        o.addProperty("navigation_available", mob.getNavigation() != null);
        o.addProperty("world", mob.getWorld().getRegistryKey().getValue().toString());
        record(event, o, mob.getUuid());
    }

    private void startEpisode() {
        if (cueIndex >= CUES.size()) {
            record("test_completed", env("all configured bound episodes finished"), null);
            finished = true;
            server.stop(false);
            return;
        }
        resetEpisodeState();
        reposition(agentA, originX, originY, originZ);
        reposition(agentB, originX, originY, originZ);
        activationPending = true;
        activationDelayTicks = 8;
        activationWaitTicks = 0;
    }

    /** Fresh per-episode runtime, substrate, contribution history and execution state. */
    private void resetEpisodeState() {
        Phase10ReciprocalRuntime.clearForTests();
        MarlSkeletonService.clear();
        Phase10ExecutionTracker.resetForTests();
        ChunkTensionData fresh = new ChunkTensionData();
        world.getPersistentStateManager().set("chunk_tension_data", fresh);
        fresh.initProductionScheduler(world, 1);
        com.utdmod.core.TensionManager.resetMetrics();
        SkeletonContributionService.resetForTests();
        telemetryPosition = 0L;
        telemetryPartial = "";
        lastTerminalForEpisode = null;
    }

    private void activatePendingEpisode() {
        if (!agentA.isAlive() || !agentB.isAlive()) {
            throw new IllegalStateException("experimental skeleton unavailable before activation");
        }
        if (!agentA.isOnGround() || !agentB.isOnGround()) {
            if (++activationWaitTicks > 80) {
                throw new IllegalStateException("agents did not settle onto natural terrain within 80 ticks");
            }
            activationDelayTicks = 1;
            return;
        }
        JsonObject pre = new JsonObject();
        pre.addProperty("run_id", RUN_ID);
        pre.addProperty("cue_index", cueIndex);
        pre.addProperty("cue_a", CUES.get(cueIndex)[0]);
        pre.addProperty("cue_b", CUES.get(cueIndex)[1]);
        pre.add("agent_a_position", vector(agentA.getX(), agentA.getY(), agentA.getZ()));
        pre.add("agent_b_position", vector(agentB.getX(), agentB.getY(), agentB.getZ()));
        record("episode_pre_activation", pre, null);
        double[] cue = CUES.get(cueIndex);
        String experimentId = "phase10d-" + RUN_ID + "-cue" + cueIndex;
        var activation = MarlSkeletonService.activateReciprocalExperiment(world, experimentId,
            candidateId, candidatePath, candidateHash, agentA.getUuid(), agentB.getUuid(),
            cue[0], cue[1], originX, originY, originZ, 16.0, CONDITION);
        if (!activation.active()) throw new IllegalStateException("activation refused: " + activation.reason());
        episodeId = activation.episodeId();
        episodeStart = world.getTime();
        lastStage = -1;
        lastTerminalForEpisode = null;
        telemetryPosition = 0L;
        telemetryPartial = "";
        JsonObject o = new JsonObject();
        o.addProperty("run_id", RUN_ID);
        o.addProperty("candidate_id", candidateId);
        o.addProperty("candidate_sha256", candidateHash);
        o.addProperty("condition", CONDITION);
        o.addProperty("cue_index", cueIndex);
        o.addProperty("cue_a", cue[0]);
        o.addProperty("cue_b", cue[1]);
        o.addProperty("origin_x", originX);
        o.addProperty("origin_y", originY);
        o.addProperty("origin_z", originZ);
        o.addProperty("world_seed", world.getSeed());
        record("episode_activated", o, null);
    }

    private void tick(MinecraftServer current) {
        if (finished || current != server || world == null) return;
        try {
            if (startPending) {
                if (world.getTime() < 5L) return;
                startPending = false;
                startEpisode();
                return;
            }
            if (activationPending) {
                if (--activationDelayTicks > 0) return;
                activationPending = false;
                activatePendingEpisode();
                return;
            }
            if (episodeId == null) return;
            Phase10ReciprocalRuntime.Assignment assignmentA = Phase10ReciprocalRuntime.assignment(agentA.getUuid());
            Phase10ReciprocalRuntime.Assignment assignmentB = Phase10ReciprocalRuntime.assignment(agentB.getUuid());
            Phase10ReciprocalRuntime.Assignment assignment = assignmentA != null ? assignmentA : assignmentB;
            if (assignment != null && assignment.stageId() != lastStage) {
                MobEntity active = assignment.agentId().equals(agentA.getUuid()) ? agentA : agentB;
                JsonObject o = new JsonObject();
                o.addProperty("run_id", RUN_ID);
                o.addProperty("stage_id", assignment.stageId());
                o.addProperty("cue", assignment.privateCue());
                o.addProperty("agent_uuid", assignment.agentId().toString());
                o.addProperty("agent_role", assignment.agentId().equals(agentA.getUuid()) ? "A" : "B");
                o.add("position", vector(active.getX(), active.getY(), active.getZ()));
                record("stage_active", o, active.getUuid());
                lastStage = assignment.stageId();
            }
            drive(agentA);
            drive(agentB);
            JsonObject terminal = terminalForEpisode(episodeId);
            if (terminal != null) {
                String terminalEvent = terminal.get("event").getAsString();
                JsonObject o = new JsonObject();
                o.addProperty("run_id", RUN_ID);
                o.addProperty("candidate_id", candidateId);
                o.addProperty("condition", CONDITION);
                o.addProperty("cue_index", cueIndex);
                o.addProperty("episode_id", episodeId);
                o.addProperty("terminal_event", terminalEvent);
                o.addProperty("elapsed_server_ticks", world.getTime() - episodeStart);
                o.add("runtime_terminal", terminal);
                if ("RECIPROCAL_EPISODE_COMPLETE".equals(terminalEvent)) {
                    record("episode_complete", o, null);
                } else {
                    record("episode_aborted_control", o, null);
                }
                cueIndex++;
                episodeId = null;
                if (SINGLE_EPISODE) {
                    finished = true;
                    record("test_completed", env("single configured bound episode finished"), null);
                    server.stop(false);
                } else {
                    startEpisode();
                }
            } else if (world.getTime() - episodeStart > 2000L) {
                Phase10ReciprocalRuntime.abortEpisode(episodeId, "HARNESS_EPISODE_TIMEOUT");
                JsonObject o = new JsonObject();
                o.addProperty("run_id", RUN_ID);
                o.addProperty("reason", "HARNESS_EPISODE_TIMEOUT");
                o.addProperty("elapsed_server_ticks", world.getTime() - episodeStart);
                record("episode_harness_timeout", o, null);
            }
        } catch (Throwable failure) {
            fail("HARNESS_EPISODE_FAILED:" + failure, failure);
        }
    }

    private void drive(MobEntity mob) {
        if (!mob.isAlive() || Phase10ReciprocalRuntime.assignment(mob.getUuid()) == null) return;
        ChunkPos chunk = mob.getChunkPos();
        ChunkTensionData data = ChunkTensionData.getServerState(world);
        var state = data.getSubstrateState(chunk);
        if (state == null) state = data.getOrCreateSubstrateState(chunk);
        var interpretation = new ChunkInterpretation(chunk, state, null,
            new SubstrateSemantics(0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0), null);
        MarlSkeletonService.actuateChunk(world, interpretation);
    }

    private JsonObject terminalForEpisode(String id) {
        Path path = Phase10Telemetry.outputPath();
        if (path == null || !Files.isRegularFile(path)) return null;
        try (RandomAccessFile raf = new RandomAccessFile(path.toFile(), "r")) {
            long length = raf.length();
            if (length < telemetryPosition) {
                telemetryPosition = 0L;
                telemetryPartial = "";
            }
            if (length > telemetryPosition) {
                int toRead = (int)Math.min(1_048_576L, length - telemetryPosition);
                byte[] buffer = new byte[toRead];
                raf.seek(telemetryPosition);
                int read = raf.read(buffer);
                if (read > 0) {
                    telemetryPosition += read;
                    String chunk = new String(buffer, 0, read, StandardCharsets.UTF_8);
                    String combined = telemetryPartial + chunk;
                    String[] lines = combined.split("\\n", -1);
                    telemetryPartial = lines[lines.length - 1];
                    for (int i = 0; i < lines.length - 1; i++) {
                        String line = lines[i].trim();
                        if (line.isEmpty()) continue;
                        JsonObject event = GSON.fromJson(line, JsonObject.class);
                        if (event != null && event.has("episode_id")
                            && id.equals(event.get("episode_id").getAsString())
                            && event.has("event")) {
                            String type = event.get("event").getAsString();
                            if ("RECIPROCAL_EPISODE_COMPLETE".equals(type)
                                || "RECIPROCAL_EPISODE_ABORTED".equals(type)) {
                                lastTerminalForEpisode = event;
                            }
                        }
                    }
                }
            }
        } catch (Exception failure) {
            throw new IllegalStateException("cannot read flushed runtime telemetry", failure);
        }
        return lastTerminalForEpisode;
    }

    private void record(String type, JsonElement detail, UUID entity) {
        if (trace == null) return;
        try {
            JsonObject event = new JsonObject();
            event.addProperty("event", type);
            event.addProperty("world_tick", world == null ? -1L : world.getTime());
            event.addProperty("run_id", RUN_ID);
            event.addProperty("candidate_id", candidateId);
            event.addProperty("condition", CONDITION);
            event.addProperty("episode_id", episodeId);
            if (detail != null) event.add("detail", detail);
            if (entity != null) event.addProperty("entity_uuid", entity.toString());
            if (agentA != null) event.addProperty("agent_a_uuid", agentA.getUuid().toString());
            if (agentB != null) event.addProperty("agent_b_uuid", agentB.getUuid().toString());
            trace.write(GSON.toJson(event));
            trace.newLine();
            trace.flush();
        } catch (Exception failure) {
            throw new IllegalStateException("trace write failed", failure);
        }
    }

    private static JsonObject vector(double a, double b, double c) {
        JsonObject o = new JsonObject();
        o.addProperty("x", a);
        o.addProperty("y", b);
        o.addProperty("z", c);
        return o;
    }

    private static void reposition(MobEntity mob, double x, double y, double z) {
        mob.getNavigation().stop();
        mob.setVelocity(0.0, 0.0, 0.0);
        mob.fallDistance = 0.0f;
        mob.refreshPositionAndAngles(x, y, z, 0.0f, 0.0f);
    }

    private void fail(String reason, Throwable failure) {
        try {
            JsonObject o = new JsonObject();
            o.addProperty("run_id", RUN_ID);
            o.addProperty("reason", reason);
            record("test_failed", o, null);
        } catch (RuntimeException ignored) {}
        System.err.println("PHASE10D_SERVER_HARNESS_FAILURE " + reason);
        failure.printStackTrace(System.err);
        finished = true;
        if (server != null) server.stop(false);
    }

    private void closeTrace() {
        if (trace != null) {
            try { trace.flush(); trace.close(); } catch (Exception ignored) {}
        }
    }

    private static String required(String key) {
        String value = System.getProperty(key);
        if (value == null || value.isBlank()) throw new IllegalStateException("missing JVM property " + key);
        return value;
    }

    private static List<double[]> parseCues(String raw) {
        List<double[]> result = new ArrayList<>();
        for (String pair : raw.split(";")) {
            String[] values = pair.split(",");
            if (values.length != 2) throw new IllegalArgumentException("expected semicolon-separated cue pairs");
            result.add(new double[]{Double.parseDouble(values[0]), Double.parseDouble(values[1])});
        }
        return result;
    }

    private record ColumnInfo(int groundY, String groundBlock,
                              boolean fluid, boolean headroomClear) {}

    private record TerrainChoice(int cx, int cz, int x, int y, int z,
                                 int range, int endpointDelta, int distanceChunks,
                                 int blockedColumns, int nearFluid, String groundBlock) {
        int score() {
            return range * 100_000 + endpointDelta * 10_000 + nearFluid * 1_000
                + blockedColumns * 100 + distanceChunks * 10;
        }
    }
}
