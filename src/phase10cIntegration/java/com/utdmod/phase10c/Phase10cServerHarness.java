package com.utdmod.phase10c;

import com.google.gson.Gson;
import com.google.gson.JsonObject;
import com.utdmod.interpretation.ChunkInterpretation;
import com.utdmod.interpretation.SubstrateSemantics;
import com.utdmod.marl.MarlSkeletonConfig;
import com.utdmod.marl.MarlSkeletonService;
import com.utdmod.marl.phase10.Phase10ObservationConfig;
import com.utdmod.marl.phase10.Phase10PolicyModel;
import com.utdmod.marl.phase10.Phase10ReciprocalRuntime;
import com.utdmod.marl.phase10.Phase10Telemetry;
import com.utdmod.tension.ChunkTensionData;
import net.fabricmc.api.ModInitializer;
import net.fabricmc.fabric.api.event.lifecycle.v1.ServerLifecycleEvents;
import net.fabricmc.fabric.api.event.lifecycle.v1.ServerTickEvents;
import net.minecraft.entity.EntityType;
import net.minecraft.entity.EquipmentSlot;
import net.minecraft.entity.mob.MobEntity;
import net.minecraft.item.ItemStack;
import net.minecraft.item.Items;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.world.ServerWorld;
import net.minecraft.util.math.BlockPos;
import net.minecraft.util.math.ChunkPos;
import net.minecraft.world.World;
import net.minecraft.world.GameRules;
import net.minecraft.block.Blocks;

import java.io.BufferedWriter;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.StandardOpenOption;
import java.util.ArrayList;
import java.util.List;
import java.util.UUID;

/** Server-only driver for real entity, production actuator, scheduler and runtime paths. */
public final class Phase10cServerHarness implements ModInitializer {
    private static final Gson GSON = new Gson();
    private static final List<double[]> CUES = parseCues(System.getProperty(
        "utd.phase10.cues", "0.2,0.2;0.2,0.9;0.9,0.2;0.9,0.9"));
    private static final Path ARTIFACT_DIR = Path.of(System.getProperty(
        "utd.phase10.artifactDir", "build/phase10c-server-artifacts")).toAbsolutePath();

    private MinecraftServer server;
    private ServerWorld world;
    private MobEntity agentA;
    private MobEntity agentB;
    private double originX, originY, originZ;
    private int cueIndex;
    private long episodeStart;
    private String episodeId;
    private String candidateId;
    private Path candidatePath;
    private String candidateHash;
    private int lastStage = -1;
    private BufferedWriter trace;
    private boolean finished;

    @Override public void onInitialize() {
        if (!Boolean.getBoolean("utd.phase10.integration")) return;
        ServerLifecycleEvents.SERVER_STARTED.register(this::start);
        ServerTickEvents.END_SERVER_TICK.register(this::tick);
        ServerLifecycleEvents.SERVER_STOPPING.register(ignored -> closeTrace());
    }

