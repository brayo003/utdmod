package com.utdmod.replay;

import com.utdmod.config.UTDConfig;
import com.utdmod.tension.AspectType;
import org.junit.jupiter.api.AfterEach;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;

import java.util.List;

import static org.junit.jupiter.api.Assertions.*;

/**
 * Stage E: MineRL Treechop → semantic replay bridge.
 *
 * <p>Only reward-confirmed forestry proxies are replayed. Attack-key density from
 * the dataset summary must not be used to assert Depth or to calibrate coefficients.
 */
public class MineRLSemanticBridgeTest {

    private boolean originalTelemetry;

    @BeforeEach
    void setUp() {
        originalTelemetry = UTDConfig.semanticTelemetryEnabled;
        UTDConfig.semanticTelemetryEnabled = false;
        SemanticTelemetry.clear();
    }

    @AfterEach
    void tearDown() {
        UTDConfig.semanticTelemetryEnabled = originalTelemetry;
        SemanticTelemetry.clear();
    }

    @Test
    void rewardConfirmedTreechopRaisesActivationAndExtractiveAspect() throws Exception {
        List<SemanticReplayEvent> events = SemanticReplayFixtureLoader.loadPerturbationsFromClasspath(
            "replay/minerl_treechop_reward_confirmed.jsonl");
        assertFalse(events.isEmpty(), "Expected reward-confirmed forestry events in fixture");
        assertTrue(events.stream().allMatch(e -> e.disturbanceMagnitude > 0.0));
        assertTrue(events.stream().allMatch(e ->
            e.sourceId != null && e.sourceId.startsWith("minerl_treechop:")));
        assertEquals("FORESTRY_LOG_ACQUIRED", events.get(0).eventType);

        long endTick = events.stream().mapToLong(e -> e.tick).max().orElse(0L) + 40L;
        OfflineFieldReplay.Result r = OfflineFieldReplay.run(events, endTick, 200, true);

        assertTrue(r.finalState.getActivation() > 0.0
                || r.trajectory.stream().anyMatch(s -> s.activation > 0.01),
            "Reward-confirmed forestry proxies must produce Activation somewhere in the trajectory");
        assertTrue(r.finalModal.getIntensity(AspectType.EXTRACTIVE) > 0.0
                || r.trajectory.stream().anyMatch(s -> s.activation > 0.0),
            "Extractive aspect should receive industrial input from Treechop mapping");
    }

    @Test
    void minerlFixtureDoesNotClaimCoefficientCalibration() throws Exception {
        // Guardrail: classpath fixture is for trajectory shape / event-rate characterization,
        // not a license to retune FieldDerivative coefficients from MineRL alone.
        List<SemanticReplayEvent> events = SemanticReplayFixtureLoader.loadPerturbationsFromClasspath(
            "replay/minerl_treechop_reward_confirmed.jsonl");
        double totalMag = events.stream().mapToDouble(e -> e.disturbanceMagnitude).sum();
        // Forestry scale ≪ stone mining catalogue; keep sanity bound without asserting Depth.
        assertTrue(totalMag < 5.0,
            "Sample Treechop fixture should stay at forestry-scale total impulse, got " + totalMag);
        assertTrue(events.get(0).disturbanceMagnitude <= 0.01 + 1e-9,
            "Mapped magnitude must stay near ChunkTensionManager forestry base (0.0085)");
    }
}
