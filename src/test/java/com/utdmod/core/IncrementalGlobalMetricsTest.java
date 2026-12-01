package com.utdmod.core;

import com.utdmod.tension.SubstrateObservationModel;
import com.utdmod.tension.SubstrateState;
import org.junit.jupiter.api.AfterEach;
import org.junit.jupiter.api.Test;

import java.util.ArrayList;
import java.util.List;

import static org.junit.jupiter.api.Assertions.assertEquals;

class IncrementalGlobalMetricsTest {
    private static final double TOLERANCE = 1e-12;

    @AfterEach
    void reset() {
        TensionManager.resetMetrics();
    }

    @Test
    void deltasMatchReferenceAfterCreationReplacementAndRemoval() {
        List<SubstrateState> reference = new ArrayList<>();
        for (int i = 1; i <= 128; i++) {
            SubstrateState state = state(i * 0.03, i * 0.01, i * 0.02, i * 0.04, i * 0.05);
            reference.add(state);
            TensionManager.addMetricContribution(TensionManager.metricContribution(state));
        }
        assertMatchesReference(reference);

        SubstrateState replaced = reference.get(17);
        TensionManager.removeMetricContribution(TensionManager.metricContribution(replaced));
        SubstrateState updated = state(0.71, 0.23, 0.0, 0.44, 0.38);
        reference.set(17, updated);
        TensionManager.addMetricContribution(TensionManager.metricContribution(updated));
        assertMatchesReference(reference);

        SubstrateState removed = reference.remove(63);
        TensionManager.removeMetricContribution(TensionManager.metricContribution(removed));
        assertMatchesReference(reference);
    }

    @Test
    void repeatedUpdateOfSameStateUsesOldContributionExactlyOnce() {
        SubstrateState state = state(0.2, 0.1, 0.0, 0.3, 0.4);
        TensionManager.MetricContribution old = TensionManager.metricContribution(state);
        TensionManager.addMetricContribution(old);
        SubstrateState next = state(0.8, 0.6, 0.0, 0.7, 0.2);
        TensionManager.removeMetricContribution(old);
        TensionManager.addMetricContribution(TensionManager.metricContribution(next));
        assertMatchesReference(List.of(next));
    }

    @Test
    void persistenceRestoreNotifiesOnlyTheAttachedLiveState() {
        SubstrateState state = state(0.2, 0.1, 0.0, 0.3, 0.4);
        int[] notifications = {0};
        state.setMutationListener(() -> notifications[0]++);
        state.restoreFromPersistence(0.5, 0.25, 0.0, 0.4, 0.2,
            0, 0, 0, 0, 0.5, 0, 0.5);
        assertEquals(1, notifications[0]);

        SubstrateState detachedSnapshot = state.snapshotCopy();
        detachedSnapshot.restoreFromPersistence(0.1, 0.1, 0, 0.1, 0.1,
            0, 0, 0, 0, 0.1, 0, 0.5);
        assertEquals(1, notifications[0]);
    }

    private static SubstrateState state(double a, double m, double transport, double d, double b) {
        SubstrateState state = new SubstrateState();
        state.restoreFromPersistence(a, m, transport, d, b, 0,
            0, 0, 0, a, 0, 0.5);
        return state;
    }

    private static void assertMatchesReference(List<SubstrateState> states) {
        double sumT = 0, sumT2 = 0, sumD = 0, sumM = 0, sumA = 0;
        double maxT = 0, maxD = 0;
        int active = 0;
        for (SubstrateState state : states) {
            double t = SubstrateObservationModel.computeLocalTension(state);
            sumT += t;
            sumT2 += t * t;
            sumD += state.getFieldDepth();
            sumM += state.getMemory();
            sumA += state.getActivation();
            maxT = Math.max(maxT, t);
            maxD = Math.max(maxD, state.getFieldDepth());
            if (t > SubstrateState.ACTIVE_TENSION_THRESHOLD) active++;
        }
        TensionManager.recompute(null);
        double count = states.size();
        assertEquals(count == 0 ? 0 : sumT / count, TensionManager.getTension(), TOLERANCE);
        assertEquals(count == 0 ? 0 : sumT2 / count - Math.pow(sumT / count, 2),
            TensionManager.getVariance(), TOLERANCE);
        assertEquals(maxT, TensionManager.getMaxTension(), TOLERANCE);
        assertEquals(maxD, TensionManager.getMaxDepth(), TOLERANCE);
        assertEquals(count == 0 ? 0 : sumD / count, TensionManager.getMeanDepth(), TOLERANCE);
        assertEquals(count == 0 ? 0 : sumM / count, TensionManager.getMeanMemory(), TOLERANCE);
        assertEquals(count == 0 ? 0 : sumA / count, TensionManager.getMeanActivation(), TOLERANCE);
        assertEquals(count == 0 ? 0 : active / count, TensionManager.getActiveFraction(), TOLERANCE);
    }
}
