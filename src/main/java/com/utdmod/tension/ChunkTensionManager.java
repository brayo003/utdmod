package com.utdmod.tension;

import com.utdmod.core.TensionActivityLedger;
import com.utdmod.tension.ChunkTensionData.ChunkState;
import net.minecraft.server.world.ServerWorld;
import net.minecraft.util.math.ChunkPos;

/**
 * Local tension per chunk; primary sink for player activity before it couples to the global field.
 */
public final class ChunkTensionManager {

    private ChunkTensionManager() {}

    public static double getLocalTension(ServerWorld world, ChunkPos pos) {
        ChunkTensionData data = ChunkTensionData.getServerState(world);
        return data.getLocalTension(pos);
    }

    public static ChunkState getChunkState(ServerWorld world, ChunkPos pos) {
        ChunkTensionData data = ChunkTensionData.getServerState(world);
        return data.getChunkState(pos);
    }

    public static SubstrateState getOrCreateSubstrateState(ServerWorld world, ChunkPos pos) {
        ChunkTensionData data = ChunkTensionData.getServerState(world);
        return data.getOrCreateSubstrateState(pos);
    }

    /**
     * Mining contribution injected as a substrate impulse.
     * The impulse is consumed during the next substrate integration tick.
     *
     * @return AppliedImpulse record containing baseMagnitude, rateMultiplier, and effectiveMagnitude
     */
    public static AppliedImpulse addMiningTension(ServerWorld world, ChunkPos pos, String blockId) {
        String id = blockId.toLowerCase();
        double baseAmount;
        if (id.contains("ancient_debris")) {
            baseAmount = 0.14;
        } else if (id.contains("diamond_ore") || id.contains("deepslate_diamond")) {
            baseAmount = 0.11;
        } else if (id.contains("emerald_ore") || id.contains("deepslate_emerald")) {
            baseAmount = 0.09;
        } else if (id.contains("deepslate") && id.contains("ore")) {
            baseAmount = 0.078;
        } else if (id.contains("coal_ore") || id.contains("coal_block")) {
            baseAmount = 0.056;
        } else if (id.contains("ore") || id.contains("debris")) {
            baseAmount = 0.052;
        } else if (id.contains("deepslate")) {
            baseAmount = 0.048;
        } else if (id.contains("stone")) {
            baseAmount = 0.042;
        } else {
            baseAmount = 0.008;
        }

        ChunkTensionData data = ChunkTensionData.getServerState(world);
        double currentRate = data.getRecentMiningRate(pos);
        double multiplier = 1.0 + (currentRate * 0.12);
        double applied = baseAmount * multiplier;
        com.utdmod.core.TensionActivityLedger.addMining(applied);
        data.setRecentMiningRate(pos, currentRate + 1.0);
        // Inject as substrate impulse — consumed by integrateAllSubstrateStates
        data.addInstantaneousImpulse(pos, applied);
        // Physical extent: one removed block (D-4 fix). The A impulse carries rate
        // information; E carries volume. Different channels, no double counting.
        data.addPhysicalExtent(pos, 1.0);
        if (com.utdmod.UTDMod.LOGGER.isDebugEnabled()) {
            com.utdmod.UTDMod.LOGGER.debug("Mining {} +{} impulse @ {},{}", blockId, applied, pos.x, pos.z);
        }
        return new AppliedImpulse(baseAmount, multiplier, applied);
    }

