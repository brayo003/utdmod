package com.utdmod.event;

import com.utdmod.experiment.WorldMutationAudit;
import com.utdmod.core.TensionActivityLedger;
import com.utdmod.core.TensionManager;
import com.utdmod.core.TensionTraceClock;
import com.utdmod.ecology.RegionHistory;
import com.utdmod.ecology.RegionEcologyManager;
import com.utdmod.research.PerturbationType;
import com.utdmod.research.ResearchPerturbationBridge;
import com.utdmod.tick.TensionLogger;
import com.utdmod.tension.ChunkTensionManager;
import com.utdmod.tension.TensionThresholds;
import com.utdmod.UTDMod;
import net.fabricmc.fabric.api.entity.event.v1.EntitySleepEvents;
import net.fabricmc.fabric.api.entity.event.v1.ServerLivingEntityEvents;
import net.fabricmc.fabric.api.event.lifecycle.v1.ServerTickEvents;
import net.fabricmc.fabric.api.event.player.PlayerBlockBreakEvents;
import net.fabricmc.fabric.api.event.player.UseBlockCallback;
import net.minecraft.block.Block;
import net.minecraft.block.BlockState;
import net.minecraft.block.Blocks;
import net.minecraft.block.CropBlock;
import net.minecraft.entity.LivingEntity;
import net.minecraft.entity.passive.AnimalEntity;
import net.minecraft.entity.player.PlayerEntity;
import net.minecraft.registry.Registries;
import net.minecraft.item.BlockItem;
import net.minecraft.item.ItemStack;
import net.minecraft.registry.tag.BlockTags;
import net.minecraft.util.Hand;
import net.minecraft.server.network.ServerPlayerEntity;
import net.minecraft.server.world.ServerWorld;
import net.minecraft.util.ActionResult;
import net.minecraft.util.hit.BlockHitResult;
import net.minecraft.util.math.BlockPos;
import net.minecraft.util.math.ChunkPos;
import net.minecraft.world.World;

import java.util.ArrayList;
import java.util.HashSet;
import java.util.List;
import java.util.Set;

public final class TensionEvents {

    private static final double NETHER_PORTAL_TENSION = 0.05;
    private static final double SLEEP_LOCAL_RELIEF = 0.02;
    private static final double BULK_BUILD_TENSION = 0.01;
    private static final double ENCHANTING_TENSION = 0.01;
    private static final double DEEP_MINING_TENSION = 0.0015;

    private static int blocksPlacedRecently = 0;
    private static long lastPlacementTime = 0;
    private static final long PLACEMENT_WINDOW_MS = 5000;
    private static final int BULK_PLACEMENT_THRESHOLD = 30;

    /**
     * Tree-cut deduplication: tracks log positions broken within the current tick window.
     * When a log breaks adjacent to a recently-broken log, it's part of the same tree,
     * so the forestry perturbation is reduced and the tree-cut counter is not incremented.
     * This prevents a single tree with N logs from generating N separate tree-cut events.
     */
    private static final Set<BlockPos> recentLogBreaks = new HashSet<>();
    /**
     * Ticks within which an adjacent log break is attributed to the same tree.
     *
     * <p>A 10-tick (0.5 s) window was too short for ordinary play: a survival player
     * breaking a four-log trunk by hand takes about 3 s per log, so every log was counted
     * as a separate tree (observed live: 4 tree cuts for one four-log pillar). 200 ticks
     * (10 s) covers sequential chopping while the 2-block adjacency test still prevents
     * unrelated distant trees from merging.
     */
    private static final long LOG_DEDUP_TICK_WINDOW = 200;
    private static long lastLogBreakTick = -1;

    /**
     * Post-interaction verification queues for counters that have no post-placement event
     * in Fabric API 0.92.1. A use-block callback records the intended result; the next
     * server tick verifies the world actually changed before counting. This avoids
     * counting interactions that were rejected by the game.
     */
    private record PendingPlacement(ServerWorld world, BlockPos pos, Block expected, Block previous) {}
    private record PendingFire(ServerWorld world, BlockPos pos) {}
    private static final List<PendingPlacement> pendingPlacements = new ArrayList<>();
    private static final List<PendingFire> pendingFires = new ArrayList<>();
    private static final int MAX_PENDING_INTERACTIONS = 512;

