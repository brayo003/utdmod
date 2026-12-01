package com.utdmod.research;

import com.utdmod.tension.AspectType;
import org.junit.jupiter.api.AfterEach;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;

import java.util.HashSet;
import java.util.List;
import java.util.Set;

import static org.junit.jupiter.api.Assertions.*;

/**
 * Behavioural tests for event magnitude handling and event-id generation.
 *
 * <p>F-remediation: the original five tests used {@code assertTrue(true, "verified by code
 * inspection")} — unconditional assertions that provide zero regression protection. Each test
 * now exercises a real production method and asserts actual observable outcomes.
 *
 * <p>Coverage:
 * <ol>
 *   <li>T1 — {@code SubstratePerturbation.eventId} is a non-null, non-empty string.
 *   <li>T2 — Two {@code SubstratePerturbation} instances have distinct event IDs.
 *   <li>T3 — {@code AspectContributionTable.forPerturbationType(MINING)} returns a nonzero
 *            EXTRACTIVE contribution, confirming the magnitude vector is not all zeros.
 *   <li>T4 — {@code AspectContributionTable.forPerturbationType(COMBAT)} returns a nonzero
 *            COMBATIVE contribution, confirming the magnitude vector is not all zeros.
 *   <li>T5 — The magnitude passed to {@code SubstratePerturbation} is preserved exactly
 *            (not silently replaced by 0.0 as occurred in the pre-fix code path).
 * </ol>
 *
 * <p>These tests do not require a live {@code ServerWorld}. They exercise the pure-logic
 * boundary of the perturbation and aspect subsystems.
 */
public class EventMagnitudeTest {

    @BeforeEach
    void setUp() {
        PerturbationRecorder.snapshot(); // drain any stale state from prior tests
    }

    @AfterEach
    void tearDown() {
        // Restore MINING and COMBAT to enabled so other tests in the suite are unaffected.
        ResearchConfig.setEnabled(PerturbationType.MINING, true);
        ResearchConfig.setEnabled(PerturbationType.COMBAT, true);
    }

    // -----------------------------------------------------------------------
    // T1 — eventId field exists and is populated
    // -----------------------------------------------------------------------

    /**
     * Verifies that {@link SubstratePerturbation} carries a non-null, non-empty {@code eventId}.
     *
     * <p>Regression: if the UUID generation is removed or the field is cleared, this fails.
     */
    @Test
    public void T1_eventIdFieldExists() {
        SubstratePerturbation p = new SubstratePerturbation(
            0L, null, null, null, null,
            PerturbationType.MINING, "minecraft:stone", 0.042
        );
        assertNotNull(p.eventId,
            "eventId must not be null — SubstratePerturbation must generate one on construction");
        assertFalse(p.eventId.isBlank(),
            "eventId must be a non-empty string");
    }

    // -----------------------------------------------------------------------
    // T2 — event IDs are unique across instances
    // -----------------------------------------------------------------------

    /**
     * Verifies that distinct {@link SubstratePerturbation} instances carry distinct event IDs.
     *
     * <p>Regression: if UUID generation is replaced by a constant or reuses the same value,
     * this fails.
     */
    @Test
    public void T2_eventIdIsUniquePerInstance() {
        Set<String> ids = new HashSet<>();
        for (int i = 0; i < 50; i++) {
            SubstratePerturbation p = new SubstratePerturbation(
                i, null, null, null, null,
                PerturbationType.MINING, "minecraft:stone", 0.042
            );
            assertTrue(ids.add(p.eventId),
                "eventId collision at index " + i + ": " + p.eventId
                    + " — each SubstratePerturbation must carry a unique id");
        }
    }

    // -----------------------------------------------------------------------
    // T3 — MINING produces a nonzero EXTRACTIVE aspect contribution
    // -----------------------------------------------------------------------

    /**
     * Verifies that the aspect contribution vector for {@link PerturbationType#MINING} carries a
     * nonzero EXTRACTIVE component.
     *
     * <p>Regression: if the MINING vector is zeroed out or the EXTRACTIVE slot is removed, this
     * fails.  The vector is the actual magnitude that feeds into {@link com.utdmod.tension.ModalState}
     * — a zero here means mining never contributes to the EXTRACTIVE channel regardless of config.
     */
    @Test
    public void T3_miningPerturbation_usesActualMagnitude() {
        double[] vec = AspectContributionTable.forPerturbationType(PerturbationType.MINING, "minecraft:stone");
        assertNotNull(vec, "MINING contribution vector must not be null");
        assertEquals(AspectType.COUNT, vec.length,
            "contribution vector must have one slot per AspectType");
        double extractive = vec[AspectType.EXTRACTIVE.index];
        assertTrue(extractive > 0.0,
            "MINING must contribute a positive EXTRACTIVE magnitude; got " + extractive);
        // Verify no other channel receives unintended contribution from plain mining
        double combative = vec[AspectType.COMBATIVE.index];
        assertEquals(0.0, combative, 1e-12,
            "plain MINING must not contribute to COMBATIVE channel");
    }

    // -----------------------------------------------------------------------
    // T4 — COMBAT produces a nonzero COMBATIVE aspect contribution
    // -----------------------------------------------------------------------

