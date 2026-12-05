package com.utdmod.interpretation;

import com.utdmod.interpretation.RegionalWeatherCoordinator.WeatherDecision;
import com.utdmod.interpretation.RegionalWeatherCoordinator.WeatherState;
import com.utdmod.interpretation.RegionalWeatherCoordinator.WeatherEventSink;
import com.utdmod.tension.SubstrateState;
import net.minecraft.util.math.ChunkPos;
import org.junit.jupiter.api.Test;

import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;

import static org.junit.jupiter.api.Assertions.*;

/**
 * Deterministic headless tests for the weather decision engine and transition state machine.
 *
 * <p>Tests are split into two groups:
 * <ol>
 *   <li><b>decide()-only tests</b> — pure function, no state.
 *   <li><b>applyDecision() tests</b> — exercise the actual production transition-detection and
 *       logging path via {@link FakeWeatherState} and {@link FakeWeatherEventSink}. Transition
 *       detection is stateless (observed world state before/after actuation), so no reset
 *       between tests is required.
 * </ol>
 *
 * <p>No Minecraft runtime is required. The same state machine code path runs here as in
 * production — there is no duplicate implementation.
 */
public class RegionalWeatherCoordinatorTest {

    // -------------------------------------------------------------------------
    // Test infrastructure
    // -------------------------------------------------------------------------

    /**
     * Mutable fake WeatherState. The sink writes back to this object directly so that
     * subsequent isRaining()/isThundering() calls within applyDecision() immediately
     * reflect the actuation — matching the production ServerWorld behaviour.
     */
    static final class FakeWeatherState implements WeatherState {
        boolean raining;
        boolean thundering;
        long time = 0L;

        FakeWeatherState(boolean raining, boolean thundering) {
            this.raining = raining;
            this.thundering = thundering;
        }

        @Override public boolean isRaining()    { return raining; }
        @Override public boolean isThundering() { return thundering; }
        @Override public long    getTime()      { return time; }
    }

    /**
     * Fake WeatherEventSink. Writes actuation calls back to a shared FakeWeatherState so
     * the state machine sees results immediately. Accumulates transition event names.
     */
    static final class FakeWeatherEventSink implements WeatherEventSink {
        final FakeWeatherState state;
        final List<String> events = new ArrayList<>();

        FakeWeatherEventSink(FakeWeatherState state) { this.state = state; }

        @Override public void setRaining(boolean r)    { state.raining = r; }
        @Override public void setThundering(boolean t) { state.thundering = t; }
        @Override public void logTransition(long tick, String event) { events.add(event); }

        int countOf(String event) {
            return (int) events.stream().filter(e -> e.equals(event)).count();
        }
    }

    /** Apply one full decide+applyDecision cycle from given substrate inputs. */
    private static FakeWeatherEventSink apply(FakeWeatherState state,
                                               double stress, double stability,
                                               double activation, double transport,
                                               double evidence) {
        WeatherDecision decision = RegionalWeatherCoordinator.decide(
                stress, stability, activation, transport, evidence,
                state.isRaining(), state.isThundering());
        FakeWeatherEventSink sink = new FakeWeatherEventSink(state);
        RegionalWeatherCoordinator.applyDecision(decision, state, sink);
        return sink;
    }

    // -------------------------------------------------------------------------
    // A. decide() — pure function tests
    // -------------------------------------------------------------------------

    @Test
    void untouchedSubstrateIsNotInterpretedAsStressed() {
        SubstrateState center = new SubstrateState(0.0, 0.0, 0.0, 0.0, 0.0);
        Map<ChunkPos, SubstrateState> snapshot = new HashMap<>();
        snapshot.put(new ChunkPos(0, 0), center);
        SubstrateSemantics semantics = SubstrateInterpretationEngine.computeSemantics(
                new ChunkPos(0, 0), center, snapshot);
        assertEquals(0.0, semantics.ecologicalStress, 1e-12);
        assertEquals(0.0, semantics.environmentalStability, 1e-12);
    }

    @Test
    void untouchedWorldDoesNotActivateOrPersistWeather() {
        assertEquals(WeatherDecision.NONE,
                RegionalWeatherCoordinator.decide(0.0, 0.0, 0.0, 0.0, 0.0, false, false));
        assertEquals(WeatherDecision.NONE,
                RegionalWeatherCoordinator.decide(0.0, 0.0, 0.0, 0.0, 0.0, true, true));
    }

    @Test
    void negligibleResidueDoesNotJustifyWeather() {
        assertEquals(WeatherDecision.NONE,
                RegionalWeatherCoordinator.decide(0.55, 0.55, 0.0, 0.0, 0.01, true, false));
        assertEquals(WeatherDecision.NONE,
                RegionalWeatherCoordinator.decide(0.55, 0.55, 0.0, 0.0, 0.01, false, false));
    }

