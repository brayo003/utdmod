package com.utdmod.ecology;

import com.utdmod.environment.EnvironmentContext;
import com.utdmod.environment.EnvironmentalState;
import org.junit.jupiter.api.Test;

import static org.junit.jupiter.api.Assertions.assertArrayEquals;
import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertTrue;

/**
 * AWE-4 transport operators: bounded conservative litter exchange and neighbour propagule pressure.
 *
 * <p>These tests pin the mathematical contract before the live manager uses it:
 * antisymmetry, conservation, zero flux for equal neighbours, a bounded first-order mixing
 * fraction, no fabricated propagule source, and a bit-identical zero-pressure succession path.
 */
class SpatialEcologyTransportTest {

    private static final double EPS = 1e-15;

    // ---------------------------------------------------------------------------------------------
    // Mixing fraction and pairwise flux.
    // ---------------------------------------------------------------------------------------------

    @Test
    void mixingFractionIsZeroAtZeroAndBoundedByOne() {
        assertEquals(0.0, SpatialEcologyTransport.mixingFraction(0.005, 0.0), 0.0);
        assertEquals(0.0, SpatialEcologyTransport.mixingFraction(0.005, -1.0), 0.0);
        assertEquals(0.0, SpatialEcologyTransport.mixingFraction(Double.NaN, 1.0), 0.0);
        assertTrue(SpatialEcologyTransport.mixingFraction(0.005, 1.0) > 0.0);
        assertTrue(SpatialEcologyTransport.mixingFraction(1000.0, 30.0) <= 1.0);
    }

    @Test
    void mixingFractionSaturatesAtTheSchedulerHorizon() {
        double atHorizon = SpatialEcologyTransport.mixingFraction(0.005, 30.0);
        double beyondHorizon = SpatialEcologyTransport.mixingFraction(0.005, 300.0);
        assertEquals(atHorizon, beyondHorizon, 0.0,
            "a single exchange can never represent more than the AWE-2 catch-up horizon");
    }

    @Test
    void equalNeighboursExchangeNothing() {
        assertEquals(0.0, SpatialEcologyTransport.litterFluxIntoI(0.42, 0.42, 10.0), 0.0);
    }

    @Test
    void fluxIsAntisymmetric() {
        double intoA = SpatialEcologyTransport.litterFluxIntoI(0.20, 0.80, 10.0);
        double intoB = SpatialEcologyTransport.litterFluxIntoI(0.80, 0.20, 10.0);
        assertEquals(-intoA, intoB, 0.0,
            "swapping the endpoints must negate the flux exactly");
        assertTrue(intoA > 0.0, "the poorer unit gains from the richer unit");
    }

    @Test
    void twoLocationExchangeMatchesTheDerivedEquation() {
        double litterI = 0.20;
        double litterJ = 0.80;
        double dt = 10.0;
        double fraction = 0.5 * (1.0 - Math.exp(
            -2.0 * SpatialEcologyTransport.LITTER_EXCHANGE_RATE_PER_SECOND * dt));
        double expected = fraction * (litterJ - litterI);

        double actual = SpatialEcologyTransport.litterFluxIntoI(litterI, litterJ, dt);
        assertEquals(expected, actual, EPS);
        assertEquals(0.6, litterJ - litterI, EPS);
    }

    // ---------------------------------------------------------------------------------------------
    // Applying the exchange to live states.
    // ---------------------------------------------------------------------------------------------

    @Test
    void applyingExchangeConservesTotalAndRespectsBounds() {
        EnvironmentalState a = state(0.20);
        EnvironmentalState b = state(0.80);
        double before = a.litter() + b.litter();

        double delta = SpatialEcologyTransport.litterFluxIntoI(
            a.litter(), b.litter(), 10.0);
        double applied = SpatialEcologyTransport.applyLitterExchange(a, b, delta);

        assertEquals(delta, applied, EPS);
        assertEquals(before, a.litter() + b.litter(), EPS,
            "conservative exchange must preserve the pair total");
        assertTrue(a.litter() > 0.20 && b.litter() < 0.80);
        assertTrue(a.litter() >= 0.0 && a.litter() <= 1.0);
        assertTrue(b.litter() >= 0.0 && b.litter() <= 1.0);
    }

    @Test
    void exchangeCannotPushAStateOutsideTheUnitIntervalAndStillConserves() {
        // The desired flux was computed from an older snapshot; both live states have since moved
        // to a bound. The projection must reduce the transfer symmetrically rather than create or
        // destroy mass.
        EnvironmentalState a = state(1.0);
        EnvironmentalState b = state(0.0);
        double before = a.litter() + b.litter();

        double applied = SpatialEcologyTransport.applyLitterExchange(a, b, 0.3);

        assertEquals(before, a.litter() + b.litter(), EPS);
        assertTrue(applied <= 0.0,
            "a already at the upper bound can only lose, never gain past 1");
        assertTrue(a.litter() >= 0.0 && a.litter() <= 1.0);
        assertTrue(b.litter() >= 0.0 && b.litter() <= 1.0);
    }