    private void start(MinecraftServer running) {
        server = running;
        try {
            candidatePath = Path.of(required("utd.phase10.candidatePath")).toAbsolutePath().normalize();
            candidateHash = required("utd.phase10.candidateSha256");
            if (!Files.isRegularFile(candidatePath)) throw new IllegalStateException("candidate missing: " + candidatePath);
            candidateId = Phase10PolicyModel.loadVerified(candidatePath, candidateHash).modelId();
            String requestedCandidateId = System.getProperty("utd.phase10.candidateId", "");
            if (!requestedCandidateId.isBlank() && !requestedCandidateId.equals(candidateId)) {
                throw new IllegalStateException("candidate id mismatch requested=" + requestedCandidateId
                    + " artifact=" + candidateId);
            }

            // Only this isolated server opts in. The ordinary packaged defaults stay disabled.
            MarlSkeletonConfig.enabled = true;
            MarlSkeletonConfig.policyMode = MarlSkeletonConfig.MODE_PHASE10;
            MarlSkeletonConfig.decisionCooldownTicks = 0;
            MarlSkeletonConfig.maxEntitiesPerChunk = 16;
            Phase10ObservationConfig.modelPath = candidatePath.toString();
            Phase10ObservationConfig.modelSha256 = candidateHash;
            Phase10ObservationConfig.ordinaryEnabled = true;
            Phase10ObservationConfig.substrateEnabled = true;
            Phase10ObservationConfig.ledgerEnabled = true;
            var controller = MarlSkeletonService.controller();
            if (!controller.isPhase10()) throw new IllegalStateException("Phase 10 controller did not load");

            world = server.getOverworld();
            world.getGameRules().get(GameRules.DO_MOB_SPAWNING).set(false, server);
            world.getGameRules().get(GameRules.DO_DAYLIGHT_CYCLE).set(false, server);
            world.setTimeOfDay(13000L);
            BlockPos spawn = world.getSpawnPos();
            ChunkPos spawnChunk = new ChunkPos(spawn);
            originX = spawnChunk.getStartX() + 8.0;
            originZ = spawnChunk.getStartZ() + 8.0;
            // The server's intentionally empty flat preset has no natural surface. Build the
            // actual navigation pad at a fixed, safely in-range world elevation instead.
            originY = 64.0;
            prepareTestPad();
            agentA = createSkeleton(originX - 2.0, originY, originZ);
            agentB = createSkeleton(originX + 2.0, originY, originZ);
            Files.createDirectories(ARTIFACT_DIR);
            trace = Files.newBufferedWriter(ARTIFACT_DIR.resolve("server_episode_trace.jsonl"),
                StandardCharsets.UTF_8, StandardOpenOption.CREATE, StandardOpenOption.TRUNCATE_EXISTING);
            record("server_started", "server lifecycle callback; isolated dedicated server", null);
            record("agent_spawned", "A", agentA.getUuid());
            record("agent_spawned", "B", agentB.getUuid());
            startEpisode(candidateId, candidatePath, candidateHash);
        } catch (Throwable failure) {
            fail("HARNESS_START_FAILED:" + failure, failure);
        }
    }

    private void prepareTestPad() {
        int cx = Math.floorDiv((int)Math.floor(originX), 16);
        int cz = Math.floorDiv((int)Math.floor(originZ), 16);
        for (int x = cx - 2; x <= cx + 2; x++) for (int z = cz - 2; z <= cz + 2; z++) {
            world.setChunkForced(x, z, true);
        }
        int bx = (int)Math.floor(originX), bz = (int)Math.floor(originZ), floorY = (int)Math.floor(originY) - 1;
        for (int x = bx - 20; x <= bx + 20; x++) for (int z = bz - 20; z <= bz + 20; z++) {
            world.setBlockState(new BlockPos(x, floorY, z), Blocks.STONE.getDefaultState(), 3);
            for (int y = floorY + 1; y <= floorY + 3; y++) {
                world.setBlockState(new BlockPos(x, y, z), Blocks.AIR.getDefaultState(), 3);
            }
        }
    }

    private MobEntity createSkeleton(double x, double y, double z) {
        MobEntity mob = EntityType.SKELETON.create(world);
        if (mob == null) throw new IllegalStateException("Minecraft did not create skeleton entity");
        mob.refreshPositionAndAngles(x, y, z, 0.0f, 0.0f);
        mob.equipStack(EquipmentSlot.MAINHAND, new ItemStack(Items.BOW));
        mob.setPersistent();
        if (!world.spawnEntity(mob)) throw new IllegalStateException("Minecraft rejected skeleton spawn");
        return mob;
    }

    private void startEpisode(String candidateId, Path path, String hash) {
        if (cueIndex >= CUES.size()) {
            record("test_completed", "all configured balanced FULL episodes completed", null);
            finished = true;
            server.stop(false);
            return;
        }
        reposition(agentA, originX - 2.0, originY, originZ);
        reposition(agentB, originX + 2.0, originY, originZ);
        double[] cue = CUES.get(cueIndex);
        String id = "phase10c-server-seed-" + (9100 + cueIndex);
        var activation = MarlSkeletonService.activateReciprocalExperiment(world, id,
            candidateId, path, hash, agentA.getUuid(), agentB.getUuid(), cue[0], cue[1],
            originX, originY, originZ, 16.0);
        if (!activation.active()) throw new IllegalStateException("activation refused: " + activation.reason());
        episodeId = activation.episodeId(); episodeStart = world.getTime(); lastStage = -1;
        record("episode_activated", "candidate=" + candidateId + " sha256=" + hash
            + " cueA=" + cue[0] + " cueB=" + cue[1], null);
    }