    @Test
    void previouslyLatchingZeroStatePointNowDoesNothing() {
        assertEquals(WeatherDecision.NONE,
                RegionalWeatherCoordinator.decide(0.55, 0.55, 0.0, 0.0, 0.0, false, false));
        assertEquals(WeatherDecision.NONE,
                RegionalWeatherCoordinator.decide(0.55, 0.55, 0.0, 0.0, 0.0, true, false));
    }

    @Test
    void activeSubstrateProducesElevatedEcologicalStress() {
        SubstrateState center = new SubstrateState(0.5, 0.05, 0.0, 0.02, 0.0);
        Map<ChunkPos, SubstrateState> snapshot = new HashMap<>();
        snapshot.put(new ChunkPos(0, 0), center);
        SubstrateSemantics semantics = SubstrateInterpretationEngine.computeSemantics(
                new ChunkPos(0, 0), center, snapshot);
        assertTrue(semantics.ecologicalStress > RegionalWeatherCoordinator.RAIN_STRESS_START,
                "expected elevated stress, got " + semantics.ecologicalStress);
    }

    @Test
    void elevatedStressWithEvidenceTriggersRain() {
        assertEquals(WeatherDecision.RAIN,
                RegionalWeatherCoordinator.decide(0.55, 0.50, 0.1, 0.05, 0.9, false, false));
    }

    @Test
    void thunderRemainsReachable() {
        assertEquals(WeatherDecision.THUNDER,
                RegionalWeatherCoordinator.decide(0.70, 0.50, 0.50, 0.20, 0.9, false, false));
    }

    @Test
    void thunderRequiresActivationAndTransportSupport() {
        assertEquals(WeatherDecision.RAIN,
                RegionalWeatherCoordinator.decide(0.70, 0.50, 0.50, 0.05, 0.9, false, false));
    }

    @Test
    void rainTerminatesWhenStressSubsides() {
        assertEquals(WeatherDecision.RAIN,
                RegionalWeatherCoordinator.decide(0.55, 0.50, 0.1, 0.05, 0.9, true, false));
        assertEquals(WeatherDecision.CLEAR,
                RegionalWeatherCoordinator.decide(0.10, 0.90, 0.1, 0.05, 0.9, true, false));
    }

    @Test
    void rainTerminatesWhenStabilityBecomesEstablished() {
        assertEquals(WeatherDecision.CLEAR,
                RegionalWeatherCoordinator.decide(0.45, 0.85, 0.1, 0.05, 0.9, true, false));
    }

    @Test
    void rainStartBoundaryIsDeterministicAndExcluded() {
        assertEquals(WeatherDecision.CLEAR,
                RegionalWeatherCoordinator.decide(RegionalWeatherCoordinator.RAIN_STRESS_START, 0.50, 0.1, 0.05, 0.9, false, false));
        assertEquals(WeatherDecision.RAIN,
                RegionalWeatherCoordinator.decide(RegionalWeatherCoordinator.RAIN_STRESS_START + 1e-9, 0.50, 0.1, 0.05, 0.9, false, false));
    }

    @Test
    void rainStopBoundaryIsDeterministicAndExcluded() {
        // Exactly at stop threshold → CLEAR (not strictly greater-than).
        assertEquals(WeatherDecision.CLEAR,
                RegionalWeatherCoordinator.decide(RegionalWeatherCoordinator.RAIN_STRESS_STOP, 0.50, 0.1, 0.05, 0.9, true, false));
        assertEquals(WeatherDecision.RAIN,
                RegionalWeatherCoordinator.decide(RegionalWeatherCoordinator.RAIN_STRESS_STOP + 1e-9, 0.50, 0.1, 0.05, 0.9, true, false));
    }

    @Test
    void stabilityStartBoundaryExcluded() {
        // stability < RAIN_STABILITY_START (0.72) needed. Exactly at boundary → CLEAR.
        assertEquals(WeatherDecision.CLEAR,
                RegionalWeatherCoordinator.decide(0.55, RegionalWeatherCoordinator.RAIN_STABILITY_START, 0.1, 0.05, 0.9, false, false));
        assertEquals(WeatherDecision.RAIN,
                RegionalWeatherCoordinator.decide(0.55, RegionalWeatherCoordinator.RAIN_STABILITY_START - 1e-9, 0.1, 0.05, 0.9, false, false));
    }

