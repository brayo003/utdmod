package com.utdmod.reference;

import com.utdmod.research.AspectContributionTable;
import com.utdmod.research.PerturbationType;
import com.utdmod.tension.AspectType;

/**
 * Production input categories with the magnitudes observed in the live event paths.
 *
 * <p>Magnitudes are copied from the authoritative call sites and are declared PARTIAL in
 * {@code EQUATION_FIDELITY_MATRIX.md} because the live paths are Minecraft-bound. The
 * <em>substrate response</em> to each impulse remains EXACT (production classes execute it).
 */
public enum InputType {
    WALK(PerturbationType.MOVEMENT, 0.0015, null, false, "walk"),
    SPRINT(PerturbationType.MOVEMENT, 0.0022, null, false, "sprint"),
    SWIM(PerturbationType.MOVEMENT, 0.0020, null, false, "swim"),
    ELYTRA(PerturbationType.MOVEMENT, 0.0035, null, false, "elytra"),

    MINING_ANCIENT_DEBRIS(PerturbationType.MINING, Double.NaN, "ancient_debris", false, "ancient_debris"),
    MINING_DIAMOND(PerturbationType.MINING, Double.NaN, "diamond_ore", false, "diamond_ore"),
    MINING_EMERALD(PerturbationType.MINING, Double.NaN, "emerald_ore", false, "emerald_ore"),
    MINING_DEEPSLATE_ORE(PerturbationType.MINING, Double.NaN, "deepslate_ore", false, "deepslate_ore"),
    MINING_COAL(PerturbationType.MINING, Double.NaN, "coal_ore", false, "coal_ore"),
    MINING_ORE(PerturbationType.MINING, Double.NaN, "ore", false, "ore"),
    MINING_DEEPSLATE(PerturbationType.MINING, Double.NaN, "deepslate", false, "deepslate"),
    MINING_STONE(PerturbationType.MINING, Double.NaN, "stone", false, "stone"),
    MINING_OTHER(PerturbationType.MINING, Double.NaN, "other", false, "other"),

    DEEP_MINING(PerturbationType.DEEP_MINING, 0.0015, null, false, "deep_layer_y<20"),

    FORESTRY_MATURE(PerturbationType.FORESTRY, 0.025, null, true, "mature_tree"),
    FORESTRY_SAPLING(PerturbationType.FORESTRY, 0.015, null, true, "sapling_tree"),

    COMBAT(PerturbationType.COMBAT, 0.015, null, false, "mob"),
    COMBAT_VILLAGER(PerturbationType.COMBAT, 0.060, null, false, "villager"),
    COMBAT_GOLEM(PerturbationType.COMBAT, 0.080, null, false, "iron_golem"),
    COMBAT_BOSS(PerturbationType.COMBAT, 0.200, null, false, "ender_dragon"),

    PORTAL(PerturbationType.PORTAL, 0.050, null, false, "nether_portal_ignite"),
    BULK_BUILD(PerturbationType.BULK_BUILD, 0.010, null, false, "bulk_build_placement"),
    ENCHANT(PerturbationType.ENCHANT, 0.010, null, false, "enchanting_table_use"),
    RITUAL(PerturbationType.RITUAL, 0.030, null, false, "ritual"),
    SLEEP_RELIEF(PerturbationType.SLEEP, -0.020, null, false, "sleep_relief"),

    CUSTOM(null, Double.NaN, null, false, "custom");

    /** Fraction of a forestry impulse copied to each cardinal neighbour (production). */
    public static final double FORESTRY_NEIGHBOR_FRACTION = 0.42;

    public final PerturbationType perturbationType;
    public final double fixedMagnitude;
    public final String blockId;
    public final boolean spreadToCardinalNeighbors;
    public final String detail;

    InputType(PerturbationType perturbationType, double fixedMagnitude, String blockId,
              boolean spreadToCardinalNeighbors, String detail) {
        this.perturbationType = perturbationType;
        this.fixedMagnitude = fixedMagnitude;
        this.blockId = blockId;
        this.spreadToCardinalNeighbors = spreadToCardinalNeighbors;
        this.detail = detail;
    }

    public boolean isMining() {
        return blockId != null;
    }

    /** Base impulse before the per-chunk mining-rate multiplier. */
    public double baseMagnitude(String overrideBlockId) {
        if (isMining()) {
            return miningBase(overrideBlockId == null ? blockId : overrideBlockId);
        }
        return fixedMagnitude;
    }

    /** Production {@code ChunkTensionManager.addMiningTension} base mapping. */
    public static double miningBase(String blockId) {
        String id = blockId.toLowerCase();
        if (id.contains("ancient_debris")) return 0.14;
        if (id.contains("diamond_ore") || id.contains("deepslate_diamond")) return 0.11;
        if (id.contains("emerald_ore") || id.contains("deepslate_emerald")) return 0.09;
        if (id.contains("deepslate") && id.contains("ore")) return 0.078;
        if (id.contains("coal_ore") || id.contains("coal_block")) return 0.056;
        if (id.contains("ore") || id.contains("debris")) return 0.052;
        if (id.contains("deepslate")) return 0.048;
        if (id.contains("stone")) return 0.042;
        return 0.008;
    }

    /** Production aspect contribution vector for this input category. */
    public double[] aspectVector() {
        if (perturbationType == null) {
            return new double[AspectType.COUNT];
        }
        return AspectContributionTable.forPerturbationType(perturbationType, detail);
    }
}
