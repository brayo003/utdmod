package com.utdmod.marl.phase9;

import com.utdmod.config.UTDConfig;
import com.utdmod.core.TensionTraceClock;
import com.utdmod.marl.SkeletonAction;
import com.utdmod.marl.comm.ContributionKind;
import com.utdmod.marl.comm.SkeletonContributionConfig;
import com.utdmod.marl.comm.SkeletonContributionPayload;
import com.utdmod.marl.comm.SkeletonContributionService;
import com.utdmod.tension.ChunkTensionData;
import net.minecraft.SharedConstants;
import net.minecraft.server.world.ServerWorld;
import net.minecraft.util.math.ChunkPos;
import net.minecraft.world.PersistentStateManager;
import net.minecraft.world.World;
import sun.misc.Unsafe;

import java.io.File;
import java.lang.reflect.Field;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Random;
import java.util.UUID;
import java.util.concurrent.atomic.AtomicLong;

/**
 * Phase 9 headless multi-agent environment. All substrate evolution, contribution
 * processing, ledger lifecycle, publication and observation sampling use the production
 * Java classes (ChunkTensionData, SubstrateEventSink via SkeletonContributionService,
 * Phase9ObservationAdapter). No UTD equation is reimplemented here.
 *
 * <p>Task: sender A observes a hidden target side (east/west) through its ordinary
 * observation contract. Its selected action moves its chunk position toward the chosen
 * side; its resulting position drives a bounded skeleton contribution through the
 * authoritative sink. The substrate integrates and publishes; receiver B observes the
 * published substrate/ledger through the Phase 9 85-D observation. B has no ordinary
 * access to the hidden side and receives a task reward for selecting the matching
 * direction action. There is no direct agent-to-agent channel.
 */
public final class Phase9Environment {
    public static final String[] CONDITIONS = {
        "FULL", "ORDINARY_ONLY", "LEDGER_ONLY", "SUBSTRATE_ONLY", "SUBSTRATE_DISABLED",
        "SPATIALLY_SCRAMBLED", "SPATIAL_REVERSAL", "FROZEN_SUBSTRATE", "EXPIRY_DECAY"
    };
    public static final String[] LAYOUTS = {"default", "translated", "rotated"};

    public static final int ACTION_APPROACH = SkeletonAction.APPROACH.id();
    public static final int ACTION_RETREAT = SkeletonAction.RETREAT.id();

    private static boolean bootstrapped;
    private static File tempRoot;
    private static final AtomicLong WORLD_TIME_SEQ = new AtomicLong();

    private final String condition;
    private final String layout;
    private final long seed;
    private final int delaySteps;
    private final UUID senderId = UUID.fromString("00000000-0000-0000-0000-0000000000A1");
    private final UUID receiverId = UUID.fromString("00000000-0000-0000-0000-0000000000B2");
    private final HeadlessWorld world;
    private final ChunkTensionData data;
    private final int bx, bz;
    private final List<ChunkPos> candidates;
    private final int hiddenBit;
    private long tick;
    private int epoch;
    private Phase9Observation senderObservation;
    private boolean stepped;
    private int senderChunkX;
    private int senderChunkZ;
    private final int startSenderChunkX;
    private final int startSenderChunkZ;
    private long lastPublishedEpoch;
    private long lastPublishedTick;
    private boolean senderStepped;
    private boolean receiverStepped;
    private int pendingAAction;
    private int pendingSenderChunkX;
    private int pendingSenderChunkZ;
    private boolean pendingMoved;
    private boolean pendingApplied;
    private long pendingLedgerId;
    private double[] pendingAObs;
    private Phase9Observation pendingBObs;