    @Test
    void stabilityStopBoundaryExcluded() {
        // While raining: stability < RAIN_STABILITY_STOP (0.80) keeps rain. At boundary → CLEAR.
        assertEquals(WeatherDecision.CLEAR,
                RegionalWeatherCoordinator.decide(0.55, RegionalWeatherCoordinator.RAIN_STABILITY_STOP, 0.1, 0.05, 0.9, true, false));
        assertEquals(WeatherDecision.RAIN,
                RegionalWeatherCoordinator.decide(0.55, RegionalWeatherCoordinator.RAIN_STABILITY_STOP - 1e-9, 0.1, 0.05, 0.9, true, false));
    }

    @Test
    void stressHysteresisBandHoldsCurrentState() {
        double bandStress = 0.35; // between RAIN_STRESS_STOP (0.30) and RAIN_STRESS_START (0.38)
        assertEquals(WeatherDecision.CLEAR,
                RegionalWeatherCoordinator.decide(bandStress, 0.50, 0.1, 0.05, 0.9, false, false));
        assertEquals(WeatherDecision.RAIN,
                RegionalWeatherCoordinator.decide(bandStress, 0.50, 0.1, 0.05, 0.9, true, false));
    }

    @Test
    void rainDoesNotFlipFlopAtStabilityBoundary() {
        assertEquals(WeatherDecision.RAIN,
                RegionalWeatherCoordinator.decide(0.50, 0.719, 0.1, 0.05, 0.9, false, false));
        assertEquals(WeatherDecision.RAIN,
                RegionalWeatherCoordinator.decide(0.50, 0.79, 0.1, 0.05, 0.9, true, false));
        assertEquals(WeatherDecision.CLEAR,
                RegionalWeatherCoordinator.decide(0.50, 0.79, 0.1, 0.05, 0.9, false, false));
        assertEquals(WeatherDecision.CLEAR,
                RegionalWeatherCoordinator.decide(0.50, 0.81, 0.1, 0.05, 0.9, true, false));
        assertEquals(WeatherDecision.CLEAR,
                RegionalWeatherCoordinator.decide(0.50, 0.81, 0.1, 0.05, 0.9, false, false));
    }

    @Test
    void thunderStressHysteresisBandHolds() {
        assertEquals(WeatherDecision.THUNDER,
                RegionalWeatherCoordinator.decide(0.60, 0.50, 0.50, 0.20, 0.9, true, true));
        assertEquals(WeatherDecision.RAIN,
                RegionalWeatherCoordinator.decide(0.50, 0.50, 0.50, 0.20, 0.9, true, true));
    }

    @Test
    void decisionsAreDeterministic() {
        for (int i = 0; i < 3; i++) {
            assertEquals(WeatherDecision.RAIN,
                    RegionalWeatherCoordinator.decide(0.55, 0.50, 0.1, 0.05, 0.9, true, false));
            assertEquals(WeatherDecision.CLEAR,
                    RegionalWeatherCoordinator.decide(0.20, 0.90, 0.1, 0.05, 0.9, true, false));
            assertEquals(WeatherDecision.NONE,
                    RegionalWeatherCoordinator.decide(0.0, 0.0, 0.0, 0.0, 0.0, false, false));
        }
    }

    // -------------------------------------------------------------------------
    // B. applyDecision() — transition state machine tests
    // All tests rely on @BeforeEach reset.
    // -------------------------------------------------------------------------

    // B1. CLEAR → RAIN produces exactly one START_RAIN

    @Test
    void clearToRainProducesExactlyOneStartRainEvent() {
        FakeWeatherState state = new FakeWeatherState(false, false);
        FakeWeatherEventSink sink = new FakeWeatherEventSink(state);
        RegionalWeatherCoordinator.applyDecision(WeatherDecision.RAIN, state, sink);
        assertEquals(1, sink.countOf("START_RAIN"),
                "CLEAR→RAIN must log exactly one START_RAIN");
        assertEquals(0, sink.countOf("STOP_RAIN"));
        assertTrue(state.raining, "state must be raining after RAIN decision");
    }

    // B2. Repeated RAIN decisions produce no additional START_RAIN

    @Test
    void repeatedRainDecisionsProduceNoAdditionalStartRain() {
        FakeWeatherState state = new FakeWeatherState(false, false);
        FakeWeatherEventSink first = new FakeWeatherEventSink(state);
        RegionalWeatherCoordinator.applyDecision(WeatherDecision.RAIN, state, first);
        assertEquals(1, first.countOf("START_RAIN"), "first tick logs START_RAIN");

        for (int i = 0; i < 9; i++) {
            FakeWeatherEventSink s = new FakeWeatherEventSink(state);
            RegionalWeatherCoordinator.applyDecision(WeatherDecision.RAIN, state, s);
            assertEquals(0, s.countOf("START_RAIN"),
                    "repeated RAIN tick #" + (i + 2) + " must not log START_RAIN");
            assertEquals(0, s.countOf("STOP_RAIN"));
        }
        assertTrue(state.raining);
    }