    private TensionEvents() {}

    public static void registerEvents() {
        LivingEntityDamageEvents.initialize();

        LivingEntityDamageEvents.AFTER_DAMAGE.register((LivingEntity entity, net.minecraft.entity.damage.DamageSource source, float amount, net.minecraft.util.ActionResult result) -> {
            if (!(entity instanceof ServerPlayerEntity sp)) return;
            if (entity.getWorld().isClient() || !(entity.getWorld() instanceof ServerWorld sw)) return;
            ChunkPos cp = new ChunkPos(entity.getBlockPos());
            double loc = ChunkTensionManager.getLocalTension(sw, cp);
            String src = source.getType().msgId();
            TensionLogger.log(
                TensionTraceClock.getServerTick(),
                "COMBAT",
                "player_damage:" + src + ":amt=" + amount,
                0.0,
                loc,
                loc,
                cp,
                sp,
                sw
            );
        });

        PlayerBlockBreakEvents.AFTER.register((World world, PlayerEntity player, BlockPos pos, BlockState state, net.minecraft.block.entity.BlockEntity blockEntity) -> {
          WorldMutationAudit.mutation(world, "event", TensionEvents.class.getName(), "TensionEvents.playerBlockBreak", pos,
              "MINING_PERTURBATION", state, null, WorldMutationAudit.newTraceId(), null);
            if (world.isClient() || !(world instanceof ServerWorld sw) || !(player instanceof ServerPlayerEntity sp)) {
                return;
            }
            String blockId = Registries.BLOCK.getId(state.getBlock()).toString();
            ChunkPos cp = new ChunkPos(pos);
            double g0 = TensionManager.getTension();
            double before = ChunkTensionManager.getLocalTension(sw, cp);
            String action = state.isIn(BlockTags.LOGS) ? "LOG_BREAK" : "BLOCK_BREAK";

            // CAUSAL INSTRUMENTATION: log raw player block-break event
            com.utdmod.diag.DiagnosticLogs.causalInfo("[CAUSAL-CHAIN] PlayerBlockBreakEvents.AFTER tick={} chunk={},{} pos={} block={}",
                TensionTraceClock.getServerTick(), cp.x, cp.z, pos, blockId);

            boolean accepted;
            boolean isLog = state.isIn(BlockTags.LOGS);
            if (isLog) {
                // Tree-cut deduplication: check if this log is adjacent to a recently broken log.
                // If so, it's part of the same tree — apply reduced perturbation and don't
                // count as a separate tree cut for RegionHistory.
                long currentTick = TensionTraceClock.getServerTick();
                if (currentTick - lastLogBreakTick > LOG_DEDUP_TICK_WINDOW) {
                    recentLogBreaks.clear();
                }
                lastLogBreakTick = currentTick;

                boolean isSameTree = isAdjacentToRecentLog(pos);
                if (isSameTree) {
                    // Part of the same tree: apply reduced perturbation (neighbor impulse only),
                    // don't count as a separate tree cut.
                    accepted = ResearchPerturbationBridge.applyForestryPerturbation(sw, cp, pos, sp, false, "felled_log");
                    // Record as block-mined, not tree-cut, to avoid inflating the counter
                    RegionEcologyManager.recordMiningHistory(sw, pos, false);
                    recentLogBreaks.add(pos.toImmutable());
                } else {
                    accepted = ResearchPerturbationBridge.applyForestryPerturbation(sw, cp, pos, sp, true);
                    RegionEcologyManager.recordMiningHistory(sw, pos, true);
                    recentLogBreaks.add(pos.toImmutable());
                }
            } else {
                accepted = ResearchPerturbationBridge.applyMiningPerturbation(sw, cp, pos, sp, blockId);
                RegionEcologyManager.recordMiningHistory(sw, pos, false);
            }

            // A mature vanilla crop broken by a player is a harvest. Only the mature break is
            // counted; breaking an immature crop (or a non-crop block) is not a harvest.
            if (state.getBlock() instanceof CropBlock crop && crop.isMature(state)) {
                RegionEcologyManager.recordCropHarvested(sw, pos);
            }

            // CAUSAL INSTRUMENTATION: log bridge acceptance/rejection
            com.utdmod.diag.DiagnosticLogs.causalInfo("[CAUSAL-CHAIN] ResearchPerturbationBridge returned accepted={} tick={} chunk={},{}",
                accepted, TensionTraceClock.getServerTick(), cp.x, cp.z);

            double after = ChunkTensionManager.getLocalTension(sw, cp);
            double g1 = TensionManager.getTension();
            TensionLogger.traceWithGlobals(
                TensionTraceClock.getServerTick(),
                "MINING",
                action,
                blockId,
                cp,
                sp,
                sw,
                after - before,
                after,
                g0,
                g1
            );
        });

        ServerLivingEntityEvents.AFTER_DEATH.register((entity, damageSource) -> {
            if (entity.getWorld().isClient() || !(entity.getWorld() instanceof ServerWorld sw)) return;

            if (entity instanceof ServerPlayerEntity sp) {
                ChunkPos cp = new ChunkPos(sp.getBlockPos());
                double loc = ChunkTensionManager.getLocalTension(sw, cp);
                TensionLogger.log(
                    TensionTraceClock.getServerTick(),
                    "COMBAT",
                    "player_death:" + damageSource.getType().msgId(),
                    0.0,
                    loc,
                    loc,
                    cp,
                    sp,
                    sw
                );
                return;
            }

            if (!(damageSource.getAttacker() instanceof ServerPlayerEntity player)) return;
            ChunkPos cp = new ChunkPos(entity.getBlockPos());
            String typeId = Registries.ENTITY_TYPE.getId(entity.getType()).toString();
            double g0 = TensionManager.getTension();
            double before = ChunkTensionManager.getLocalTension(sw, cp);
            ResearchPerturbationBridge.applyCombatPerturbation(sw, cp, entity.getBlockPos(), player, typeId);
            if (entity instanceof AnimalEntity) {
                RegionEcologyManager.recordAnimalKilled(sw, entity.getBlockPos());
            }
            double after = ChunkTensionManager.getLocalTension(sw, cp);
            double g1 = TensionManager.getTension();
            String killKind = typeId.contains("villager") ? "villager_kill" : "mob_kill";
            if (typeId.contains("cow") || typeId.contains("pig") || typeId.contains("sheep")
                || typeId.contains("chicken") || typeId.contains("rabbit")) {
                killKind = "passive_mob_kill";
            }
            TensionLogger.traceWithGlobals(
                TensionTraceClock.getServerTick(),
                "COMBAT",
                killKind,
                typeId,
                cp,
                player,
                sw,
                after - before,
                after,
                g0,
                g1
            );
        });

        EntitySleepEvents.ALLOW_SLEEPING.register((player, sleepingPos) -> {
            if (player.getWorld().isClient() || !(player instanceof ServerPlayerEntity sp)) {
                return null;
            }
            ServerWorld sw = sp.getServerWorld();
            ChunkPos cp = new ChunkPos(sleepingPos);
            double effective = Math.max(TensionManager.getTension(), ChunkTensionManager.getLocalTension(sw, cp));
            if (effective > TensionThresholds.CHUNK_FRACTURED_THRESHOLD) {
                return PlayerEntity.SleepFailureReason.OTHER_PROBLEM;
            }
            return null;
        });

        UseBlockCallback.EVENT.register((player, world, hand, hitResult) -> {
            if (!world.isClient() && world instanceof ServerWorld sw && player instanceof ServerPlayerEntity sp
                && hitResult.getType() == net.minecraft.util.hit.HitResult.Type.BLOCK) {
                BlockPos pos = hitResult.getBlockPos();
                BlockState state = world.getBlockState(pos);
                ItemStack stack = player.getStackInHand(hand);

                if (stack.isOf(net.minecraft.item.Items.FLINT_AND_STEEL) && state.isOf(Blocks.OBSIDIAN)) {
                    ChunkPos cp = new ChunkPos(pos);
                    if (world.getBlockState(pos.up()).isOf(Blocks.OBSIDIAN)
                        || world.getBlockState(pos.down()).isOf(Blocks.OBSIDIAN)) {
                        ResearchPerturbationBridge.applyLocalPerturbation(sw, cp, pos, sp, PerturbationType.PORTAL, "nether_portal_ignite", NETHER_PORTAL_TENSION);
                    }
                }
            }
            return ActionResult.PASS;
        });

        ServerTickEvents.END_SERVER_TICK.register(server -> {
            for (ServerPlayerEntity player : server.getPlayerManager().getPlayerList()) {
                if (player.isSleeping() && player.getWorld() instanceof ServerWorld sw) {
                    ResearchPerturbationBridge.applyLocalPerturbation(sw, new ChunkPos(player.getBlockPos()), player.getBlockPos(), player, PerturbationType.SLEEP, "sleep_relief", -SLEEP_LOCAL_RELIEF);
                }
            }
        });

        UseBlockCallback.EVENT.register((player, world, hand, hitResult) -> {
            if (!world.isClient() && world instanceof ServerWorld sw && player instanceof ServerPlayerEntity sp
                && hitResult.getType() == net.minecraft.util.hit.HitResult.Type.BLOCK) {
                long currentTime = System.currentTimeMillis();

                if (currentTime - lastPlacementTime > PLACEMENT_WINDOW_MS) {
                    blocksPlacedRecently = 0;
                }

                blocksPlacedRecently++;
                lastPlacementTime = currentTime;
                BlockPos pos = ((BlockHitResult) hitResult).getBlockPos();
                ChunkPos cp = new ChunkPos(pos);

                if (blocksPlacedRecently >= BULK_PLACEMENT_THRESHOLD) {
                    ResearchPerturbationBridge.applyLocalPerturbation(sw, cp, pos, sp, PerturbationType.BULK_BUILD, "bulk_build_placement", BULK_BUILD_TENSION);
                    blocksPlacedRecently = 0;
                }
            }
            return ActionResult.PASS;
        });

        UseBlockCallback.EVENT.register((player, world, hand, hitResult) -> {
            if (!world.isClient() && world instanceof ServerWorld sw && player instanceof ServerPlayerEntity sp
                && hitResult.getType() == net.minecraft.util.hit.HitResult.Type.BLOCK) {
                BlockPos pos = hitResult.getBlockPos();
                ChunkPos cp = new ChunkPos(pos);
                if (world.getBlockState(pos).isOf(Blocks.ENCHANTING_TABLE)) {
                    ResearchPerturbationBridge.applyLocalPerturbation(sw, cp, pos, sp, PerturbationType.ENCHANT, "enchanting_table_use", ENCHANTING_TENSION);
                }
            }
            return ActionResult.PASS;
        });

        ServerTickEvents.END_SERVER_TICK.register(server -> {
            long currentTime = server.getOverworld().getTime();
            if (currentTime % 200 != 0) return;
            for (ServerPlayerEntity player : server.getPlayerManager().getPlayerList()) {
                if (player.getY() < 20 && player.getWorld() instanceof ServerWorld sw) {
                    ResearchPerturbationBridge.applyLocalPerturbation(sw, new ChunkPos(player.getBlockPos()), player.getBlockPos(), player, PerturbationType.DEEP_MINING, "deep_layer_y<20", DEEP_MINING_TENSION);
                }
            }
        });

        // Observe intended placements/fire starts on use, then count them only if the
        // next tick shows the world actually accepted the change.
        UseBlockCallback.EVENT.register((player, world, hand, hitResult) -> {
            if (world.isClient() || !(world instanceof ServerWorld sw)
                || !(player instanceof ServerPlayerEntity sp) || hand != Hand.MAIN_HAND
                || hitResult.getType() != net.minecraft.util.hit.HitResult.Type.BLOCK) {
                return ActionResult.PASS;
            }
            BlockHitResult blockHit = (BlockHitResult) hitResult;
            ItemStack stack = player.getStackInHand(hand);
            BlockPos placePos = blockHit.getBlockPos().offset(blockHit.getSide());
            if (stack.getItem() instanceof BlockItem blockItem
                && pendingPlacements.size() < MAX_PENDING_INTERACTIONS) {
                pendingPlacements.add(new PendingPlacement(
                    sw, placePos.toImmutable(), blockItem.getBlock(),
                    sw.getBlockState(placePos).getBlock()));
            }
            if ((stack.isOf(net.minecraft.item.Items.FLINT_AND_STEEL)
                || stack.isOf(net.minecraft.item.Items.FIRE_CHARGE))
                && pendingFires.size() < MAX_PENDING_INTERACTIONS) {
                pendingFires.add(new PendingFire(sw, placePos.toImmutable()));
            }
            return ActionResult.PASS;
        });

        ServerTickEvents.END_SERVER_TICK.register(server -> {
            if (pendingPlacements.isEmpty() && pendingFires.isEmpty()) {
                return;
            }
            for (PendingPlacement pending : pendingPlacements) {
                // Skip positions in chunks that unloaded between the use event and verification:
                // getBlockState would force-load or return a default state depending on the world.
                if (!pending.world.isChunkLoaded(pending.pos.getX() >> 4, pending.pos.getZ() >> 4)) {
                    continue;
                }
                Block observed = pending.world.getBlockState(pending.pos).getBlock();
                if (observed == pending.expected && pending.previous != pending.expected) {
                    RegionEcologyManager.recordStructureBuilt(pending.world, pending.pos);
                }
            }
            pendingPlacements.clear();
            for (PendingFire pending : pendingFires) {
                if (!pending.world.isChunkLoaded(pending.pos.getX() >> 4, pending.pos.getZ() >> 4)) {
                    continue;
                }
                if (pending.world.getBlockState(pending.pos).isOf(Blocks.FIRE)) {
                    RegionEcologyManager.recordFireStarted(pending.world, pending.pos);
                }
            }
            pendingFires.clear();
        });
    }