    public Phase9Environment(String condition, String layout, long seed, int delaySteps)
        throws Exception {
        ensureBootstrap();
        if (!List.of(CONDITIONS).contains(condition)) {
            throw new IllegalArgumentException("unknown condition " + condition);
        }
        if (!List.of(LAYOUTS).contains(layout)) {
            throw new IllegalArgumentException("unknown layout " + layout);
        }
        this.condition = condition;
        this.layout = layout;
        this.seed = seed;
        this.delaySteps = Math.max(0, delaySteps);
        this.hiddenBit = hiddenBitFor(seed);
        if ("translated".equals(layout)) {
            bx = 7; bz = -5;
        } else if ("rotated".equals(layout)) {
            bx = -4; bz = 9;
        } else {
            bx = 0; bz = 0;
        }
        startSenderChunkX = bx;
        startSenderChunkZ = bz;
        senderChunkX = bx;
        senderChunkZ = bz;
        File dir = new File(tempRoot(),
            "env-" + ProcessHandle.current().pid() + "-" + System.nanoTime());
        if (!dir.isDirectory() && !dir.mkdirs() && !dir.isDirectory()) {
            throw new IllegalStateException("cannot create temp dir " + dir);
        }
        data = new ChunkTensionData();
        PersistentStateManager manager = new PersistentStateManager(dir, null);
        manager.set("chunk_tension_data", data);
        world = HeadlessWorld.create(manager);
        world.worldTime = WORLD_TIME_SEQ.incrementAndGet() * 100000L;
        candidates = new ArrayList<>();
        for (int dx = -2; dx <= 2; dx++) {
            for (int dz = -2; dz <= 2; dz++) {
                candidates.add(new ChunkPos(bx + dx, bz + dz));
            }
        }
        SkeletonContributionConfig.reset();
        SkeletonContributionConfig.setEnabled(true);
        SkeletonContributionConfig.setPropagationEnabled(true);
        SkeletonContributionConfig.setPropagationMaxHops(1);
        SkeletonContributionConfig.setPropagationDecay(0.5);
        SkeletonContributionConfig.setDecayFactor(0.85);
        SkeletonContributionConfig.setImpulseScale(0.5);
        SkeletonContributionConfig.setCooldownTicks(0);
        SkeletonContributionConfig.setTtlTicks("EXPIRY_DECAY".equals(condition) ? 60 : 100);
        SkeletonContributionService.resetForTests();
        UTDConfig.modalEnabled = false;
        // Initial publication so Phase9ObservationAdapter has a committed epoch.
        tick = 4L;
        world.worldTime += tick;
        TensionTraceClock.setServerTick(tick);
        data.integrateAllSubstrateStates(world, candidates);
        epoch = 1;
        lastPublishedEpoch = data.getPublishedEpochId();
        lastPublishedTick = data.getPublishedTick();
        senderObservation = sampleSender();
    }

    private static int hiddenBitFor(long seed) {
        long z = seed + 0x9E3779B97F4A7C15L;
        z = (z ^ (z >>> 30)) * 0xBF58476D1CE4E5B9L;
        z = (z ^ (z >>> 27)) * 0x94D049BB133111EBL;
        z = z ^ (z >>> 31);
        return (int) (z & 1L);
    }

    public static synchronized void ensureBootstrap() throws Exception {
        if (bootstrapped) return;
        SharedConstants.createGameVersion();
        Field initialized = net.minecraft.Bootstrap.class.getDeclaredField("initialized");
        initialized.setAccessible(true);
        initialized.setBoolean(null, true);
        bootstrapped = true;
    }

    private static synchronized File tempRoot() {
        if (tempRoot == null) {
            tempRoot = new File(System.getProperty("java.io.tmpdir"),
                "utd-phase9-" + ProcessHandle.current().pid());
            if (!tempRoot.isDirectory() && !tempRoot.mkdirs() && !tempRoot.isDirectory()) {
                throw new IllegalStateException("cannot create temp root " + tempRoot);
            }
        }
        return tempRoot;
    }

    private static Unsafe unsafe() throws Exception {
        Field f = Unsafe.class.getDeclaredField("theUnsafe");
        f.setAccessible(true);
        return (Unsafe) f.get(null);
    }