    // ---------------------------------------------------------------------------------------------
    // Propagule pressure.
    // ---------------------------------------------------------------------------------------------

    @Test
    void propaguleSourceUsesWoodyCoverOnly() {
        EnvironmentalState state = state(0.3);
        state.setValues(0.1, 0.2, 0.3, 0.4, 0.5, 0.5, 0.5);
        assertEquals(0.7, SpatialEcologyTransport.propaguleSource(state), 1e-12);
        assertEquals(0.0, SpatialEcologyTransport.propaguleSource(new EnvironmentalState()), 0.0,
            "an uninitialized state is not a seed source");
        assertEquals(0.0, SpatialEcologyTransport.propaguleSource(null), 0.0);
    }

    @Test
    void propagulePressureIsZeroWithoutNeighbours() {
        assertEquals(0.0, SpatialEcologyTransport.propagulePressure(null), 0.0);
        assertEquals(0.0, SpatialEcologyTransport.propagulePressure(new double[0]), 0.0);
    }

    @Test
    void propagulePressureIsWeightedDecayedAndBounded() {
        double expected = SpatialEcologyTransport.PROPAGULE_WEIGHT
            * SpatialEcologyTransport.CARDINAL_DECAY_PER_CHUNK;
        assertEquals(expected, SpatialEcologyTransport.propagulePressure(
            new double[] {1, 1, 1, 1}), 1e-15);
        assertTrue(SpatialEcologyTransport.propagulePressure(new double[] {1, 1, 1, 1})
            <= SpatialEcologyTransport.MAX_PROPAGULE_PRESSURE);
        assertEquals(0.0, SpatialEcologyTransport.propagulePressure(
            new double[] {Double.NaN, Double.POSITIVE_INFINITY}), 0.0);
    }

    @Test
    void propagulePressureUsesAtMostFourNeighbours() {
        double four = SpatialEcologyTransport.propagulePressure(new double[] {1, 1, 1, 1});
        double eight = SpatialEcologyTransport.propagulePressure(
            new double[] {1, 1, 1, 1, 0, 0, 0, 0});
        assertEquals(four, eight, 0.0);
    }

    // ---------------------------------------------------------------------------------------------
    // Succession integration: zero pressure is the exact AWE-2.5 path; positive pressure is active.
    // ---------------------------------------------------------------------------------------------

    @Test
    void zeroNeighbourPressureIsBitIdenticalToAwe25() {
        EnvironmentalState a = state(0.15);
        EnvironmentalState b = state(0.15);
        a.setValues(0.20, 0.30, 0.05, 0.0, 0.35, 0.55, 0.10);
        b.setValues(0.20, 0.30, 0.05, 0.0, 0.35, 0.55, 0.10);
        SuccessionState sa = new SuccessionState();
        SuccessionState sb = new SuccessionState();

        SuccessionProcess.Report baseline = SuccessionProcess.step(
            a, EnvironmentContext.temperate(), sa, 0.0, 5.0);
        SuccessionProcess.Report withOverload = SuccessionProcess.step(
            b, EnvironmentContext.temperate(), sb, 0.0, 5.0, 0.0);

        assertArrayEquals(a.toArray(), b.toArray(), 0.0,
            "zero pressure must not perturb a single bit of the AWE-2.5 state");
        assertEquals(baseline.establishment(), withOverload.establishment(), 0.0);
        assertEquals(baseline.establishmentCost(), withOverload.establishmentCost(), 0.0);
        assertEquals(baseline.replacement(), withOverload.replacement(), 0.0);
        assertEquals(sa.soilMaturity(), sb.soilMaturity(), 0.0);
    }

    @Test
    void neighbourPropagulePressureIncreasesEstablishmentWithoutBypassingLocalGates() {
        EnvironmentalState control = state(0.15);
        EnvironmentalState pressured = state(0.15);
        control.setValues(0.05, 0.10, 0.0, 0.0, 0.35, 0.55, 0.05);
        pressured.setValues(0.05, 0.10, 0.0, 0.0, 0.35, 0.55, 0.05);
        SuccessionState sc = new SuccessionState();
        SuccessionState sp = new SuccessionState();

        SuccessionProcess.Report base = SuccessionProcess.step(
            control, EnvironmentContext.fertile(), sc, 0.0, 1.0, 0.0);
        SuccessionProcess.Report boosted = SuccessionProcess.step(
            pressured, EnvironmentContext.fertile(), sp, 0.0, 1.0, 0.09);

        assertTrue(boosted.establishment() > base.establishment(),
            "an established neighbour must increase propagule-driven establishment");
    }

    private static EnvironmentalState state(double litter) {
        EnvironmentalState state = new EnvironmentalState();
        state.setValues(0.0, 0.0, 0.0, 0.0, 0.5, litter, 0.0);
        return state;
    }
}