    private void tick(MinecraftServer current) {
        if (finished || current != server || world == null || episodeId == null) return;
        try {
            Phase10ReciprocalRuntime.Assignment assignmentA = Phase10ReciprocalRuntime.assignment(agentA.getUuid());
            Phase10ReciprocalRuntime.Assignment assignmentB = Phase10ReciprocalRuntime.assignment(agentB.getUuid());
            Phase10ReciprocalRuntime.Assignment assignment = assignmentA != null ? assignmentA : assignmentB;
            if (assignment != null && assignment.stageId() != lastStage) {
                MobEntity active = assignment.agentId().equals(agentA.getUuid()) ? agentA : agentB;
                record("stage_active", "stage=" + assignment.stageId() + " cue=" + assignment.privateCue()
                    + " agent=" + assignment.agentId(), active.getUuid());
                lastStage = assignment.stageId();
            }
            drive(agentA);
            drive(agentB);
            JsonObject terminal = terminalForEpisode(episodeId);
            if (terminal != null) {
                if (!"RECIPROCAL_EPISODE_COMPLETE".equals(terminal.get("event").getAsString())) {
                    throw new IllegalStateException("runtime aborted episode: " + terminal);
                }
                record("episode_complete", terminal.toString(), null);
                cueIndex++;
                startEpisode(candidateId, candidatePath, candidateHash);
            } else if (world.getTime() - episodeStart > 1200L) {
                Phase10ReciprocalRuntime.abortEpisode(episodeId, "HARNESS_TIMEOUT");
                throw new IllegalStateException("episode exceeded 1200 server ticks");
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
        try {
            JsonObject found = null;
            for (String line : Files.readAllLines(path, StandardCharsets.UTF_8)) {
                JsonObject event = GSON.fromJson(line, JsonObject.class);
                if (event != null && event.has("episode_id") && id.equals(event.get("episode_id").getAsString())
                    && event.has("event") && (event.get("event").getAsString().equals("RECIPROCAL_EPISODE_COMPLETE")
                    || event.get("event").getAsString().equals("RECIPROCAL_EPISODE_ABORTED"))) found = event;
            }
            return found;
        } catch (Exception failure) { throw new IllegalStateException("cannot read flushed runtime telemetry", failure); }
    }

    private void record(String type, String detail, UUID entity) {
        if (trace == null) return;
        try {
            JsonObject event = new JsonObject(); event.addProperty("event", type);
            event.addProperty("world_tick", world == null ? -1L : world.getTime());
            event.addProperty("episode_id", episodeId); event.addProperty("detail", detail);
            if (entity != null) event.addProperty("entity_uuid", entity.toString());
            if (agentA != null) event.addProperty("agent_a_uuid", agentA.getUuid().toString());
            if (agentB != null) event.addProperty("agent_b_uuid", agentB.getUuid().toString());
            trace.write(GSON.toJson(event)); trace.newLine(); trace.flush();
        } catch (Exception failure) { throw new IllegalStateException("trace write failed", failure); }
    }

    private static void reposition(MobEntity mob, double x, double y, double z) {
        mob.getNavigation().stop(); mob.refreshPositionAndAngles(x, y, z, 0.0f, 0.0f);
    }
    private void fail(String reason, Throwable failure) {
        try { record("test_failed", reason, null); } catch (RuntimeException ignored) {}
        System.err.println("PHASE10C_SERVER_HARNESS_FAILURE " + reason);
        failure.printStackTrace(System.err);
        finished = true;
        if (server != null) server.stop(false);
    }
    private void closeTrace() {
        if (trace != null) try { trace.flush(); trace.close(); } catch (Exception ignored) {}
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
}
