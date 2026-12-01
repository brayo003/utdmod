package com.utdmod.reference.event;

import com.utdmod.research.PerturbationType;

import java.util.List;

/**
 * Phase 3E event-pathway catalogue.
 *
 * <p>Each entry records the production entry point, trigger, magnitude, aspect vector, spatial
 * distribution, cadence, gating, persistence and feedback for one gameplay → substrate pathway.
 *
 * <p>Fidelity is split into three independent axes so a pathway is never described as fully
 * verified when only part of it ran:
 * <ul>
 *   <li>{@code magnitudeFidelity} — whether the production magnitude arithmetic executed
 *       headlessly ({@code EXACT_EXECUTED}), was read by reflection from a production constant
 *       ({@code CONSTANT_REFLECTED}), or is only anchored to a production source literal
 *       ({@code SOURCE_ANCHORED});</li>
 *   <li>{@code aspectFidelity} — the production aspect vector is computed and applied by real
 *       production code ({@code EXACT_EXECUTED}) or not exercised;</li>
 *   <li>{@code entryFidelity} — the live event registration/hook. This always requires the
 *       Fabric/Minecraft runtime, so headless entries are {@code PARTIAL}.</li>
 * </ul>
 */
public final class EventPathwayCatalog {
    public record Entry(
        String id,
        PerturbationType perturbation,
        String entryPoint,
        String trigger,
        String magnitude,
        String aspects,
        String spatialDistribution,
        String cadence,
        String gating,
        String persistence,
        String randomness,
        String feedback,
        String magnitudeFidelity,
        String aspectFidelity,
        String entryFidelity,
        String overallFidelity) {}

    private EventPathwayCatalog() {}