    static final class HeadlessWorld extends ServerWorld {
        @SuppressWarnings("unused")
        HeadlessWorld() {
            super(null, null, null, null, null, null, null, false, 0L, List.of(), false, null);
            throw new AssertionError("constructor-bypassed");
        }
        private PersistentStateManager manager;
        private long worldTime;
        static HeadlessWorld create(PersistentStateManager manager) throws Exception {
            HeadlessWorld w = (HeadlessWorld) unsafe().allocateInstance(HeadlessWorld.class);
            w.manager = manager;
            return w;
        }
        @Override public boolean isChunkLoaded(int x, int z) { return true; }
        @Override public PersistentStateManager getPersistentStateManager() { return manager; }
        @Override public net.minecraft.registry.RegistryKey<World> getRegistryKey() { return World.OVERWORLD; }
        @Override public long getTime() { return worldTime; }
    }

    private double[] senderCombatFeatures() {
        double[] f = new double[Phase9ObservationContract.ORDINARY_DIMENSION];
        // Ordinary sensor contract consistent with Phase2CombatFeatures semantics: a target
        // at +8 blocks (east, hiddenBit=0) or -8 blocks (west, hiddenBit=1).
        double dx = hiddenBit == 0 ? 8.0 : -8.0;
        f[0] = 1.0;                    // has_target
        f[1] = 1.0;                    // target_valid
        f[2] = 8.0 / 32.0;             // distance_norm
        f[3] = dx / 32.0;              // rel_dx_norm  (cue sign)
        f[4] = 0.0;                    // rel_dz_norm
        f[5] = 1.0;                    // has_los
        f[6] = 1.0;                    // has_bow
        f[7] = 0.0;                    // vanilla_using_item
        f[8] = 1.0;                    // navigation_available
        f[9] = 0.0;                    // vanilla_owns_navigation
        f[10] = 1.0;                   // decision_ready
        f[11] = 1.0;                   // fire_ready
        f[12] = 0.0;                   // fire_cooldown_frac
        f[13] = 1.0;                   // self_health_frac
        f[14] = 1.0;                   // target_health_frac
        f[15] = hiddenBit == 0 ? 1.0 : -1.0; // aim_alignment (redundant cue)
        f[16] = hiddenBit == 0 ? 1.0 : -1.0; // forward_x
        f[17] = 0.0;                   // forward_z
        return f;
    }

    private double[] receiverCombatFeatures() {
        // B has no direct ordinary access to the hidden side.
        return new double[Phase9ObservationContract.ORDINARY_DIMENSION];
    }

    private Phase9Observation sampleSender() {
        return Phase9ObservationAdapter.sample(data,
            senderChunkX, senderChunkZ, senderChunkX * 16.0 + 8.0,
            senderChunkZ * 16.0 + 8.0, tick, senderCombatFeatures(), senderId,
            Phase9Channels.FULL);
    }

    private Phase9Channels receiverChannels() {
        return switch (condition) {
            case "ORDINARY_ONLY" -> Phase9Channels.ORDINARY_ONLY;
            case "LEDGER_ONLY" -> Phase9Channels.LEDGER_ONLY;
            case "SUBSTRATE_ONLY" -> Phase9Channels.SUBSTRATE_ONLY;
            default -> Phase9Channels.FULL;
        };
    }

    private Phase9Observation sampleReceiver() {
        double ex = bx * 16.0 + 8.0;
        double ez = bz * 16.0 + 8.0;
        Phase9Observation base = Phase9ObservationAdapter.sample(data,
            bx, bz, ex, ez, tick, receiverCombatFeatures(), receiverId,
            receiverChannels());
        if ("SPATIALLY_SCRAMBLED".equals(condition)) {
            return transformSpatial(base, new int[]{0, 4, 3, 1, 2}); // E->S, W->N, N->E, S->W
        }
        if ("SPATIAL_REVERSAL".equals(condition)) {
            return transformSpatial(base, new int[]{0, 1, 2, 4, 3}); // swap W and E blocks
        }
        return base;
    }

