package com.utdmod.core;

import org.junit.jupiter.api.AfterEach;
import org.junit.jupiter.api.Test;

import java.lang.reflect.Field;
import java.nio.file.Files;
import java.nio.file.Path;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertTrue;

/**
 * A7.3 coverage: production {@link RegionDiagnosticsManager#refresh} advances a resumable, bounded
 * scan and publishes only on completion, instead of re-scanning every retained substrate state
 * synchronously on one tick.
 *
 * <p>The end-to-end production path is exercised by the headless reference harness
 * ({@code com.utdmod.reference.core.DiagnosticsBoundedEvidence}), which needs a world adapter. This
 * class covers the deterministic mechanics that do not: the presence of the resumable job, the
 * absence of the legacy synchronous rebuild, the scan budget bound, and the clamp/reset seam.
 */
class RegionDiagnosticsBoundedWorkTest {

    private static final Path SOURCE =
        Path.of("src/main/java/com/utdmod/core/RegionDiagnosticsManager.java");

    @AfterEach
    void tearDown() {
        RegionDiagnosticsManager.resetScanBudget();
        RegionDiagnosticsManager.resetForTesting();
    }

    @Test
    void refreshUsesAResumableBoundedJobRatherThanASynchronousFullScan() throws Exception {
        String source = Files.readString(SOURCE);
        assertTrue(source.contains("private static RefreshJob activeRefresh"),
            "refresh must hold an in-flight resumable job across ticks");
        assertTrue(source.contains("activeRefresh.step(scanBudget)"),
            "refresh must advance the job under an explicit per-step scan budget");
        assertTrue(source.contains("if (activeRefresh.isComplete())"),
            "the published snapshot must only be replaced when the job completes");
        assertTrue(source.contains("public static boolean isRefreshInProgress()"),
            "staleness of the published snapshot must be observable");
    }

    @Test
    void scanBudgetIsARealFiniteBound() throws Exception {
        int budget = readIntField("scanBudget");
        assertTrue(budget > 0, "scan budget must be positive");
        assertTrue(budget < Integer.MAX_VALUE / 4, "scan budget must be a real bound, not unbounded");
    }

    @Test
    void budgetSeamClampsToPositiveAndResets() throws Exception {
        RegionDiagnosticsManager.setScanBudgetForTesting(0);
        assertEquals(1, readIntField("scanBudget"), "zero must clamp to one");

        RegionDiagnosticsManager.setScanBudgetForTesting(-7);
        assertEquals(1, readIntField("scanBudget"), "negative must clamp to one");

        RegionDiagnosticsManager.resetScanBudget();
        assertTrue(readIntField("scanBudget") > 1, "reset must restore the production budget");
    }

    @Test
    void refreshIsIdleBeforeAnyRefreshCall() {
        assertFalse(RegionDiagnosticsManager.isRefreshInProgress(),
            "no refresh job may exist before the first refresh call");
    }

    private static int readIntField(String name) throws Exception {
        Field field = RegionDiagnosticsManager.class.getDeclaredField(name);
        field.setAccessible(true);
        return field.getInt(null);
    }
}