    /**
     * Checks whether a log at the given position is adjacent to (including diagonally)
     * a recently broken log, indicating it is part of the same tree.
     */
    private static boolean isAdjacentToRecentLog(BlockPos pos) {
        for (BlockPos recent : recentLogBreaks) {
            int dx = Math.abs(pos.getX() - recent.getX());
            int dy = Math.abs(pos.getY() - recent.getY());
            int dz = Math.abs(pos.getZ() - recent.getZ());
            // Adjacent if within 2 blocks horizontally/vertically (trees span multiple logs)
            if (dx <= 2 && dy <= 2 && dz <= 2) {
                return true;
            }
        }
        return false;
    }

    private static void addLocal(ServerWorld sw, BlockPos pos, double amount, ServerPlayerEntity player, String source, String detail) {        ChunkPos chunkPos = new ChunkPos(pos);
        double g0 = TensionManager.getTension();
        double before = ChunkTensionManager.getLocalTension(sw, chunkPos);
        // Inject as substrate impulse
        com.utdmod.tension.ChunkTensionData.getServerState(sw).addInstantaneousImpulse(chunkPos, amount);
        double after = ChunkTensionManager.getLocalTension(sw, chunkPos);
        double g1 = TensionManager.getTension();
        if (UTDMod.LOGGER.isDebugEnabled()) {
            UTDMod.LOGGER.debug("{} +{} at {}", source, amount, pos);
        }
        if (amount > 0 && "MINING".equals(source) && detail != null
            && (detail.contains("enchant") || detail.contains("bulk") || detail.contains("deep_layer"))) {
            TensionActivityLedger.addMining(amount);
        }
        if (amount > 0 && "MOVEMENT".equals(source)) {
            TensionActivityLedger.addMovement(amount);
        }
        TensionLogger.traceWithGlobals(
            TensionTraceClock.getServerTick(), source, source, detail,
            chunkPos, player, sw, after - before, after, g0, g1);
    }

    private static void reduceLocal(ServerWorld sw, BlockPos pos, double amount, ServerPlayerEntity player, String source, String detail) {
        // Tension reduction has no substrate equivalent; log only
        ChunkPos chunkPos = new ChunkPos(pos);
        double t = ChunkTensionManager.getLocalTension(sw, chunkPos);
        TensionLogger.traceWithGlobals(
            TensionTraceClock.getServerTick(), source, source, detail,
            chunkPos, player, sw, 0.0, t, TensionManager.getTension(), TensionManager.getTension());
    }
}