    /** Experimental ablation transform over the published spatial block layout. */
    private static Phase9Observation transformSpatial(Phase9Observation obs, int[] blockMap) {
        double[] src = obs.features();
        double[] dst = new double[src.length];
        // Preserve ordinary features.
        System.arraycopy(src, 0, dst, 0, Phase9ObservationContract.ORDINARY_DIMENSION);
        // Substrate slice: 5 blocks x 6 features + 2 local position entries.
        double[] sub = new double[32];
        for (int b = 0; b < 5; b++) {
            int toBlock = blockMap[b];
            for (int f = 0; f < 6; f++) {
                sub[toBlock * 6 + f] = src[Phase9ObservationContract.SUBSTRATE_OFFSET + b * 6 + f];
            }
        }
        System.arraycopy(sub, 0, dst, Phase9ObservationContract.SUBSTRATE_OFFSET, 30);
        // Local position is invariant to spatial scrambling.
        dst[Phase9ObservationContract.SUBSTRATE_OFFSET + 30] = src[Phase9ObservationContract.SUBSTRATE_OFFSET + 30];
        dst[Phase9ObservationContract.SUBSTRATE_OFFSET + 31] = src[Phase9ObservationContract.SUBSTRATE_OFFSET + 31];
        // Presence bits are part of the substrate channel; permute cardinal bits, keep SELF.
        // Adapter sets presence for blocks using MinecraftObservationContract block order
        // SELF,N,S,W,E; map each destination bit to the source bit that maps into it.
        for (int b = 0; b < 5; b++) {
            int fromBlock = 0;
            for (int k = 0; k < 5; k++) if (blockMap[k] == b) fromBlock = k;
            dst[Phase9ObservationContract.PRESENCE_OFFSET + b] =
                src[Phase9ObservationContract.PRESENCE_OFFSET + fromBlock];
        }
        // Phase 9 30-D UTd channels: 5 blocks x 6 features.
        for (int b = 0; b < 5; b++) {
            int toBlock = blockMap[b];
            for (int f = 0; f < 6; f++) {
                dst[Phase9ObservationContract.UTD_OFFSET + toBlock * 6 + f] =
                    src[Phase9ObservationContract.UTD_OFFSET + b * 6 + f];
            }
        }
        return new Phase9Observation(obs.schemaId(), dst, obs.publishedEpochId(),
            obs.publishedTick(), obs.sampledServerTick(), obs.chunkX(), obs.chunkZ(),
            obs.entityX(), obs.entityZ(), obs.chunkPresenceMask(), obs.receiverId(),
            obs.channels(), obs.observedContributionIds());
    }

    public Map<String, Object> resetResult() {
        Map<String, Object> r = new LinkedHashMap<>();
        r.put("condition", condition);
        r.put("layout", layout);
        r.put("seed", seed);
        r.put("hidden_bit", hiddenBit);
        r.put("agent_a_id", senderId.toString());
        r.put("agent_b_id", receiverId.toString());
        r.put("observation_schema", Phase9ObservationContract.SCHEMA_ID);
        r.put("observation_dimension", Phase9ObservationContract.FULL_DIMENSION);
        r.put("a_obs", senderObservation.features());
        r.put("published_epoch", data.getPublishedEpochId());
        r.put("published_tick", data.getPublishedTick());
        r.put("sender_start_chunk", List.of(startSenderChunkX, startSenderChunkZ));
        r.put("receiver_chunk", List.of(bx, bz));
        return r;
    }

