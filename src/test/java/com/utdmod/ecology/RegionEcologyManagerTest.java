package com.utdmod.ecology;

import com.utdmod.core.RegionState;
import org.junit.jupiter.api.Test;

import static org.junit.jupiter.api.Assertions.assertEquals;

class RegionEcologyManagerTest {
    @Test
    void smallTreeCutsStayGrowingUnlessLocalStressBuilds() {
        RegionHistory history = new RegionHistory();
        for (int i = 0; i < 6; i++) {
            history.recordTreeCut();
        }

        // Low tension, fresh region: growing should stay growing
        RegionEcologyManager.RegionalSubstrateState substrate =
            new RegionEcologyManager.RegionalSubstrateState(0.15, 0.01, 0.005, 0.02);
        EcologyPolicy policy = RegionEcologyManager.selectPolicy(
            RegionState.GROWING, history, substrate, 0, 0);

        assertEquals(EcologyPolicy.GROWING, policy);
    }

    @Test
    void sustainedLoggingPushesGrowingRegionsTowardStrained() {
        RegionHistory history = new RegionHistory();
        for (int i = 0; i < 35; i++) {
            history.recordTreeCut();
        }

        // High tension confirms substrate-mediated escalation
        RegionEcologyManager.RegionalSubstrateState substrate =
            new RegionEcologyManager.RegionalSubstrateState(1.25, 0.08, 0.06, 0.15);
        EcologyPolicy policy = RegionEcologyManager.selectPolicy(
            RegionState.GROWING, history, substrate, 0, 0);

        assertEquals(EcologyPolicy.STRAINED, policy);
    }
}
