package com.utdmod.tension;

import com.utdmod.config.UTDConfig;
import com.utdmod.research.experiment.ResearchExperimentManager;
import org.junit.jupiter.api.AfterEach;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import static org.junit.jupiter.api.Assertions.*;

/**
 * Tests for parameter cache ordering (D-016 fix).
 * Verifies that applyCouplingPreset resets the runtime cache so ParameterSet.runtime()
 * reflects the new tuning state.
 */
public class ParameterCacheOrderingTest {

    private boolean originalTuningEnabled;
    private double originalClampMax;

    @BeforeEach
    public void setUp() {
        // Save original values
        originalTuningEnabled = UTDConfig.substrateGameplayTuningEnabled;
        originalClampMax = UTDConfig.substrateClampMax;
        
        // Reset cache and set defaults
        ParameterSet.resetRuntimeCache();
        UTDConfig.substrateGameplayTuningEnabled = false;
        UTDConfig.substrateClampMax = 1.5;
    }

    @AfterEach
    public void tearDown() {
        // Restore original values
        UTDConfig.substrateGameplayTuningEnabled = originalTuningEnabled;
        UTDConfig.substrateClampMax = originalClampMax;
        ParameterSet.resetRuntimeCache();
    }

    @Test
    public void T1_presetBeforeRuntime_tuned() {
        // Call applyCouplingPreset("TUNED") before any runtime() call
        ParameterSet.resetRuntimeCache();
        ResearchExperimentManager.applyCouplingPreset("TUNED");
        
        // Assert ParameterSet.runtime().v2ClampMax == 1.5 (UTDConfig default for tuned)
        ParameterSet params = ParameterSet.runtime();
        assertEquals(1.5, params.v2ClampMax, 1e-9, "TUNED mode should have clampMax=1.5");
    }

    @Test
    public void T2_presetAfterRuntime_tuned() {
        // Call ParameterSet.runtime() first (warms cache in LAB mode)
        ParameterSet paramsBefore = ParameterSet.runtime();
        assertEquals(4.0, paramsBefore.v2ClampMax, 1e-9, "LAB mode should have clampMax=4.0");
        
        // Then call applyCouplingPreset("TUNED")
        ResearchExperimentManager.applyCouplingPreset("TUNED");
        
        // Call ParameterSet.runtime() again
        ParameterSet paramsAfter = ParameterSet.runtime();
        
        // Assert ParameterSet.runtime().v2ClampMax == 1.5
        // THIS IS THE BUG CASE. Before the fix, this returns 4.0. After the fix, 1.5.
        assertEquals(1.5, paramsAfter.v2ClampMax, 1e-9, "After preset, TUNED mode should have clampMax=1.5");
    }

    @Test
    public void T3_presetAfterRuntime_lab() {
        // Call ParameterSet.runtime() in TUNED mode first
        ParameterSet.resetRuntimeCache();
        UTDConfig.substrateGameplayTuningEnabled = true;
        ParameterSet paramsBefore = ParameterSet.runtime();
        assertEquals(1.5, paramsBefore.v2ClampMax, 1e-9, "TUNED mode should have clampMax=1.5");
        
        // Then call applyCouplingPreset("LAB")
        ResearchExperimentManager.applyCouplingPreset("LAB");
        
        // Assert ParameterSet.runtime().v2ClampMax == 4.0
        ParameterSet paramsAfter = ParameterSet.runtime();
        assertEquals(4.0, paramsAfter.v2ClampMax, 1e-9, "After preset, LAB mode should have clampMax=4.0");
    }

    @Test
    public void T4_labThenTuned_thenLab_consistent() {
        // applyCouplingPreset("LAB") → runtime().v2ClampMax == 4.0
        ResearchExperimentManager.applyCouplingPreset("LAB");
        assertEquals(4.0, ParameterSet.runtime().v2ClampMax, 1e-9, "LAB should have clampMax=4.0");
        
        // applyCouplingPreset("TUNED") → runtime().v2ClampMax == 1.5
        ResearchExperimentManager.applyCouplingPreset("TUNED");
        assertEquals(1.5, ParameterSet.runtime().v2ClampMax, 1e-9, "TUNED should have clampMax=1.5");
        
        // applyCouplingPreset("LAB") → runtime().v2ClampMax == 4.0
        ResearchExperimentManager.applyCouplingPreset("LAB");
        assertEquals(4.0, ParameterSet.runtime().v2ClampMax, 1e-9, "LAB again should have clampMax=4.0");
        
        // All three assertions must pass in sequence without manual resetRuntimeCache between them
    }

    @Test
    public void T5_unknownPreset_defaultsToLab() {
        // applyCouplingPreset("UNKNOWN_VALUE")
        ResearchExperimentManager.applyCouplingPreset("UNKNOWN_VALUE");
        
        // Assert runtime().v2ClampMax == 4.0 (default is LAB behavior per source switch statement)
        assertEquals(4.0, ParameterSet.runtime().v2ClampMax, 1e-9, "Unknown preset should default to LAB (clampMax=4.0)");
    }
}