    public static List<Entry> entries() {
        return List.of(
            new Entry(
                "movement",
                PerturbationType.MOVEMENT,
                "TensionServerTick.trackPlayerMovement -> ResearchPerturbationBridge.applyLocalPerturbation",
                "player displacement squared > 0.01 in one server tick",
                "walk 0.0015; sprint 0.0022; swim 0.0020; elytra 0.0035; Nether x1.25",
                "none (MOVEMENT aspect vector is all-zero by design)",
                "player's current chunk only; one impulse per moving tick",
                "every server tick per player",
                "skipped entirely for spectator and creative players; RESEARCH MOVEMENT gate; no fallback if suppressed",
                "impulse consumed on next substrate integration; aspect intensities (none) would persist in ModalState",
                "none (deterministic from movement flags)",
                "TensionActivityLedger movement counter and telemetry trace",
                "SOURCE_ANCHORED",
                "EXACT_EXECUTED (all-zero vector)",
                "PARTIAL (requires ServerPlayerEntity)",
                "PARTIAL"),
            new Entry(
                "sleep",
                PerturbationType.SLEEP,
                "TensionEvents: EntitySleepEvents.ALLOW_SLEEPING + ServerTickEvents.END_SERVER_TICK",
                "player is sleeping; sleeping is denied when effective tension > CHUNK_FRACTURED_THRESHOLD",
                "-0.020 local relief per sleeping tick",
                "BIOLOGICAL +0.02 per relief tick (modal enabled)",
                "player's sleeping chunk",
                "every server tick while sleeping",
                "ALLOW_SLEEPING compares max(global tension, local tension) against CHUNK_FRACTURED_THRESHOLD; RESEARCH SLEEP gate",
                "negative impulse lowers activation on next integration; BIOLOGICAL input accumulates in ModalState",
                "none",
                "sleep relief is logged; no block or entity mutation",
                "CONSTANT_REFLECTED",
                "EXACT_EXECUTED",
                "PARTIAL (requires sleeping ServerPlayerEntity)",
                "PARTIAL"),
            new Entry(
                "portal",
                PerturbationType.PORTAL,
                "TensionEvents: UseBlockCallback (flint-and-steel on obsidian)",
                "flint-and-steel used on obsidian with obsidian directly above or below",
                "0.050",
                "COMBATIVE +0.03, ARCANE +0.02",
                "the clicked obsidian block's chunk",
                "per use event",
                "requires server world, ServerPlayerEntity, FLINT_AND_STEEL item and OBSIDIAN block states",
                "impulse consumed next integration; aspects accumulate in ModalState",
                "none",
                "telemetry event; vanilla portal creation remains authoritative",
                "CONSTANT_REFLECTED",
                "EXACT_EXECUTED",
                "PARTIAL (requires block registry and live use event)",
                "PARTIAL"),
            new Entry(
                "enchant",
                PerturbationType.ENCHANT,
                "TensionEvents: UseBlockCallback on ENCHANTING_TABLE",
                "player uses an enchanting table block",
                "0.010",
                "ARCANE +0.08",
                "the enchanting table's chunk",
                "per use event",
                "requires server world, ServerPlayerEntity and ENCHANTING_TABLE block state",
                "impulse consumed next integration; ARCANE accumulates in ModalState",
                "none",
                "telemetry event",
                "CONSTANT_REFLECTED",
                "EXACT_EXECUTED",
                "PARTIAL (requires block registry and live use event)",
                "PARTIAL"),
            new Entry(
                "ritual",
                PerturbationType.RITUAL,
                "RitualBlock.onUse -> ResearchPerturbationBridge.applyLocalPerturbation",
                "ritual block activated by a player with main hand",
                "0.030",
                "ARCANE +0.08",
                "the ritual block's chunk",
                "per activation",
                "requires server world, ServerPlayerEntity and the ritual block entity",
                "impulse consumed next integration; ARCANE accumulates in ModalState",
                "none",
                "action-bar message and block listener update",
                "CONSTANT_REFLECTED (source literal)",
                "EXACT_EXECUTED",
                "PARTIAL (requires block registry and live block use)",
                "PARTIAL"),
            new Entry(
                "bulk_build",
                PerturbationType.BULK_BUILD,
                "TensionEvents: UseBlockCallback placement counter",
                "30 block uses within a 5000 ms sliding window",
                "0.010 when the 30-use threshold is reached; counter resets after firing",
                "EXTRACTIVE +0.04",
                "the chunk of the 30th placement",
                "per use event; window is wall-clock (System.currentTimeMillis), not game ticks",
                "requires server world, ServerPlayerEntity and a block-hit result; counter is static/global across players",
                "counter and timestamp are transient; impulse consumed next integration; EXTRACTIVE accumulates in ModalState",
                "none beyond player timing",
                "telemetry event",
                "CONSTANT_REFLECTED",
                "EXACT_EXECUTED",
                "PARTIAL (requires live block-use events)",
                "PARTIAL"),
            new Entry(
                "deep_mining",
                PerturbationType.DEEP_MINING,
                "TensionEvents: ServerTickEvents.END_SERVER_TICK",
                "player Y < 20 on a tick where overworld time % 200 == 0",
                "0.0015 per eligible tick",
                "EXTRACTIVE +0.06",
                "player's current chunk",
                "every 200 game ticks",
                "requires ServerPlayerEntity below Y=20; RESEARCH DEEP_MINING gate",
                "impulse consumed next integration; EXTRACTIVE accumulates in ModalState",
                "none",
                "telemetry event",
                "CONSTANT_REFLECTED",
                "EXACT_EXECUTED",
                "PARTIAL (requires live player and tick loop)",
                "PARTIAL"),
            new Entry(
                "forestry",
                PerturbationType.FORESTRY,
                "TensionEvents: PlayerBlockBreakEvents.AFTER -> ResearchPerturbationBridge.applyForestryPerturbation -> ChunkTensionManager.addForestryTension",
                "player breaks a block in the LOGS tag",
                "0.025 mature tree; 0.015 sapling/immature; same-tree logs use the reduced centre impulse only; cardinal neighbours receive 0.42x the centre impulse",
                "EXTRACTIVE +0.05, BIOLOGICAL +0.03",
                "origin chunk plus its four cardinal neighbours (0.42x)",
                "per accepted log break; same-tree dedup window is 10 ticks and Chebyshev distance <= 2",
                "requires server world, ServerPlayerEntity and a LOGS-tagged block; RESEARCH FORESTRY gate",
                "impulse consumed next integration; aspects accumulate in ModalState; log dedup set is transient",
                "none",
                "telemetry event; RegionEcologyManager mining history (tree-cut counter)",
                "EXACT_EXECUTED",
                "EXACT_EXECUTED",
                "PARTIAL (requires block registry and live break event)",
                "PARTIAL"),
            new Entry(
                "combat",
                PerturbationType.COMBAT,
                "TensionEvents: ServerLivingEntityEvents.AFTER_DEATH -> ResearchPerturbationBridge.applyCombatPerturbation -> ChunkTensionManager.addSlaughterTension",
                "a ServerPlayerEntity kills a living entity",
                "default 0.015; villager 0.06; iron_golem 0.08; ender_dragon or wither 0.20",
                "COMBATIVE +0.10 default, +0.20 for villager kills",
                "victim's chunk",
                "per player kill",
                "requires server world and a player attacker; RESEARCH COMBAT gate",
                "impulse consumed next integration; COMBATIVE accumulates in ModalState",
                "none",
                "telemetry event; kill classification (passive/villager/mob)",
                "EXACT_EXECUTED",
                "EXACT_EXECUTED",
                "PARTIAL (requires live death event)",
                "PARTIAL"),
            new Entry(
                "external_api",
                null,
                "SubstrateEventSink.apply -> SubstrateEventValidator.validate",
                "third-party or adapter SubstrateEvent submission",
                "caller-supplied disturbanceMagnitude, capped at 2.0",
                "caller-supplied aspect inputs, each capped at 1.0",
                "caller-supplied chunk; never force-loads",
                "per accepted event",
                "schema version >= 1; non-null source, event type and chunk; finite non-negative magnitudes; aspect values in [0,1]",
                "impulse and modal inputs are transient until the next integration; modal intensities persist",
                "caller-supplied",
                "validation result (accepted/rejected reason)",
                "EXACT_EXECUTED",
                "EXACT_EXECUTED",
                "EXACT_EXECUTED",
                "EXECUTED_HEADLESS")
        );
    }
}