    public Map<String, Object> stepSender(int aAction) {
        if (senderStepped) throw new IllegalStateException("sender already stepped; reset required");
        if (aAction < 0 || aAction > 6) throw new IllegalArgumentException("a_action out of range " + aAction);
        senderStepped = true;
        pendingAAction = aAction;
        pendingAObs = senderObservation.features();
        int newChunkX = startSenderChunkX;
        int newChunkZ = startSenderChunkZ;
        if (aAction == ACTION_APPROACH) newChunkX += 1;
        else if (aAction == ACTION_RETREAT) newChunkX -= 1;
        senderChunkX = newChunkX;
        senderChunkZ = newChunkZ;
        pendingSenderChunkX = newChunkX;
        pendingSenderChunkZ = newChunkZ;
        pendingMoved = newChunkX != startSenderChunkX;

        long ledgerId = -1L;
        boolean applied = false;
        if (!"SUBSTRATE_DISABLED".equals(condition) && pendingMoved) {
            tick = 5L;
            world.worldTime += tick;
            TensionTraceClock.setServerTick(tick);
            int ttl = "EXPIRY_DECAY".equals(condition) ? 60 : 100;
            SkeletonContributionPayload payload = new SkeletonContributionPayload(
                senderId, "minecraft:skeleton", ContributionKind.TARGET_INFORMATION,
                new ChunkPos(pendingSenderChunkX, pendingSenderChunkZ), tick, tick + ttl,
                0.9, null);
            var result = SkeletonContributionService.submit(world, payload);
            applied = result.applied;
            ledgerId = result.ledgerId;
        } else {
            tick = 5L;
            world.worldTime += tick;
            TensionTraceClock.setServerTick(tick);
        }

        if ("FROZEN_SUBSTRATE".equals(condition)) {
            // Published snapshot remains frozen at the reset epoch.
        } else if ("EXPIRY_DECAY".equals(condition)) {
            data.integrateAllSubstrateStates(world, candidates);
            epoch++;
            for (int i = 0; i < 24; i++) {
                tick += 5L;
                world.worldTime += 5L;
                TensionTraceClock.setServerTick(tick);
                data.integrateAllSubstrateStates(world, candidates);
                epoch++;
            }
        } else {
            data.integrateAllSubstrateStates(world, candidates);
            epoch++;
            for (int i = 0; i < delaySteps; i++) {
                tick += 5L;
                world.worldTime += 5L;
                TensionTraceClock.setServerTick(tick);
                data.integrateAllSubstrateStates(world, candidates);
                epoch++;
            }
        }
        lastPublishedEpoch = data.getPublishedEpochId();
        lastPublishedTick = data.getPublishedTick();
        pendingApplied = applied;
        pendingLedgerId = ledgerId;
        pendingBObs = sampleReceiver();

        Map<String, Object> out = new LinkedHashMap<>();
        out.put("seed", seed);
        out.put("condition", condition);
        out.put("layout", layout);
        out.put("hidden_bit", hiddenBit);
        out.put("a_action", aAction);
        out.put("a_obs", pendingAObs);
        out.put("b_obs", pendingBObs.features());
        out.put("b_obs_schema", pendingBObs.schemaId());
        out.put("b_obs_published_epoch", pendingBObs.publishedEpochId());
        out.put("b_obs_published_tick", pendingBObs.publishedTick());
        out.put("b_obs_channels", pendingBObs.channels().label());
        out.put("b_obs_contribution_ids", pendingBObs.observedContributionIds());
        out.put("b_obs_ordinary_channel_enabled", pendingBObs.channels().ordinaryEnabled());
        out.put("b_obs_substrate_channel_enabled", pendingBObs.channels().substrateEnabled());
        out.put("b_obs_ledger_channel_enabled", pendingBObs.channels().ledgerEnabled());
        out.put("sender_chunk", List.of(pendingSenderChunkX, pendingSenderChunkZ));
        out.put("sender_moved", pendingMoved);
        out.put("receiver_chunk", List.of(bx, bz));
        out.put("contribution_applied", applied);
        out.put("contribution_ledger_id", ledgerId);
        out.put("published_epoch_id", data.getPublishedEpochId());
        out.put("published_tick", data.getPublishedTick());
        out.put("ledger_published_count", data.getSkeletonContributionLedger().publishedSize());
        out.put("ledger_expired_count", data.getSkeletonContributionLedger().expiredCount());
        out.put("work_tick", tick);
        out.put("diagnostics", diagnostics(pendingBObs));
        return out;
    }

