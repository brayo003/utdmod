package com.utdmod.environment;

import org.junit.jupiter.api.Test;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertTrue;

/** Normalization and clamping of {@link EnvironmentContext}. */
class EnvironmentContextTest {

    @Test
    void valuesAreClampedToUnitRange() {
        EnvironmentContext ctx = EnvironmentContext.of(-3.0, 5.0, Double.NaN, 0.5, 2.0);
        assertEquals(0.0, ctx.temperature(), 0.0);
        assertEquals(1.0, ctx.moisture(), 0.0);
        assertEquals(0.0, ctx.elevation(), 0.0);
        assertEquals(0.5, ctx.substrateQuality(), 0.0);
        assertEquals(1.0, ctx.waterProximity(), 0.0);
    }

    @Test
    void presetsAreFiniteAndDistinct() {
        assertTrue(EnvironmentContext.temperate().isFinite());
        assertTrue(EnvironmentContext.barren().isFinite());
        assertTrue(EnvironmentContext.fertile().isFinite());
        assertTrue(EnvironmentContext.fertile().substrateQuality()
            > EnvironmentContext.barren().substrateQuality());
        assertTrue(EnvironmentContext.fertile().waterProximity()
            > EnvironmentContext.barren().waterProximity());
    }

    @Test
    void nonFiniteInputYieldsFiniteContext() {
        EnvironmentContext ctx = EnvironmentContext.of(
            Double.POSITIVE_INFINITY, Double.NEGATIVE_INFINITY, Double.NaN,
            Double.NaN, Double.NaN);
        assertTrue(ctx.isFinite());
        assertEquals(0.0, ctx.temperature(), 0.0);
    }
}