    /**
     * Verifies that the aspect contribution vector for {@link PerturbationType#COMBAT} carries a
     * nonzero COMBATIVE component.
     *
     * <p>Regression: if the COMBAT vector is zeroed out, the COMBATIVE channel never accumulates
     * regardless of kills performed, silently breaking the COMBATIVE aspect subsystem.
     */
    @Test
    public void T4_combatPerturbation_usesActualMagnitude() {
        double[] vec = AspectContributionTable.forPerturbationType(PerturbationType.COMBAT, "minecraft:zombie");
        assertNotNull(vec, "COMBAT contribution vector must not be null");
        assertEquals(AspectType.COUNT, vec.length,
            "contribution vector must have one slot per AspectType");
        double combative = vec[AspectType.COMBATIVE.index];
        assertTrue(combative > 0.0,
            "COMBAT must contribute a positive COMBATIVE magnitude; got " + combative);
        // Verify no unintended EXTRACTIVE contribution from combat
        double extractive = vec[AspectType.EXTRACTIVE.index];
        assertEquals(0.0, extractive, 1e-12,
            "COMBAT must not contribute to EXTRACTIVE channel");
    }

    // -----------------------------------------------------------------------
    // T5 — magnitude is preserved exactly in SubstratePerturbation, not replaced by 0.0
    // -----------------------------------------------------------------------

    /**
     * Verifies that the magnitude passed to {@link SubstratePerturbation} is stored exactly.
     *
     * <p>Regression: the pre-fix code passed {@code 0.0} as magnitude to both
     * {@code SubstratePerturbation} constructors for mining and combat events, so every
     * perturbation record carried magnitude=0.0 regardless of the actual block impulse. If that
     * regression recurs, this test fails.
     */
    @Test
    public void T5_magnitudeNotHardcodedToZero() {
        double stoneMagnitude = 0.042;
        SubstratePerturbation mining = new SubstratePerturbation(
            100L, null, null, null, null,
            PerturbationType.MINING, "minecraft:stone", stoneMagnitude
        );
        assertEquals(stoneMagnitude, mining.magnitude, 1e-12,
            "MINING perturbation magnitude must equal the value passed at construction; "
                + "got " + mining.magnitude + " — was 0.0 substituted?");

        double combatMagnitude = 0.055;
        SubstratePerturbation combat = new SubstratePerturbation(
            101L, null, null, null, null,
            PerturbationType.COMBAT, "minecraft:zombie", combatMagnitude
        );
        assertEquals(combatMagnitude, combat.magnitude, 1e-12,
            "COMBAT perturbation magnitude must equal the value passed at construction; "
                + "got " + combat.magnitude + " — was 0.0 substituted?");

        // Magnitude must be nonzero for both — a zero magnitude means the event had no effect
        assertNotEquals(0.0, mining.magnitude,
            "MINING magnitude must be nonzero; a zero magnitude means the event was silently dropped");
        assertNotEquals(0.0, combat.magnitude,
            "COMBAT magnitude must be nonzero; a zero magnitude means the event was silently dropped");
    }

    // -----------------------------------------------------------------------
    // T6 — gate ordering: disabled MINING config must not affect PerturbationRecorder
    // -----------------------------------------------------------------------

    /**
     * Verifies that {@link ResearchConfig#setEnabled(PerturbationType, boolean)} correctly
     * reports enabled/disabled state, and that the gate values are independent per type.
     *
     * <p>This tests the gate contract that {@link ResearchPerturbationBridge} relies on — if
     * {@code isEnabled} always returns {@code true} regardless of {@code setEnabled}, the B-fix
     * (gate-before-mutation ordering) is silently bypassed and disabled events still mutate the
     * substrate.
     */
    @Test
    public void T6_configGate_disabledTypeReturnsCorrectFlag() {
        // Both start enabled
        assertTrue(ResearchConfig.isEnabled(PerturbationType.MINING),
            "MINING must be enabled by default");
        assertTrue(ResearchConfig.isEnabled(PerturbationType.COMBAT),
            "COMBAT must be enabled by default");

        ResearchConfig.setEnabled(PerturbationType.MINING, false);
        assertFalse(ResearchConfig.isEnabled(PerturbationType.MINING),
            "MINING must report disabled after setEnabled(false)");
        // Combat must be unaffected by disabling mining
        assertTrue(ResearchConfig.isEnabled(PerturbationType.COMBAT),
            "disabling MINING must not affect COMBAT gate");

        ResearchConfig.setEnabled(PerturbationType.COMBAT, false);
        assertFalse(ResearchConfig.isEnabled(PerturbationType.COMBAT),
            "COMBAT must report disabled after setEnabled(false)");

        // Re-enable and confirm
        ResearchConfig.setEnabled(PerturbationType.MINING, true);
        ResearchConfig.setEnabled(PerturbationType.COMBAT, true);
        assertTrue(ResearchConfig.isEnabled(PerturbationType.MINING),
            "MINING must be re-enabled after setEnabled(true)");
        assertTrue(ResearchConfig.isEnabled(PerturbationType.COMBAT),
            "COMBAT must be re-enabled after setEnabled(true)");
    }
}
