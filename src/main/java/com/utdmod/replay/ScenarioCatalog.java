package com.utdmod.replay;

import com.utdmod.tension.AspectType;

import java.util.ArrayList;
import java.util.List;
import java.util.UUID;

/**
 * Synthetic scenario catalogue for offline replay (Stage D/E).
 * These are stress/design fixtures — keep distinct from real observed traces
 * and from public MineRL/VPT corpora.
 */
public final class ScenarioCatalog {
    private ScenarioCatalog() {}

    public enum Id {
        EARLY_SURVIVAL_IDLE,
        ONE_MINING_ACTION,
        SUSTAINED_MINING,
        SPARSE_MINING,
        LONG_RUNNING_MINE,
        STONE_MINING_NETWORK,
        EQUAL_AGGREGATE_INDUSTRIAL_VS_ARCANE,
        COMBAT_HOTSPOT,
        RITUAL_THEN_RECOVERY
    }

    public static List<SemanticReplayEvent> eventsFor(Id id) {
        return switch (id) {
            case EARLY_SURVIVAL_IDLE -> List.of();
            case ONE_MINING_ACTION -> oneMiningAction();
            case SUSTAINED_MINING -> sustainedMining();
            case SPARSE_MINING -> sparseMining();
            case LONG_RUNNING_MINE -> longRunningMine();
            case STONE_MINING_NETWORK -> stoneMining();
            case EQUAL_AGGREGATE_INDUSTRIAL_VS_ARCANE ->
                throw new UnsupportedOperationException("Use industrialEqualAggregate() / arcaneEqualAggregate()");
            case COMBAT_HOTSPOT -> combatHotspot();
            case RITUAL_THEN_RECOVERY -> ritualThenRecovery();
        };
    }

    /** Single stone-mining impulse (production base 0.042). */
    public static List<SemanticReplayEvent> oneMiningAction() {
        return List.of(SemanticReplayEvent.impulseWithAspect(0, 0.042,
            AspectType.EXTRACTIVE, 0.08));
    }

    /** Sustained stone mining ~0.5 blocks/s for 30s of integration steps. */
    public static List<SemanticReplayEvent> sustainedMining() {
        List<SemanticReplayEvent> events = new ArrayList<>();
        for (long tick = 0; tick < 120; tick += 8) {
            events.add(SemanticReplayEvent.impulseWithAspect(tick, 0.042,
                AspectType.EXTRACTIVE, 0.08));
        }
        return events;
    }

    /** Sparse mining: same total impulses as sustainedMining, stretched 8×. */
    public static List<SemanticReplayEvent> sparseMining() {
        List<SemanticReplayEvent> events = new ArrayList<>();
        for (int i = 0; i < 15; i++) {
            events.add(SemanticReplayEvent.impulseWithAspect(i * 64L, 0.042,
                AspectType.EXTRACTIVE, 0.08));
        }
        return events;
    }

    /** Long-running quarry proxy: 10 minutes @ ~0.5 blocks/s (integration ticks). */
    public static List<SemanticReplayEvent> longRunningMine() {
        List<SemanticReplayEvent> events = new ArrayList<>();
        for (long tick = 0; tick < 2400; tick += 8) {
            events.add(SemanticReplayEvent.impulseWithAspect(tick, 0.042,
                AspectType.EXTRACTIVE, 0.08));
        }
        return events;
    }

    /** 0.5 stone blocks/s proxy for 5 minutes of game steps (1200 ticks @ 4 Hz integration). */
    public static List<SemanticReplayEvent> stoneMining() {
        List<SemanticReplayEvent> events = new ArrayList<>();
        for (long tick = 0; tick < 1200; tick += 8) {
            events.add(SemanticReplayEvent.impulseWithAspect(tick, 0.042,
                AspectType.EXTRACTIVE, 0.08));
        }
        return events;
    }

    public static List<SemanticReplayEvent> industrialEqualAggregate() {
        List<SemanticReplayEvent> events = new ArrayList<>();
        // Ten pulses totaling 0.65 extractive aspect input
        for (int i = 0; i < 10; i++) {
            events.add(SemanticReplayEvent.impulseWithAspect(i * 10L, 0.02,
                AspectType.EXTRACTIVE, 0.065));
        }
        return events;
    }

    public static List<SemanticReplayEvent> arcaneEqualAggregate() {
        List<SemanticReplayEvent> events = new ArrayList<>();
        for (int i = 0; i < 10; i++) {
            events.add(SemanticReplayEvent.impulseWithAspect(i * 10L, 0.02,
                AspectType.ARCANE, 0.065));
        }
        return events;
    }

    public static List<SemanticReplayEvent> combatHotspot() {
        List<SemanticReplayEvent> events = new ArrayList<>();
        for (long tick = 0; tick < 200; tick += 20) {
            events.add(SemanticReplayEvent.impulseWithAspect(tick, 0.03,
                AspectType.COMBATIVE, 0.10));
        }
        return events;
    }

    public static List<SemanticReplayEvent> ritualThenRecovery() {
        List<SemanticReplayEvent> events = new ArrayList<>();
        for (long tick = 0; tick < 40; tick += 5) {
            events.add(SemanticReplayEvent.impulseWithAspect(tick, 0.015,
                AspectType.ARCANE, 0.08));
        }
        // Remaining window is idle recovery (no events).
        return events;
    }
}