    /**
     * Forestry perturbation: felling a tree injects a substrate impulse at the center chunk and
     * a weaker pulse to its four cardinal neighbours.
     *
     * <p><b>Parameter values (v1.4 calibration):</b>
     * <ul>
     *   <li>matureTree=true  → 0.025 (up from 0.0085)</li>
     *   <li>matureTree=false → 0.015 (up from 0.0055)</li>
     * </ul>
     *
     * <p><b>Rationale:</b> At the previous values (0.0085/0.0055), 500 rapid tree cuts produced
     * T≈0.033, far below even the new CHUNK_REGION_FORMATION_THRESHOLD (0.02) and completely
     * unable to form a region.  With the updated values, ~30–50 concentrated tree cuts produce
     * peak T ≈ 0.02–0.04, allowing a region to form at the 0.02 threshold.  The GROWING ecology
     * policy then becomes reachable from forestry alone, while STRAINED ecology (T ≥ 0.35) still
     * requires sustained combined-mechanic pressure.
     *
     * <p><b>Scale comparison:</b> A single diamond block mined injects 0.11; one felled mature
     * tree at 0.025 is ~23 % of that impulse, which is consistent with the relative physical
     * disruption.
     *
     * <p><b>Side-effects on mining:</b> Negligible.  Mining impulses (0.078–0.11) are 3–4 × the
     * forestry impulse, so a forestry-only substrate state cannot trigger ore crystallisation on
     * its own (would need T·MP > 0.05 purely from activation, which requires A > 0.20).
     *
     * <p>Change logged in: INTEGRATED_MECHANICS_READINESS/PARAMETER_CHANGE_REGISTER.md
     */
    public static AppliedImpulse addForestryTension(ServerWorld world, ChunkPos pos, boolean matureTree) {
        double baseAmount = matureTree ? 0.025 : 0.015;
        ChunkTensionData data = ChunkTensionData.getServerState(world);
        data.addInstantaneousImpulse(pos, baseAmount);
        // Physical extent: a felled tree is 25 (mature) / 10 (young) block-removal
        // equivalents (D-4 fix), recorded on the tree's chunk only (no neighbour
        // spread: extent is local physical fact).
        data.addPhysicalExtent(pos, matureTree ? 25.0 : 10.0);
        // Spread weaker impulse to cardinal neighbors
        int[][] dirs = {{1,0},{-1,0},{0,1},{0,-1}};
        for (int[] d : dirs) {
            data.addInstantaneousImpulse(new ChunkPos(pos.x + d[0], pos.z + d[1]), baseAmount * 0.42);
        }
        return new AppliedImpulse(baseAmount, 1.0, baseAmount);
    }

    public static void addDeforestationTension(ServerWorld world, ChunkPos pos) {
        addForestryTension(world, pos, true);
    }

    /**
     * Combat kills inject local tension at the victim's chunk (target activity scale ~0.015 per typical kill).
     *
     * @return AppliedImpulse record containing baseMagnitude, rateMultiplier (always 1.0), and effectiveMagnitude
     */
    public static AppliedImpulse addSlaughterTension(ServerWorld world, ChunkPos pos, String entityType) {
        String id = entityType.toLowerCase();
        double amount = 0.015;
        if (id.contains("villager")) amount = 0.06;
        else if (id.contains("iron_golem")) amount = 0.08;
        else if (id.contains("ender_dragon") || id.contains("wither")) amount = 0.2;

        TensionActivityLedger.addCombat(amount);
        // Inject as substrate impulse
        ChunkTensionData data = ChunkTensionData.getServerState(world);
        data.addInstantaneousImpulse(pos, amount);
        return new AppliedImpulse(amount, 1.0, amount);
    }

    /**
     * Carries the three values needed for a {@code perturbation_applied} telemetry record.
     *
     * @param baseMagnitude      block/entity base impulse before rate multiplier
     * @param rateMultiplier     {@code 1.0 + currentRate × 0.12} at time of injection
     * @param effectiveMagnitude actual value passed to {@code addInstantaneousImpulse}
     */
    public record AppliedImpulse(double baseMagnitude, double rateMultiplier, double effectiveMagnitude) {}

    public static int pruneInactive(ServerWorld world, long timeoutMs) {
        ChunkTensionData data = ChunkTensionData.getServerState(world);
        return data.pruneInactive(timeoutMs);
    }
}