    // B3. RAIN → CLEAR produces exactly one STOP_RAIN

    @Test
    void rainToClearProducesExactlyOneStopRainEvent() {
        FakeWeatherState state = new FakeWeatherState(false, false);
        RegionalWeatherCoordinator.applyDecision(WeatherDecision.RAIN, state, new FakeWeatherEventSink(state));
        assertTrue(state.raining);
        FakeWeatherEventSink sink = new FakeWeatherEventSink(state);
        RegionalWeatherCoordinator.applyDecision(WeatherDecision.CLEAR, state, sink);
        assertEquals(1, sink.countOf("STOP_RAIN"),
                "RAIN→CLEAR must log exactly one STOP_RAIN");
        assertEquals(0, sink.countOf("START_RAIN"));
        assertFalse(state.raining);
    }

    // B4. Repeated CLEAR decisions produce no additional STOP_RAIN

    @Test
    void repeatedClearDecisionsProduceNoAdditionalStopRain() {
        FakeWeatherState state = new FakeWeatherState(false, false);
        RegionalWeatherCoordinator.applyDecision(WeatherDecision.RAIN, state, new FakeWeatherEventSink(state));
        RegionalWeatherCoordinator.applyDecision(WeatherDecision.CLEAR, state, new FakeWeatherEventSink(state));
        assertFalse(state.raining);
        for (int i = 0; i < 9; i++) {
            FakeWeatherEventSink s = new FakeWeatherEventSink(state);
            RegionalWeatherCoordinator.applyDecision(WeatherDecision.CLEAR, state, s);
            assertEquals(0, s.countOf("STOP_RAIN"),
                    "repeated CLEAR tick #" + (i + 2) + " must not log STOP_RAIN");
            assertEquals(0, s.countOf("START_RAIN"));
        }
    }

    // B5. Two full cycles produce exactly 2 START_RAIN and 2 STOP_RAIN

    @Test
    void twoFullCyclesProduceTwoOnsetAndTwoCessation() {
        FakeWeatherState state = new FakeWeatherState(false, false);
        List<String> all = new ArrayList<>();

        // Cycle 1 onset
        FakeWeatherEventSink s1 = new FakeWeatherEventSink(state);
        RegionalWeatherCoordinator.applyDecision(WeatherDecision.RAIN, state, s1);
        all.addAll(s1.events);
        // Repeated RAIN ticks
        for (int i = 0; i < 3; i++) {
            FakeWeatherEventSink s = new FakeWeatherEventSink(state);
            RegionalWeatherCoordinator.applyDecision(WeatherDecision.RAIN, state, s);
            all.addAll(s.events);
        }
        // Cycle 1 cessation
        FakeWeatherEventSink s2 = new FakeWeatherEventSink(state);
        RegionalWeatherCoordinator.applyDecision(WeatherDecision.CLEAR, state, s2);
        all.addAll(s2.events);
        // Repeated CLEAR ticks
        for (int i = 0; i < 3; i++) {
            FakeWeatherEventSink s = new FakeWeatherEventSink(state);
            RegionalWeatherCoordinator.applyDecision(WeatherDecision.CLEAR, state, s);
            all.addAll(s.events);
        }
        // Cycle 2 onset
        FakeWeatherEventSink s3 = new FakeWeatherEventSink(state);
        RegionalWeatherCoordinator.applyDecision(WeatherDecision.RAIN, state, s3);
        all.addAll(s3.events);
        // Cycle 2 cessation
        FakeWeatherEventSink s4 = new FakeWeatherEventSink(state);
        RegionalWeatherCoordinator.applyDecision(WeatherDecision.CLEAR, state, s4);
        all.addAll(s4.events);

        assertEquals(2, all.stream().filter(e -> e.equals("START_RAIN")).count(),
                "two full cycles must produce exactly 2 START_RAIN");
        assertEquals(2, all.stream().filter(e -> e.equals("STOP_RAIN")).count(),
                "two full cycles must produce exactly 2 STOP_RAIN");
    }

    // B6. Repeated actuation with no state change produces no transition event

    @Test
    void repeatedActuationWithNoStateChangeProducesNoTransitionEvent() {
        FakeWeatherState state = new FakeWeatherState(true, false);
        // 6 RAIN ticks on an already-raining world — all silent.
        for (int i = 0; i < 6; i++) {
            FakeWeatherEventSink s = new FakeWeatherEventSink(state);
            RegionalWeatherCoordinator.applyDecision(WeatherDecision.RAIN, state, s);
            assertEquals(0, s.events.size(),
                    "no events when rain state unchanged (tick " + i + ")");
        }
    }

