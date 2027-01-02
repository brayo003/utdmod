package com.utdmod.marl.phase10;

import static org.junit.jupiter.api.Assertions.*;

import com.utdmod.api.SubstrateEventSink;
import com.utdmod.config.UTDConfig;
import com.utdmod.core.TensionTraceClock;
import com.utdmod.marl.comm.ContributionKind;
import com.utdmod.marl.comm.SkeletonContributionConfig;
import com.utdmod.marl.comm.SkeletonContributionPayload;
import com.utdmod.marl.comm.SkeletonContributionService;
import com.utdmod.marl.phase9.Phase9Channels;
import com.utdmod.tension.ChunkTensionData;
import net.minecraft.SharedConstants;
import net.minecraft.server.world.ServerWorld;
import net.minecraft.util.math.ChunkPos;
import net.minecraft.world.PersistentStateManager;
import net.minecraft.world.World;
import org.junit.jupiter.api.AfterEach;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import sun.misc.Unsafe;

import java.io.File;
import java.lang.reflect.Field;
import java.nio.file.Files;
import java.util.List;
import java.util.UUID;

/** Runs production contribution, scheduler, published-ledger and observation services without Minecraft launch. */
class Phase10ProductionPublicationTest {
    private static final UUID SENDER = UUID.fromString("20000000-0000-0000-0000-000000000010");
    private static final UUID RECEIVER = UUID.fromString("20000000-0000-0000-0000-000000000020");
    private static boolean bootstrapped;
    private long previousTick;
    private boolean previousModal;

    private static synchronized void bootstrap() throws Exception {
        if (bootstrapped) return;
        SharedConstants.createGameVersion();
        Field initialized = net.minecraft.Bootstrap.class.getDeclaredField("initialized");
        initialized.setAccessible(true); initialized.setBoolean(null, true); bootstrapped = true;
    }
    private static Unsafe unsafe() throws Exception {
        Field field = Unsafe.class.getDeclaredField("theUnsafe");
        field.setAccessible(true); return (Unsafe) field.get(null);
    }
    private static final class WorldFixture extends ServerWorld {
        private PersistentStateManager manager;
        private long time;
        @SuppressWarnings("unused") WorldFixture() {
            super(null, null, null, null, null, null, null, false, 0L, List.of(), false, null);
            throw new AssertionError("constructor-bypassed");
        }
        static WorldFixture create(PersistentStateManager manager) throws Exception {
            WorldFixture world = (WorldFixture) unsafe().allocateInstance(WorldFixture.class);
            world.manager = manager; return world;
        }
        @Override public boolean isChunkLoaded(int x, int z) { return true; }
        @Override public PersistentStateManager getPersistentStateManager() { return manager; }
        @Override public net.minecraft.registry.RegistryKey<World> getRegistryKey() { return World.OVERWORLD; }
        @Override public long getTime() { return time; }
    }

    @BeforeEach void setUp() throws Exception {
        bootstrap(); previousTick = TensionTraceClock.getServerTick(); previousModal = UTDConfig.modalEnabled;
        UTDConfig.modalEnabled = false; SkeletonContributionConfig.reset();
        SkeletonContributionService.resetForTests();
    }
    @AfterEach void tearDown() {
        TensionTraceClock.setServerTick(previousTick); UTDConfig.modalEnabled = previousModal;
        SkeletonContributionConfig.reset(); SkeletonContributionService.resetForTests();
    }

    @Test void acceptedContributionIsInvisibleUntilProductionEpochPublishesIt() throws Exception {
        ChunkTensionData data = new ChunkTensionData();
        File dir = Files.createTempDirectory("phase10-production-publication-").toFile();
        PersistentStateManager manager = new PersistentStateManager(dir, null);
        manager.set("chunk_tension_data", data);
        WorldFixture world = WorldFixture.create(manager);
        ChunkPos source = new ChunkPos(0, 0);
        data.initProductionScheduler(world, 1);
        data.addInstantaneousImpulse(source, 0.2);
        var scheduler = data.getProductionScheduler();
        scheduler.onBoundary(5L);
        assertTrue(scheduler.runSlice(5L));
        assertTrue(data.getPublishedEpochId() > 0L);

        SkeletonContributionPayload payload = new SkeletonContributionPayload(SENDER,
            "minecraft:skeleton", ContributionKind.TARGET_INFORMATION,
            source, 6L, 200L, 0.9, null);
        SubstrateEventSink.ApplyResult accepted = SkeletonContributionService.submit(world, payload);
        assertTrue(accepted.applied);
        assertTrue(accepted.ledgerId > 0L);
        assertTrue(data.getPublishedSkeletonContributions(source).stream()
            .noneMatch(entry -> entry.ledgerId() == accepted.ledgerId));

        world.time = 10L;
        scheduler.onBoundary(10L);
        assertTrue(scheduler.runSlice(10L));
        long committedEpoch = data.getPublishedEpochId();
        var published = data.getPublishedSkeletonContributions(source).stream()
            .filter(entry -> entry.ledgerId() == accepted.ledgerId).findFirst().orElseThrow();
        assertTrue(published.isPublished());
        assertEquals(SENDER, published.contributorId());
        assertEquals(committedEpoch, published.epochId());

        double[] ordinary = new double[18];
        Phase10Observation receiver = Phase10ObservationAdapter.sample(data, 1, 0,
            24.0, 8.0, 11L, ordinary, RECEIVER, Phase9Channels.FULL,
            Phase10StageScheduler.B_RECEIVE_A);
        assertEquals(committedEpoch, receiver.publishedEpochId());
        assertTrue(receiver.observedContributionIds().contains(accepted.ledgerId));
        assertFalse(receiver.receiverId().equals(published.contributorId()));
    }
}
