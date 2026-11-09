package com.utdmod.tension;

import com.utdmod.config.UTDConfig;

/**
 * Decay / exposure-filter parameters for multi-aspect integration.
 */
public class ModalParams {
    private final double[] decayRates;
    private final double exposureTauSeconds;

    public ModalParams() {
        this.decayRates = new double[AspectType.COUNT];
        for (AspectType aspect : AspectType.values()) {
            if (UTDConfig.substrateGameplayTuningEnabled) {
                decayRates[aspect.index] = getConfigDecayRate(aspect);
            } else {
                decayRates[aspect.index] = aspect.defaultDecayRate;
            }
        }
        this.exposureTauSeconds = 25.0;
    }

    private double getConfigDecayRate(AspectType aspect) {
        switch (aspect) {
            case EXTRACTIVE:
                return UTDConfig.modalExtractiveDecayRate != 0.0
                    ? UTDConfig.modalExtractiveDecayRate
                    : aspect.defaultDecayRate;
            case COMBATIVE:
                return UTDConfig.modalCombativeDecayRate != 0.0
                    ? UTDConfig.modalCombativeDecayRate
                    : aspect.defaultDecayRate;
            default:
                return aspect.defaultDecayRate;
        }
    }

    public double decayRate(AspectType aspect) {
        return decayRates[aspect.index];
    }

    public double exposureTauSeconds() {
        return exposureTauSeconds;
    }
}