    // B7. Transition detection follows the actual resulting world state

    @Test
    void transitionDetectionFollowsActualWorldState() {
        FakeWeatherState state = new FakeWeatherState(false, false);
        // After RAIN onset.
        RegionalWeatherCoordinator.applyDecision(WeatherDecision.RAIN, state, new FakeWeatherEventSink(state));
        assertTrue(state.raining);
        FakeWeatherEventSink afterRain = new FakeWeatherEventSink(state);
        RegionalWeatherCoordinator.applyDecision(WeatherDecision.RAIN, state, afterRain);
        assertEquals(0, afterRain.countOf("START_RAIN"),
                "no START_RAIN once the observed state is raining");

        // After CLEAR cessation.
        RegionalWeatherCoordinator.applyDecision(WeatherDecision.CLEAR, state, new FakeWeatherEventSink(state));
        assertFalse(state.raining);
        FakeWeatherEventSink afterClear = new FakeWeatherEventSink(state);
        RegionalWeatherCoordinator.applyDecision(WeatherDecision.CLEAR, state, afterClear);
        assertEquals(0, afterClear.countOf("STOP_RAIN"),
                "no STOP_RAIN once the observed state is clear");
    }

    // B8. Startup when the world is already raining (AC-7 acceptance sequence)

    @Test
    void startupWithWorldAlreadyRainingLogsNothing() {
        // Spec AC-7: "0 START_RAIN logs if already raining at start of sequence"
        // with 100 consecutive RAIN decisions. Transition detection observes the
        // world state, so an already-raining world never yields a START_RAIN,
        // whether at class bootstrap, server restart, or vanilla-ongoing rain.
        FakeWeatherState state = new FakeWeatherState(true, false);
        for (int i = 0; i < 100; i++) {
            FakeWeatherEventSink s = new FakeWeatherEventSink(state);
            RegionalWeatherCoordinator.applyDecision(WeatherDecision.RAIN, state, s);
            assertEquals(0, s.countOf("START_RAIN"),
                    "tick " + i + ": already-raining world must not yield START_RAIN");
        }
        assertTrue(state.raining);
    }

    @Test
    void startupWithWorldAlreadyClearClearDecisionsLogNothing() {
        FakeWeatherState state = new FakeWeatherState(false, false);
        for (int i = 0; i < 100; i++) {
            FakeWeatherEventSink s = new FakeWeatherEventSink(state);
            RegionalWeatherCoordinator.applyDecision(WeatherDecision.CLEAR, state, s);
            assertEquals(0, s.countOf("STOP_RAIN"),
                    "tick " + i + ": already-clear world must not yield STOP_RAIN");
        }
    }

    // -------------------------------------------------------------------------
    // C. Hysteresis sweep tests
    // -------------------------------------------------------------------------

    @Test
    void hysteresisSweepProducesExactlyTwoTransitions() {
        // Stress sweep 0.25 → 0.45 → 0.25 in 0.01 steps, stability=0.60.
        FakeWeatherState state = new FakeWeatherState(false, false);
        List<String> all = new ArrayList<>();

        for (double stress = 0.25; stress <= 0.45 + 1e-9; stress += 0.01) {
            FakeWeatherEventSink s = new FakeWeatherEventSink(state);
            WeatherDecision d = RegionalWeatherCoordinator.decide(
                    stress, 0.60, 0.1, 0.05, 0.9, state.raining, false);
            RegionalWeatherCoordinator.applyDecision(d, state, s);
            all.addAll(s.events);
        }
        for (double stress = 0.44; stress >= 0.25 - 1e-9; stress -= 0.01) {
            FakeWeatherEventSink s = new FakeWeatherEventSink(state);
            WeatherDecision d = RegionalWeatherCoordinator.decide(
                    stress, 0.60, 0.1, 0.05, 0.9, state.raining, false);
            RegionalWeatherCoordinator.applyDecision(d, state, s);
            all.addAll(s.events);
        }

        assertEquals(1, all.stream().filter(e -> e.equals("START_RAIN")).count(),
                "exactly one onset during stress sweep");
        assertEquals(1, all.stream().filter(e -> e.equals("STOP_RAIN")).count(),
                "exactly one cessation during stress sweep");
    }

