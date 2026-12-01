package com.utdmod.tension;

import com.utdmod.config.UTDConfig;
import com.utdmod.coupling.EndogenousCoupling;
import org.junit.jupiter.api.Test;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertTrue;

/** Configuration/reversibility contract for the optional S ecological coupling. */
class ParameterSetStructuralEcoTest {

    @Test
    void defaultsAreDisabledAndUseDocumentedGain() {
        ParameterSet parameters = new ParameterSet();
        assertFalse(parameters.substrateEcologicalStructuralResistanceEnabled);
        assertEquals(EndogenousCoupling.STRUCTURAL_RESISTANCE_GAIN_PER_STEP,
            parameters.substrateEcologicalStructuralResistanceGain, 0.0);
    }

    @Test
    void copyPreservesIndependentSettings() {
        ParameterSet original = new ParameterSet();
        original.substrateEcologicalStructuralResistanceEnabled = true;
        original.substrateEcologicalStructuralResistanceGain = 0.003;
        original.sBuildGain = 0.0015;
        original.sRecenterRate = 1.0e-5;

        ParameterSet copy = original.copy();
        assertTrue(copy.substrateEcologicalStructuralResistanceEnabled);
        assertEquals(0.003, copy.substrateEcologicalStructuralResistanceGain, 0.0);
        assertEquals(original.sBuildGain, copy.sBuildGain, 0.0);
        assertEquals(original.sRecenterRate, copy.sRecenterRate, 0.0);
    }

    @Test
    void runtimeReadsIndependentConfigWithoutRequiringGameplayTuning() {
        boolean oldTuning = UTDConfig.substrateGameplayTuningEnabled;
        boolean oldEnabled = UTDConfig.substrateEcologicalStructuralResistanceEnabled;
        double oldGain = UTDConfig.substrateEcologicalStructuralResistanceGain;
        try {
            UTDConfig.substrateGameplayTuningEnabled = false;
            UTDConfig.substrateEcologicalStructuralResistanceEnabled = true;
            UTDConfig.substrateEcologicalStructuralResistanceGain = 0.0025;
            ParameterSet.resetRuntimeCache();
            ParameterSet runtime = ParameterSet.runtime();
            assertTrue(runtime.substrateEcologicalStructuralResistanceEnabled);
            assertEquals(0.0025, runtime.substrateEcologicalStructuralResistanceGain, 0.0);
        } finally {
            UTDConfig.substrateGameplayTuningEnabled = oldTuning;
            UTDConfig.substrateEcologicalStructuralResistanceEnabled = oldEnabled;
            UTDConfig.substrateEcologicalStructuralResistanceGain = oldGain;
            ParameterSet.resetRuntimeCache();
        }
    }
}
