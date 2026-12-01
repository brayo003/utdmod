package com.utdmod.reference.actuator;

import java.util.List;

/**
 * Phase 3D actuator catalogue.
 *
 * <p>Every entry separates four layers:
 * <ol>
 *   <li><b>decision</b> — pure substrate/interpretation gate (headless-verifiable);</li>
 *   <li><b>mutation request</b> — the concrete world-write the actuator attempts;</li>
 *   <li><b>accepted world mutation</b> — whether Minecraft accepts the write (runtime-only);</li>
 *   <li><b>feedback</b> — telemetry, particles, player messages or subsequent substrate input.</li>
 * </ol>
 *
 * <p>No actuator is registered or executed by this catalogue; it is a static description used by
 * the readiness report.
 */
public final class ActuatorCatalog {
    public record Entry(
        String id,
        String entryPoint,
        String cadence,
        boolean loadedRequired,
        String decisionInputs,
        String trigger,
        String mutationRequest,
        String acceptedMutation,
        String cooldown,
        String randomness,
        String persistence,
        String feedback,
        String decisionClass,
        String mutationClass) {}

    private ActuatorCatalog() {}

    public static List<Entry> entries() {
        return List.of(
            new Entry(
                "grass_wear",
                "GrassWearActuator.actuate",
                "every substrate integration pass (default 5 ticks) for each loaded candidate",
                true,
                "corridorStrength, roadFormationTendency, primary intent, chunk loaded",
                "CREATE_ROAD intent OR corridorStrength >= 1e-6 OR roadFormationTendency >= 0.45",
                "wearCorridorSegment: ceil(tendency*8) steps (min 4 for trade/road), 2 blocks apart; GRASS_BLOCK -> DIRT_PATH, DIRT -> COARSE_DIRT",
                "setBlockState accepted only if the column is loaded and top block is natural grass/dirt",
                "none per actuator (orchestrator cadence only)",
                "none (deterministic direction from transport bias and strongest loaded neighbour)",
                "worn blocks persist through chunk/world NBT; eligibility inputs persist in substrate state",
                "telemetry actuator evaluation; block change visible to players",
                "CLASS A (production arithmetic, verified headlessly)",
                "CLASS D (block write not verified without a Minecraft world)"),
            new Entry(
                "resource_regeneration_ore",
                "ResourceRegenerationActuator.actuate -> regenerateOres",
                "every integration pass, subject to per-chunk cooldown",
                true,
                "fieldDepth, memory, activation, capacity, corridor direction, modal extractive bias",
                "miningPotential = depth*0.35 + memory*0.40 + activation*0.25 > 0.05 (strict)",
                "search 20 deterministic offsets for STONE/DEEPSLATE; place an ore vein of size 1..4 at Y in [-32,-1]",
                "setBlockState accepted only when a host block is found and the chunk is loaded",
                "600 ticks per chunk; cleanup of idle entries after 1200 ticks",
                "none (deterministic offsets; ore type from aspect/regional bias)",
                "cooldowns are transient in-memory and do NOT survive reload; placed ore persists in world",
                "telemetry actuator evaluation; crystallisation notifications/particles",
                "CLASS A (production arithmetic, verified headlessly)",
                "CLASS D (block write not verified without a Minecraft world)"),
            new Entry(
                "resource_regeneration_crops",
                "ResourceRegenerationActuator.actuate -> regenerateCrops",
                "every integration pass when gate holds",
                true,
                "recoveryState, capacity, prosperityPotential, primary intent",
                "RECOVER intent OR successionPotential = recoveryState*0.45 + capacity*0.35 + prosperityPotential*0.20 > 0.42",
                "advance WHEAT/CARROTS/POTATOES age by 1..5 steps in a 4x4 surface scan",
                "setBlockState accepted only for crop blocks with an age property",
                "none",
                "none",
                "crop age persists in world blocks; gate inputs persist in substrate state",
                "telemetry actuator evaluation; visible crop growth",
                "CLASS A arithmetic gate / CLASS B parameter sensitivity",
                "CLASS D (block write not verified without a Minecraft world)"),
            new Entry(
                "resource_regeneration_surface",
                "ResourceRegenerationActuator.actuate -> regenerateSurfaceRecovery",
                "every integration pass when gate holds",
                true,
                "recoveryState, capacity, prosperityPotential, semantics",
                "same gate as crops: RECOVER intent OR successionPotential > 0.42",
                "convert damaged surface blocks (dirt/coarse dirt) back toward grass",
                "setBlockState accepted only on eligible surface blocks",
                "none",
                "none",
                "surface blocks persist in world",
                "telemetry actuator evaluation; visible surface recovery",
                "CLASS A arithmetic gate / CLASS B",
                "CLASS D (block write not verified without a Minecraft world)"),
            new Entry(
                "mob_behavior",
                "MobBehaviorActuator.actuate",
                "every integration pass",
                true,
                "semantics (stress, migration, exploration, prosperity, stability, corridor, conflict, territorial), primary intent",
                "stress > 0.65 / ENGAGE_COMBAT; migrationPressure > 0.55; EXPLORE or explorationTendency > 0.45; prosperity > 0.55 and stability > 0.45; WANDER or corridorStrength > 0.02; conflictTendency > 0.55; stability > 0.7 and conflict < 0.25",
                "apply/remove attribute modifiers and follow goals on nearby entities",
                "entity attribute changes accepted only for loaded entities",
                "attribute modifier IDs are idempotent",
                "none",
                "transient (reapplied each pass); entity state persists in world",
                "observable entity speed/follow behaviour",
                "CLASS B (thresholds are direct semantics comparisons)",
                "CLASS D (entity mutation not verified without a Minecraft world)"),
            new Entry(
                "village",
                "VillageActuator.actuate",
                "every integration pass, internal daily limits",
                true,
                "semantics (collapse, recovery, settlement, trade, migration, stress, prosperity, stability), primary intent",
                "COLLAPSE/collapseTendency > 0.7; RECOVER/recoveryState > 0.6; CREATE_SETTLEMENT/settlementTendency > 0.55; INITIATE_TRADE/tradeTendency > 0.5; migrationPressure > 0.6 and prosperity < 0.35; stress > 0.65; prosperity > 0.45 and stability > 0.4",
                "village population/workstation/raid-adjacent behaviour, limited per day",
                "accepted only for loaded village entities/blocks",
                "internal daily limits and cooldown",
                "none declared",
                "village state persists in world",
                "telemetry decisions; observable village behaviour",
                "CLASS B",
                "CLASS D (entity/village mutation not verified without a Minecraft world)"),
            new Entry(
                "weather",
                "WeatherActuator (registered but skipped by FieldActuatorRegistry.actuateAll)",
                "not executed through the actuator registry",
                true,
                "regional weather coordinator inputs",
                "not active in the field-actuator path",
                "weather state changes",
                "not exercised by the reference simulator",
                "not applicable",
                "not applicable",
                "world weather persists separately",
                "weather visuals",
                "NOT IMPLEMENTED in the active actuator path",
                "CLASS D"),
            new Entry(
                "particle_visual",
                "ParticleVisualActuator.actuate",
                "every integration pass",
                true,
                "semantics (stress, prosperity, corridor, recovery, collapse), corridor direction",
                "stress > 0.55; prosperity > 0.5; corridorStrength > 0.03; recoveryState > 0.55; collapseTendency > 0.6",
                "spawn client particles (SMOKE, HAPPY_VILLAGER, CLOUD, COMPOSTER, ASH)",
                "client-side only; no world block mutation",
                "none",
                "particle count is deterministic from semantics; client renderer may vary",
                "none",
                "visual feedback only",
                "CLASS B",
                "CLASS D (client rendering not verified headlessly)"),
            new Entry(
                "settlement_structure",
                "SettlementStructureActuator.actuate",
                "every integration pass, per-chunk frontier cooldown",
                true,
                "settlementTendency, expansionTendency, collapseTendency, localDensity, prosperityPotential, corridor direction",
                "CREATE_SETTLEMENT/settlementTendency > 0.58; EXPAND_TERRITORY/expansionTendency > 0.55; COLLAPSE/collapseTendency > 0.72",
                "place HAY_BLOCK/CAMPFIRE foundations and TORCH/DEAD_BUSH frontier markers",
                "setBlockState accepted only on loaded, valid surface blocks",
                "frontier marker 6000 ticks per chunk; cleanup after 12000 ticks",
                "none (coordinates derived from semantics)",
                "frontier cooldowns are transient; placed blocks persist in world",
                "telemetry decisions; visible structures",
                "CLASS B",
                "CLASS D (block write not verified without a Minecraft world)")
        );
    }
}
