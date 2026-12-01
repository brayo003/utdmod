package com.utdmod.coupling;

import org.junit.jupiter.api.Test;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertTrue;

/** Unit contract for the bounded AWE-3 endogenous source. */
class EndogenousCouplingTest {

    @Test
    void sourceClampsToUnitInterval() {
        EndogenousSource source = new EndogenousSource(4.0, -2.0);
        assertEquals(1.0, source.organicMemoryForcing(), 0.0);
        assertEquals(0.0, source.structuralDepthForcing(), 0.0);

        EndogenousSource nan = new EndogenousSource(Double.NaN, Double.POSITIVE_INFINITY);
        assertEquals(0.0, nan.organicMemoryForcing(), 0.0);
        assertEquals(0.0, nan.structuralDepthForcing(), 0.0);
    }

    @Test
    void zeroSourceProducesExactlyZeroIncrements() {
        assertEquals(0.0, EndogenousCoupling.memorySource(0.0, 2.0, EndogenousSource.NONE), 0.0);
        assertEquals(0.0, EndogenousCoupling.memorySource(1.0, 2.0, EndogenousSource.NONE), 0.0);
        assertEquals(0.0, EndogenousCoupling.depthSource(0.0, 2.0, EndogenousSource.NONE), 0.0);
        assertEquals(0.0, EndogenousCoupling.depthSource(1.0, 2.0, EndogenousSource.NONE), 0.0);
    }

    @Test
    void memorySourceIsBoundedAndSaturatesAtCeiling() {
        EndogenousSource full = new EndogenousSource(1.0, 0.0);
        assertEquals(EndogenousCoupling.MEMORY_GAIN_PER_STEP,
            EndogenousCoupling.memorySource(0.0, 2.0, full), 0.0);
        assertEquals(EndogenousCoupling.MEMORY_GAIN_PER_STEP * 0.5,
            EndogenousCoupling.memorySource(1.0, 2.0, full), 1e-18);
        assertEquals(0.0, EndogenousCoupling.memorySource(2.0, 2.0, full), 0.0);
        assertEquals(0.0, EndogenousCoupling.memorySource(9.0, 2.0, full), 0.0);
    }

    @Test
    void depthSourceIsBoundedAndSaturatesAtCeiling() {
        EndogenousSource full = new EndogenousSource(0.0, 1.0);
        assertEquals(EndogenousCoupling.DEPTH_GAIN_PER_STEP,
            EndogenousCoupling.depthSource(0.0, 2.0, full), 0.0);
        assertEquals(EndogenousCoupling.DEPTH_GAIN_PER_STEP * 0.5,
            EndogenousCoupling.depthSource(1.0, 2.0, full), 1e-18);
        assertEquals(0.0, EndogenousCoupling.depthSource(2.0, 2.0, full), 0.0);
        assertEquals(0.0, EndogenousCoupling.depthSource(9.0, 2.0, full), 0.0);
    }

    @Test
    void sourcesAreFiniteAndBoundedOverExtremeSweep() {
        for (int i = 0; i <= 1000; i++) {
            double signal = i / 1000.0;
            double state = i / 250.0;
            double gM = EndogenousCoupling.memorySource(state, 2.0,
                new EndogenousSource(signal, signal));
            double gD = EndogenousCoupling.depthSource(state, 2.0,
                new EndogenousSource(signal, signal));
            assertTrue(Double.isFinite(gM) && gM >= 0.0
                && gM <= EndogenousCoupling.MEMORY_GAIN_PER_STEP);
            assertTrue(Double.isFinite(gD) && gD >= 0.0
                && gD <= EndogenousCoupling.DEPTH_GAIN_PER_STEP);
        }
    }

    @Test
    void nullProviderYieldsNone() {
        EndogenousCoupling.clearProvider();
        assertFalse(EndogenousCoupling.hasProvider());
        assertEquals(EndogenousSource.NONE, EndogenousCoupling.sample(null, null));
    }

    @Test
    void structuralResistanceSourceIsZeroWhenDisabledOrForcingAbsent() {
        EndogenousSource withResistance = new EndogenousSource(0.0, 0.0, 1.0);
        assertEquals(0.0, EndogenousCoupling.structuralResistanceSource(
            0.0, withResistance, 0.0), 0.0);
        assertEquals(0.0, EndogenousCoupling.structuralResistanceSource(
            0.0, withResistance, -1.0), 0.0);
        assertEquals(0.0, EndogenousCoupling.structuralResistanceSource(
            0.0, withResistance, Double.NaN), 0.0);
        assertEquals(0.0, EndogenousCoupling.structuralResistanceSource(
            0.0, EndogenousSource.NONE, EndogenousCoupling.STRUCTURAL_RESISTANCE_GAIN_PER_STEP), 0.0);
    }

    @Test
    void structuralResistanceSourceSaturatesWithHeadroom() {
        EndogenousSource full = new EndogenousSource(0.0, 0.0, 1.0);
        double gain = 0.01;
        assertEquals(gain, EndogenousCoupling.structuralResistanceSource(0.0, full, gain), 0.0);
        assertEquals(gain * 0.5, EndogenousCoupling.structuralResistanceSource(0.5, full, gain), 0.0);
        assertEquals(0.0, EndogenousCoupling.structuralResistanceSource(1.0, full, gain), 0.0);
        assertEquals(0.0, EndogenousCoupling.structuralResistanceSource(2.0, full, gain), 0.0);
    }

    @Test
    void structuralResistanceSourceIsFiniteAndBoundedOverSweep() {
        for (int i = 0; i <= 1000; i++) {
            double forcing = i / 1000.0;
            double s = i / 500.0;
            double g = EndogenousCoupling.structuralResistanceSource(s,
                new EndogenousSource(0.0, 0.0, forcing),
                EndogenousCoupling.STRUCTURAL_RESISTANCE_GAIN_PER_STEP);
            assertTrue(Double.isFinite(g) && g >= 0.0
                && g <= EndogenousCoupling.STRUCTURAL_RESISTANCE_GAIN_PER_STEP);
        }
    }
}
