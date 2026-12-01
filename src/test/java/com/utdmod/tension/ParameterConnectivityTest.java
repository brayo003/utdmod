package com.utdmod.tension;

import com.utdmod.config.UTDConfig;
import org.junit.jupiter.api.Test;

import static org.junit.jupiter.api.Assertions.assertEquals;

/**
 * Regression coverage for the config-to-equation connectivity defect.
 *
 * <p>{@code substrateMemoryGain}/{@code substrateMemoryDecay} previously wrote only the inert
 * legacy fields {@code v2MemoryGain}/{@code v2MemoryDecay}; the live Memory equation reads
 * {@code memoryFormationGain}/{@code memoryDecayRate}. At production defaults the mapping is
 * behaviour-neutral (0.02 / 0.0002), so this test pins both the defaults and the wired path.
 */
class ParameterConnectivityTest {

    @Test
    void memoryTuningOverridesReachTheLiveEquationParameters() {
        boolean originalEnabled = UTDConfig.substrateGameplayTuningEnabled;
        double originalGain = UTDConfig.substrateMemoryGain;
        double originalDecay = UTDConfig.substrateMemoryDecay;
        try {
            UTDConfig.substrateGameplayTuningEnabled = true;
            UTDConfig.substrateMemoryGain = 0.031;
            UTDConfig.substrateMemoryDecay = 0.0031;

            ParameterSet parameters = new ParameterSet();
            parameters.applyConfigOverrides();

            assertEquals(0.031, parameters.memoryFormationGain, 0.0,
                "substrateMemoryGain must reach memoryFormationGain (live equation)");
            assertEquals(0.0031, parameters.memoryDecayRate, 0.0,
                "substrateMemoryDecay must reach memoryDecayRate (live equation)");
        } finally {
            UTDConfig.substrateGameplayTuningEnabled = originalEnabled;
            UTDConfig.substrateMemoryGain = originalGain;
            UTDConfig.substrateMemoryDecay = originalDecay;
            ParameterSet.resetRuntimeCache();
        }
    }

    @Test
    void productionDefaultsRemainBehaviourNeutral() {
        boolean originalEnabled = UTDConfig.substrateGameplayTuningEnabled;
        try {
            UTDConfig.substrateGameplayTuningEnabled = false;
            ParameterSet parameters = new ParameterSet();
            assertEquals(0.02, parameters.memoryFormationGain, 0.0);
            assertEquals(0.0002, parameters.memoryDecayRate, 0.0);
            assertEquals(UTDConfig.substrateMemoryGain, parameters.memoryFormationGain, 0.0);
            assertEquals(UTDConfig.substrateMemoryDecay, parameters.memoryDecayRate, 0.0);
        } finally {
            UTDConfig.substrateGameplayTuningEnabled = originalEnabled;
            ParameterSet.resetRuntimeCache();
        }
    }
}