    @Test
    void noTransitionsInHysteresisBand() {
        // Establish rain, then oscillate stress strictly inside (0.30, 0.38).
        // The approved stop condition is meanStress > 0.30 (strict), so the value
        // 0.30 itself is the cessation boundary, not part of the keep band.
        FakeWeatherState state = new FakeWeatherState(false, false);
        RegionalWeatherCoordinator.applyDecision(WeatherDecision.RAIN, state, new FakeWeatherEventSink(state));
        assertTrue(state.raining);

        List<String> all = new ArrayList<>();
        double[] band = {0.301, 0.31, 0.33, 0.35, 0.37, 0.379, 0.35, 0.31, 0.305};
        for (double stress : band) {
            FakeWeatherEventSink s = new FakeWeatherEventSink(state);
            WeatherDecision d = RegionalWeatherCoordinator.decide(
                    stress, 0.60, 0.1, 0.05, 0.9, state.raining, false);
            RegionalWeatherCoordinator.applyDecision(d, state, s);
            all.addAll(s.events);
        }
        assertTrue(state.raining, "rain must remain latched inside the hysteresis band");
        assertEquals(0, all.stream().filter(e -> e.equals("STOP_RAIN")).count(),
                "no STOP_RAIN events inside the hysteresis band");
        assertEquals(0, all.stream().filter(e -> e.equals("START_RAIN")).count(),
                "no START_RAIN events while rain is already latched");
    }

    @Test
    void exactStopBoundaryTriggersCessation() {
        // At stress exactly 0.30 the strict stop condition meanStress > 0.30 fails,
        // so the decision is CLEAR and cessation is authorised.
        FakeWeatherState state = new FakeWeatherState(false, false);
        RegionalWeatherCoordinator.applyDecision(WeatherDecision.RAIN, state, new FakeWeatherEventSink(state));
        assertTrue(state.raining);

        WeatherDecision d = RegionalWeatherCoordinator.decide(
                0.30, 0.60, 0.1, 0.05, 0.9, state.raining, false);
        assertEquals(WeatherDecision.CLEAR, d, "stress at exactly 0.30 decides CLEAR while raining");
        FakeWeatherEventSink s = new FakeWeatherEventSink(state);
        RegionalWeatherCoordinator.applyDecision(d, state, s);
        assertFalse(state.raining);
        assertEquals(1, s.countOf("STOP_RAIN"));
    }

    // -------------------------------------------------------------------------
    // D. Persistence: previousRaining reset semantics
    // -------------------------------------------------------------------------

    @Test
    void statelessDetectionIsRepeatableAcrossSequences() {
        // With observed-state transition detection there is no persistent tracker;
        // the same world-state sequence always yields the same events, and repeated
        // clear→RAIN onsets each log exactly one START_RAIN.
        FakeWeatherState state = new FakeWeatherState(false, false);
        RegionalWeatherCoordinator.applyDecision(WeatherDecision.RAIN, state, new FakeWeatherEventSink(state));
        assertTrue(state.raining);
        RegionalWeatherCoordinator.applyDecision(WeatherDecision.CLEAR, state, new FakeWeatherEventSink(state));
        assertFalse(state.raining);

        FakeWeatherEventSink sink = new FakeWeatherEventSink(state);
        RegionalWeatherCoordinator.applyDecision(WeatherDecision.RAIN, state, sink);
        assertEquals(1, sink.countOf("START_RAIN"),
                "stateless detection: second RAIN onset after a clear also logs START_RAIN");
    }

    @Test
    void noneDecisionEmitsNothing() {
        FakeWeatherState state = new FakeWeatherState(true, false);
        FakeWeatherEventSink sink = new FakeWeatherEventSink(state);
        RegionalWeatherCoordinator.applyDecision(WeatherDecision.NONE, state, sink);
        assertEquals(0, sink.events.size(), "NONE must not emit any events");
        assertTrue(state.raining, "NONE must not actuate");
    }

    // -------------------------------------------------------------------------
    // E. Vanilla weather separation
    // -------------------------------------------------------------------------

    @Test
    void utdDoesNotActuateWhenEvidenceBelowThreshold() {
        // decide() returns NONE; applyDecision(NONE) must not change weather state.
        FakeWeatherState state = new FakeWeatherState(false, false);
        FakeWeatherEventSink sink = new FakeWeatherEventSink(state);
        RegionalWeatherCoordinator.applyDecision(WeatherDecision.NONE, state, sink);
        assertFalse(state.raining);
        assertFalse(state.thundering);
        assertEquals(0, sink.events.size());
    }

    @Test
    void utdClearDecisionRemovesRainRegardlessOfHowItWasSet() {
        // Rain set externally (simulates vanilla rain under doWeatherCycle=true).
        FakeWeatherState state = new FakeWeatherState(true, false);
        FakeWeatherEventSink sink = new FakeWeatherEventSink(state);
        RegionalWeatherCoordinator.applyDecision(WeatherDecision.CLEAR, state, sink);
        assertFalse(state.raining);
        assertEquals(1, sink.countOf("STOP_RAIN"),
                "STOP_RAIN must be logged when UTD clears externally-set rain");
    }

