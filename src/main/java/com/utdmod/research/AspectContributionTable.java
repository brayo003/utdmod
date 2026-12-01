package com.utdmod.research;

import com.utdmod.tension.AspectType;

/**
 * Static lookup for aspect contributions per perturbation type.
 * Returns a length-{@link AspectType#COUNT} vector; unused channels are 0.
 * Cross-aspect defaults remain zero unless a type explicitly lists multiple channels.
 *
 * <p><b>Active gameplay sources</b> (wired through {@link ResearchPerturbationBridge}):
 * MINING, DEEP_MINING, FORESTRY, COMBAT, PORTAL, ENCHANT, RITUAL, SLEEP, BULK_BUILD.
 *
 * <p><b>Inactive channels</b>: THERMAL and HYDROLOGICAL remain zero for every type until a
 * defensible production event mapping exists. Do not fabricate fire/water semantics solely
 * to populate those channels.
 */
public class AspectContributionTable {

    private static double[] vec(double extractive, double combative, double thermal,
                                double arcane, double biological, double hydrological) {
        double[] v = new double[AspectType.COUNT];
        v[AspectType.EXTRACTIVE.index] = extractive;
        v[AspectType.COMBATIVE.index] = combative;
        v[AspectType.THERMAL.index] = thermal;
        v[AspectType.ARCANE.index] = arcane;
        v[AspectType.BIOLOGICAL.index] = biological;
        v[AspectType.HYDROLOGICAL.index] = hydrological;
        return v;
    }

    private static final double[] ZERO = vec(0, 0, 0, 0, 0, 0);

    public static double[] forPerturbationType(PerturbationType type) {
        if (type == null) {
            return ZERO.clone();
        }
        switch (type) {
            case MINING:
                return vec(0.08, 0, 0, 0, 0, 0);
            case DEEP_MINING:
                return vec(0.06, 0, 0, 0, 0, 0);
            case FORESTRY:
                return vec(0.05, 0, 0, 0, 0.03, 0);
            case COMBAT:
                return vec(0, 0.10, 0, 0, 0, 0);
            case PORTAL:
                return vec(0, 0.03, 0, 0.02, 0, 0);
            case ENCHANT:
            case RITUAL:
                return vec(0, 0, 0, 0.08, 0, 0);
            case SLEEP:
                return vec(0, 0, 0, 0, 0.02, 0);
            case BULK_BUILD:
                return vec(0.04, 0, 0, 0, 0, 0);
            case FATIGUE:
            case MOVEMENT:
            case EXPLORATION:
            case BOT:
            case SYNTHETIC:
            default:
                return ZERO.clone();
        }
    }

    /**
     * Combat detail distinguishes villager kills (higher COMBATIVE) from other kills.
     */
    public static double[] forPerturbationType(PerturbationType type, String detail) {
        if (type == PerturbationType.COMBAT) {
            boolean isVillager = detail != null && detail.toLowerCase().contains("villager");
            double combative = isVillager ? 0.20 : 0.10;
            return vec(0, combative, 0, 0, 0, 0);
        }
        return forPerturbationType(type);
    }

    public static double forPerturbationType(PerturbationType type, AspectType aspect) {
        if (aspect == null) {
            return 0.0;
        }
        double[] contributions = forPerturbationType(type);
        return contributions[aspect.index];
    }

    /** Apply every nonzero channel of a contribution vector to a sink. */
    public static void applyAll(double[] contributions, AspectInputSink sink) {
        if (contributions == null || sink == null) {
            return;
        }
        for (AspectType aspect : AspectType.values()) {
            double c = aspect.index < contributions.length ? contributions[aspect.index] : 0.0;
            if (c > 0.0) {
                sink.accept(aspect, c);
            }
        }
    }

    @FunctionalInterface
    public interface AspectInputSink {
        void accept(AspectType aspect, double contribution);
    }
}