    public Map<String, Object> stepReceiver(int bAction) {
        if (!senderStepped) throw new IllegalStateException("sender must step first");
        if (receiverStepped) throw new IllegalStateException("receiver already stepped");
        if (bAction < 0 || bAction > 6) throw new IllegalArgumentException("b_action out of range " + bAction);
        receiverStepped = true;
        int newChunkX = pendingSenderChunkX;
        int correct = hiddenBit == 0 ? ACTION_APPROACH : ACTION_RETREAT;
        boolean bCorrect = bAction == correct;
        boolean aCorrectSide = (hiddenBit == 0 && newChunkX == startSenderChunkX + 1)
            || (hiddenBit == 1 && newChunkX == startSenderChunkX - 1);
        double collectiveReward = bCorrect ? 1.0 : 0.0;
        double rewardA = 0.5 * collectiveReward + 0.5 * (aCorrectSide ? 1.0 : 0.0);
        double rewardB = collectiveReward;

        Map<String, Object> out = new LinkedHashMap<>();
        out.put("seed", seed);
        out.put("condition", condition);
        out.put("layout", layout);
        out.put("hidden_bit", hiddenBit);
        out.put("a_action", pendingAAction);
        out.put("b_action", bAction);
        out.put("correct_action", correct);
        out.put("b_correct", bCorrect);
        out.put("a_correct_side", aCorrectSide);
        out.put("reward_a", rewardA);
        out.put("reward_b", rewardB);
        out.put("collective_success", bCorrect);
        out.put("done", true);
        out.put("b_obs", pendingBObs.features());
        out.put("b_obs_schema", pendingBObs.schemaId());
        out.put("b_obs_published_epoch", pendingBObs.publishedEpochId());
        out.put("b_obs_published_tick", pendingBObs.publishedTick());
        out.put("b_obs_channels", pendingBObs.channels().label());
        out.put("b_obs_contribution_ids", pendingBObs.observedContributionIds());
        out.put("b_obs_ordinary_channel_enabled", pendingBObs.channels().ordinaryEnabled());
        out.put("b_obs_substrate_channel_enabled", pendingBObs.channels().substrateEnabled());
        out.put("b_obs_ledger_channel_enabled", pendingBObs.channels().ledgerEnabled());
        out.put("sender_chunk", List.of(pendingSenderChunkX, pendingSenderChunkZ));
        out.put("sender_moved", pendingMoved);
        out.put("receiver_chunk", List.of(bx, bz));
        out.put("contribution_applied", pendingApplied);
        out.put("contribution_ledger_id", pendingLedgerId);
        out.put("published_epoch_id", data.getPublishedEpochId());
        out.put("published_tick", data.getPublishedTick());
        out.put("ledger_published_count", data.getSkeletonContributionLedger().publishedSize());
        out.put("ledger_expired_count", data.getSkeletonContributionLedger().expiredCount());
        out.put("work_tick", tick);
        out.put("diagnostics", diagnostics(pendingBObs));
        return out;
    }

    public Map<String, Object> step(int aAction, int bAction) {
        Map<String, Object> s = stepSender(aAction);
        Map<String, Object> r = stepReceiver(bAction);
        r.put("a_obs", s.get("a_obs"));
        return r;
    }

    private Map<String, Object> diagnostics(Phase9Observation obs) {
        double[] f = obs.features();
        Map<String, Object> d = new LinkedHashMap<>();
        long epoch = obs.publishedEpochId();
        List<Double> blockTarget = new ArrayList<>();
        List<Double> blockActivation = new ArrayList<>();
        for (int b = 0; b < 5; b++) {
            blockTarget.add(f[Phase9ObservationContract.utdFeatureIndex(b, 4)]);
            blockActivation.add(f[Phase9ObservationContract.utdFeatureIndex(b, 0)]);
        }
        d.put("utd_block_target", blockTarget);
        d.put("utd_block_activation", blockActivation);
        d.put("b_obs_published_epoch", epoch);
        d.put("b_obs_contribution_ids", obs.observedContributionIds());
        return d;
    }

    public String condition() { return condition; }
    public int hiddenBit() { return hiddenBit; }
    public long publishedEpoch() { return data.getPublishedEpochId(); }
    public ChunkTensionData data() { return data; }
    public long tick() { return tick; }
    public int receiverChunkX() { return bx; }
    public int receiverChunkZ() { return bz; }
    public UUID receiverId() { return receiverId; }
    public UUID senderId() { return senderId; }
}