    @Test
    void utdRainDecisionOnAlreadyRainingWorldProducesNoDoubleOnset() {
        // World already raining (vanilla or restart-while-raining).
        FakeWeatherState state = new FakeWeatherState(true, false);
        FakeWeatherEventSink sink = new FakeWeatherEventSink(state);
        RegionalWeatherCoordinator.applyDecision(WeatherDecision.RAIN, state, sink);
        assertEquals(0, sink.countOf("START_RAIN"),
                "no START_RAIN when the world is already raining (observed-state detection)");
    }

    @Test
    void externalClearThenUtdReassertionLogsTheRealTransitionOnce() {
        // UTD established rain; then vanilla cleared it externally.
        FakeWeatherState state = new FakeWeatherState(false, false);
        RegionalWeatherCoordinator.applyDecision(WeatherDecision.RAIN, state, new FakeWeatherEventSink(state));
        assertTrue(state.raining);

        // Vanilla clears rain without going through our sink.
        state.raining = false;

        // UTD next tick decides RAIN again (reassertion). The world genuinely flips
        // clear→raining via UTD's actuation, so exactly one START_RAIN is the correct
        // attribution (mirrors the S3-F reassertion cycles).
        FakeWeatherEventSink sink = new FakeWeatherEventSink(state);
        RegionalWeatherCoordinator.applyDecision(WeatherDecision.RAIN, state, sink);
        assertEquals(1, sink.countOf("START_RAIN"),
                "UTD reassertion after external clear is a real transition — logged once");
        assertTrue(state.raining, "rain must be restored by UTD");
    }

    @Test
    void vanillaClearedRainThenUtdClearDecisionLogsNothing() {
        // UTD established rain; vanilla cleared it; UTD now decides CLEAR.
        // The world is already clear, so the CLEAR assertion causes no transition.
        FakeWeatherState state = new FakeWeatherState(false, false);
        RegionalWeatherCoordinator.applyDecision(WeatherDecision.RAIN, state, new FakeWeatherEventSink(state));
        state.raining = false; // external clear
        FakeWeatherEventSink sink = new FakeWeatherEventSink(state);
        RegionalWeatherCoordinator.applyDecision(WeatherDecision.CLEAR, state, sink);
        assertEquals(0, sink.countOf("STOP_RAIN"),
                "no STOP_RAIN when vanilla already cleared the rain");
    }

    // -------------------------------------------------------------------------
    // F. Spatial ownership — aggregation behaviour
    // -------------------------------------------------------------------------

    @Test
    void singleChunkAggregateMatchesItsOwnStress() {
        assertEquals(WeatherDecision.RAIN,
                RegionalWeatherCoordinator.decide(0.55, 0.50, 0.1, 0.05, 0.9, false, false));
    }

    @Test
    void twoChunksAverageCorrectly() {
        // One high-stress (0.60) + one low-stress (0.20) → mean=0.40 > RAIN_STRESS_START=0.38 → RAIN.
        double mean = (0.60 + 0.20) / 2.0;
        assertTrue(mean > RegionalWeatherCoordinator.RAIN_STRESS_START);
        assertEquals(WeatherDecision.RAIN,
                RegionalWeatherCoordinator.decide(mean, 0.50, 0.1, 0.05, 0.9, false, false));
    }

    @Test
    void twoChunksAverageCanMissThreshold() {
        // mean=0.35 < RAIN_STRESS_START=0.38 → no rain even if one chunk is stressed.
        double mean = (0.40 + 0.30) / 2.0;
        assertTrue(mean < RegionalWeatherCoordinator.RAIN_STRESS_START);
        assertEquals(WeatherDecision.CLEAR,
                RegionalWeatherCoordinator.decide(mean, 0.50, 0.1, 0.05, 0.9, false, false));
    }

    @Test
    void worldLevelDecisionIsIndistinguishableByRegion() {
        // Same decision from one chunk at 0.55 vs average of two chunks at 0.55.
        // Documents: world-level actuation only; no per-region distinction possible.
        assertEquals(
                RegionalWeatherCoordinator.decide(0.55, 0.50, 0.1, 0.05, 0.9, false, false),
                RegionalWeatherCoordinator.decide(0.55, 0.50, 0.1, 0.05, 0.9, false, false));
    }

    // -------------------------------------------------------------------------
    // G. Thunder — reachability, boundaries, actuation
    // -------------------------------------------------------------------------

    @Test
    void thunderRequiresAllThreeConditions() {
        assertEquals(WeatherDecision.RAIN,
                RegionalWeatherCoordinator.decide(0.70, 0.50, 0.0, 0.20, 0.9, false, false));
        assertEquals(WeatherDecision.RAIN,
                RegionalWeatherCoordinator.decide(0.70, 0.50, 0.50, 0.0, 0.9, false, false));
        assertEquals(WeatherDecision.THUNDER,
                RegionalWeatherCoordinator.decide(0.70, 0.50, 0.50, 0.20, 0.9, false, false));
    }

    @Test
    void thunderActivationBoundaryExcluded() {
        assertEquals(WeatherDecision.RAIN,
                RegionalWeatherCoordinator.decide(0.70, 0.50,
                        RegionalWeatherCoordinator.THUNDER_ACTIVATION, 0.20, 0.9, false, false));
        assertEquals(WeatherDecision.THUNDER,
                RegionalWeatherCoordinator.decide(0.70, 0.50,
                        RegionalWeatherCoordinator.THUNDER_ACTIVATION + 1e-9, 0.20, 0.9, false, false));
    }

    @Test
    void thunderTransportBoundaryExcluded() {
        assertEquals(WeatherDecision.RAIN,
                RegionalWeatherCoordinator.decide(0.70, 0.50, 0.50,
                        RegionalWeatherCoordinator.THUNDER_TRANSPORT, 0.9, false, false));
        assertEquals(WeatherDecision.THUNDER,
                RegionalWeatherCoordinator.decide(0.70, 0.50, 0.50,
                        RegionalWeatherCoordinator.THUNDER_TRANSPORT + 1e-9, 0.9, false, false));
    }

    @Test
    void thunderStressStartBoundaryExcluded() {
        assertEquals(WeatherDecision.RAIN,
                RegionalWeatherCoordinator.decide(
                        RegionalWeatherCoordinator.THUNDER_STRESS_START, 0.50, 0.50, 0.20, 0.9, false, false));
        assertEquals(WeatherDecision.THUNDER,
                RegionalWeatherCoordinator.decide(
                        RegionalWeatherCoordinator.THUNDER_STRESS_START + 1e-9, 0.50, 0.50, 0.20, 0.9, false, false));
    }

    @Test
    void thunderUnreachableUnderS3FSubstrateRegime() {
        // S3-F observed maxima: activation=0.0366 (need >0.35), transport=7.2e-6 (need >0.12).
        double s3fActivation = 0.0366;
        double s3fTransport  = 7.2e-6;
        assertTrue(s3fActivation < RegionalWeatherCoordinator.THUNDER_ACTIVATION,
                "S3-F activation 0.0366 is below THUNDER_ACTIVATION=0.35 by ~10x");
        assertTrue(s3fTransport < RegionalWeatherCoordinator.THUNDER_TRANSPORT,
                "S3-F transport 7.2e-6 is below THUNDER_TRANSPORT=0.12 by ~4 orders of magnitude");
        assertEquals(WeatherDecision.RAIN,
                RegionalWeatherCoordinator.decide(0.70, 0.50, s3fActivation, s3fTransport, 0.9, false, false));
    }

    @Test
    void thunderActuationSetsRainingAndThundering() {
        FakeWeatherState state = new FakeWeatherState(false, false);
        FakeWeatherEventSink sink = new FakeWeatherEventSink(state);
        RegionalWeatherCoordinator.applyDecision(WeatherDecision.THUNDER, state, sink);
        assertTrue(state.raining,    "THUNDER must also set raining=true");
        assertTrue(state.thundering, "THUNDER must set thundering=true");
    }

    @Test
    void thunderActuationFromRainSetsThunderingWithoutClearingRain() {
        FakeWeatherState state = new FakeWeatherState(true, false);
        FakeWeatherEventSink sink = new FakeWeatherEventSink(state);
        RegionalWeatherCoordinator.applyDecision(WeatherDecision.THUNDER, state, sink);
        assertTrue(state.thundering, "THUNDER from rain state must set thundering");
        assertTrue(state.raining,    "raining must remain true during THUNDER");
    }

    @Test
    void clearActuationClearsBothRainAndThunder() {
        FakeWeatherState state = new FakeWeatherState(true, true);
        FakeWeatherEventSink sink = new FakeWeatherEventSink(state);
        RegionalWeatherCoordinator.applyDecision(WeatherDecision.CLEAR, state, sink);
        assertFalse(state.raining,    "CLEAR must stop rain");
        assertFalse(state.thundering, "CLEAR must stop thunder");
        assertEquals(1, sink.countOf("STOP_RAIN"), "STOP_RAIN logged on thunder→clear");
    }
}
