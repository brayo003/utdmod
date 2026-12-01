package com.utdmod.mob;

import com.utdmod.experiment.ActuatorOutcome;
import com.utdmod.interpretation.ChunkInterpretation;
import com.utdmod.interpretation.IntentType;
import com.utdmod.interpretation.ModalSemantics;
import com.utdmod.interpretation.SpatialBehaviorHelper;
import com.utdmod.interpretation.SubstrateSemantics;
import net.fabricmc.fabric.api.event.lifecycle.v1.ServerEntityEvents;
import net.fabricmc.fabric.api.event.lifecycle.v1.ServerLifecycleEvents;
import net.minecraft.entity.Entity;
import net.minecraft.entity.attribute.EntityAttributeInstance;
import net.minecraft.entity.attribute.EntityAttributeModifier;
import net.minecraft.entity.attribute.EntityAttributes;
import net.minecraft.entity.mob.MobEntity;
import net.minecraft.entity.passive.AnimalEntity;
import net.minecraft.server.world.ServerWorld;
import net.minecraft.util.math.Box;
import net.minecraft.util.math.ChunkPos;
import net.minecraft.util.math.Vec3d;

import java.util.HashMap;
import java.util.Map;
import java.util.UUID;

/**
 * Runtime driver for General Mobs conditioning.
 *
 * <p>Reads the already-computed {@link ChunkInterpretation} (no re-derivation of substrate maths),
 * asks {@link MobConditioningEngine} for the bounded engagement profile of each approved mob, and
 * applies the <em>difference</em> to the mob. Vanilla AI remains authoritative: the layer only
 * writes bounded attribute modifiers (with explicit removal on recovery), an occasional edge
 * navigation preference that never overrides an in-progress path, and villager-style breeding
 * gating — it never replaces, injects, or clears a vanilla target.
 *
 * <h2>Lifecycle</h2>
 * The only per-entity state is a bounded latch ({@code entityUuid -> engagement bitmask}) used for
 * hysteresis and edge triggering. It is removed the moment an entity unloads
 * ({@link ServerEntityEvents#ENTITY_UNLOAD}) and cleared on server stop, so it cannot leak and
 * cannot leave stale conditioning after a reload — attribute modifiers are temporary and vanish
 * with the entity anyway, and are re-derived (idempotently) on the next pass.
 */
public final class MobConditioningService {

  // Stable modifier identities (reuse the existing stress/modal UUIDs so identity never changes).
  private static final UUID UTD_STRESS_SPEED = UUID.fromString("6d2c3b1d-0b0a-4c2e-9f1a-000000000001");
  private static final UUID UTD_STRESS_FOLLOW = UUID.fromString("6d2c3b1d-0b0a-4c2e-9f1a-000000000002");
  private static final UUID UTD_MODAL_SPEED = UUID.fromString("6d2c3b1d-0b0a-4c2e-9f1a-000000000003");
  private static final UUID UTD_MODAL_FOLLOW = UUID.fromString("6d2c3b1d-0b0a-4c2e-9f1a-000000000004");
  private static final UUID UTD_STRESS_ATTACK = UUID.fromString("6d2c3b1d-0b0a-4c2e-9f1a-000000000005");

  /** Magnitude equality tolerance — avoids rewriting a modifier that is effectively unchanged. */
  private static final double MODIFIER_EPSILON = 1e-6;

  /**
   * Bounded, self-cleaning hysteresis latch. Values are 7-bit masks in {@code 0..127}, so the
   * boxed {@link Integer} is always the JVM-cached instance (no allocation on read in steady state).
   */
  private static final Map<UUID, Integer> LATCH = new HashMap<>();

  private MobConditioningService() {}

  /** Register entity/server lifecycle cleanup. Idempotent per server lifecycle. */
  public static void registerLifecycle() {
    ServerEntityEvents.ENTITY_UNLOAD.register((Entity entity, ServerWorld world) -> {
      if (entity != null) {
        LATCH.remove(entity.getUuid());
      }
    });
    ServerLifecycleEvents.SERVER_STOPPING.register(server -> clear());
  }

  /** Drop all latch state (server stop, or a test). */
  public static void clear() {
    LATCH.clear();
  }

  /** Test seam: current latch size (bounded by the number of currently-conditioned entities). */
  public static int latchSize() {
    return LATCH.size();
  }

  /**
   * Condition every approved mob inside the interpreted chunk.
   *
   * @return {@code NO_CHANGE} when the switch is off (zero further work, zero allocation),
   *         {@code NO_TARGET} when the chunk holds no approved mob, otherwise {@code SUCCESS}
   *         when at least one mob was changed and {@code NO_CHANGE} when none needed changing.
   */
  public static ActuatorOutcome conditionChunk(ServerWorld world, ChunkInterpretation interpretation) {
    if (!MobConditioningConfig.enabled) {
      return ActuatorOutcome.NO_CHANGE; // disabled: vanilla behaviour, zero conditioning work
    }
    if (world == null || interpretation == null || interpretation.semantics == null
        || interpretation.chunkPos == null) {
      return ActuatorOutcome.THRESHOLD_NOT_MET;
    }
    if (!SpatialBehaviorHelper.isChunkLoaded(world, interpretation.chunkPos)) {
      return ActuatorOutcome.THRESHOLD_NOT_MET;
    }

    long startNs = System.nanoTime();
    ChunkPos chunkPos = interpretation.chunkPos;
    SubstrateSemantics semantics = interpretation.semantics;
    IntentType intent = interpretation.primaryIntent != null ? interpretation.primaryIntent.type : null;
    ModalSemantics modal = interpretation.modalSemantics;

    Box chunkArea = new Box(
        chunkPos.getStartX(), world.getBottomY(), chunkPos.getStartZ(),
        chunkPos.getStartX() + 16, world.getTopY(), chunkPos.getStartZ() + 16);

    MobConditioningMetrics.addInterpretationLookups(1);
    int evaluated = 0;
    int conditioned = 0;
    int transitions = 0;
    boolean acted = false;

    for (MobEntity mob : world.getEntitiesByClass(MobEntity.class, chunkArea, MobEntity::isAlive)) {
      SpeciesConditioning species = SpeciesConditioning.of(mob);
      if (species == null || species.group() == SpeciesConditioning.Group.VILLAGER) {
        continue; // not an approved general species, or owned by the dedicated VillageActuator
      }
      evaluated++;

      UUID id = mob.getUuid();
      int prev = LATCH.getOrDefault(id, 0);
      int next = MobConditioningEngine.evaluate(semantics, intent, modal, species, prev);
      if (next != prev) {
        transitions++;
      }

      boolean changed = species.group() == SpeciesConditioning.Group.PASSIVE
          ? applyPassive(world, mob, semantics, interpretation, prev, next)
          : applyHostile(world, mob, species, semantics, modal, interpretation, prev, next);

      if (changed) {
        conditioned++;
        acted = true;
      }
      if (next == 0) {
        LATCH.remove(id);
      } else {
        LATCH.put(id, next);
      }
    }

    MobConditioningMetrics.recordChunk(System.nanoTime() - startNs);
    MobConditioningMetrics.addEntitiesEvaluated(evaluated);
    MobConditioningMetrics.addEntitiesConditioned(conditioned);
    MobConditioningMetrics.addStateTransitions(transitions);

    if (evaluated == 0) {
      return ActuatorOutcome.NO_TARGET;
    }
    return acted ? ActuatorOutcome.SUCCESS : ActuatorOutcome.NO_CHANGE;
  }

  // ── Passive application (cow / sheep / pig) ──────────────────────────────────────────────────

  private static boolean applyPassive(ServerWorld world, MobEntity mob, SubstrateSemantics semantics,
                                      ChunkInterpretation interpretation, int prev, int next) {
    boolean changed = false;

    // Exactly one movement intent is active (priority flee > migrate > explore > wander).
    Vec3d target = null;
    double speed = 0.0;
    boolean engaged = false;
    boolean newlyEngaged = false;

    if (MobConditioningEngine.has(next, MobConditioningEngine.BAND_AVOID)) {
      engaged = true;
      newlyEngaged = !MobConditioningEngine.has(prev, MobConditioningEngine.BAND_AVOID);
      target = SpatialBehaviorHelper.fleeFromCorridor(mob.getPos(), interpretation, 16.0);
      speed = 1.15;
    } else if (MobConditioningEngine.has(next, MobConditioningEngine.BAND_MIGRATE)) {
      engaged = true;
      newlyEngaged = !MobConditioningEngine.has(prev, MobConditioningEngine.BAND_MIGRATE);
      target = SpatialBehaviorHelper.corridorTarget(world, mob.getPos(), interpretation, 24.0);
      speed = 1.0;
    } else if (MobConditioningEngine.has(next, MobConditioningEngine.BAND_EXPLORE)) {
      engaged = true;
      newlyEngaged = !MobConditioningEngine.has(prev, MobConditioningEngine.BAND_EXPLORE);
      target = SpatialBehaviorHelper.corridorTarget(world, mob.getPos(), interpretation, 18.0);
      speed = 0.9;
    } else if (MobConditioningEngine.has(next, MobConditioningEngine.BAND_WANDER)) {
      engaged = true;
      newlyEngaged = !MobConditioningEngine.has(prev, MobConditioningEngine.BAND_WANDER);
      target = SpatialBehaviorHelper.corridorTarget(world, mob.getPos(), interpretation, 10.0);
      speed = 0.75;
    }

    if (engaged && mob.getNavigation() != null
        && MobConditioningEngine.shouldWriteNavigation(newlyEngaged, true, mob.getNavigation().isIdle())) {
      if (moveTo(mob, target, speed)) {
        changed = true;
        MobConditioningMetrics.addNavigationWrites(1);
      }
    }

    if (MobConditioningEngine.has(next, MobConditioningEngine.BAND_BREED)
        && mob instanceof AnimalEntity animal) {
      if (shouldLiftBreedingCooldown(animal.getBreedingAge())) {
        animal.setBreedingAge(0);
        changed = true;
      }
    }

    return changed;
  }

  // ── Hostile application (zombie / skeleton) ──────────────────────────────────────────────────

  private static boolean applyHostile(ServerWorld world, MobEntity mob, SpeciesConditioning species,
                                      SubstrateSemantics semantics, ModalSemantics modal,
                                      ChunkInterpretation interpretation, int prev, int next) {
    boolean changed = false;
    int applications = 0;
    int removals = 0;

    boolean stress = MobConditioningEngine.has(next, MobConditioningEngine.BAND_STRESS);

    // Stress modifier — species-specific attribute target.
    if (species.attributeTarget() == SpeciesConditioning.AttributeTarget.ATTACK_SPEED) {
      EntityAttributeInstance attack = mob.getAttributeInstance(EntityAttributes.GENERIC_ATTACK_SPEED);
      int r = setModifier(attack, UTD_STRESS_ATTACK, "utd_stress_attack_speed",
          stress ? MobConditioningEngine.stressAttackAdd(semantics) : 0.0);
      applications += r == 1 ? 1 : 0;
      removals += r == -1 ? 1 : 0;
      changed |= r != 0;
    } else {
      EntityAttributeInstance move = mob.getAttributeInstance(EntityAttributes.GENERIC_MOVEMENT_SPEED);
      int r = setModifier(move, UTD_STRESS_SPEED, "utd_stress_speed",
          stress ? MobConditioningEngine.stressSpeedAdd(semantics) : 0.0);
      applications += r == 1 ? 1 : 0;
      removals += r == -1 ? 1 : 0;
      changed |= r != 0;
    }

    EntityAttributeInstance follow = mob.getAttributeInstance(EntityAttributes.GENERIC_FOLLOW_RANGE);
    int rf = setModifier(follow, UTD_STRESS_FOLLOW, "utd_stress_follow",
        stress ? MobConditioningEngine.stressFollowAdd(semantics) : 0.0);
    applications += rf == 1 ? 1 : 0;
    removals += rf == -1 ? 1 : 0;
    changed |= rf != 0;

    // Modal combative boost — independent stable UUIDs, explicitly removed on recovery.
    boolean modalEngaged = MobConditioningEngine.has(next, MobConditioningEngine.BAND_MODAL);
    double combative = (modal != null && modalEngaged) ? modal.combativeIntensity : 0.0;
    int rm = setModifier(mob.getAttributeInstance(EntityAttributes.GENERIC_MOVEMENT_SPEED),
        UTD_MODAL_SPEED, "utd_modal_speed", MobConditioningEngine.modalSpeedAdd(combative));
    applications += rm == 1 ? 1 : 0;
    removals += rm == -1 ? 1 : 0;
    changed |= rm != 0;
    int rfm = setModifier(mob.getAttributeInstance(EntityAttributes.GENERIC_FOLLOW_RANGE),
        UTD_MODAL_FOLLOW, "utd_modal_follow", MobConditioningEngine.modalFollowAdd(combative));
    applications += rfm == 1 ? 1 : 0;
    removals += rfm == -1 ? 1 : 0;
    changed |= rfm != 0;

    MobConditioningMetrics.addModifierApplications(applications);
    MobConditioningMetrics.addModifierRemovals(removals);

    // Conflict conditioning — a single bounded corridor navigation preference on engagement.
    boolean conflict = MobConditioningEngine.has(next, MobConditioningEngine.BAND_AVOID);
    if (conflict && mob.getNavigation() != null) {
      boolean newlyEngaged = !MobConditioningEngine.has(prev, MobConditioningEngine.BAND_AVOID);
      if (MobConditioningEngine.shouldWriteNavigation(newlyEngaged, true, mob.getNavigation().isIdle())) {
        Vec3d target = SpatialBehaviorHelper.corridorTarget(world, mob.getPos(), interpretation, 20.0);
        if (moveTo(mob, target, 1.2)) {
          changed = true;
          MobConditioningMetrics.addNavigationWrites(1);
        }
      }
    }

    return changed;
  }

  // ── Shared helpers ───────────────────────────────────────────────────────────────────────────

  /**
   * Breeding application policy (pure, world-free — unit-testable without a Minecraft runtime).
   *
   * <p>{@link MobConditioningEngine#BAND_BREED} may only <em>lift an active post-breed cooldown</em>
   * (a positive breeding age → {@code 0}, i.e. an adult that can breed again once fed). It must
   * never force or refresh the love state: per the Minecraft 1.20.4 {@code AnimalEntity} source,
   * {@code lovePlayer(null)} sets {@code loveTicks = 600}, which bypasses the vanilla food gate
   * (only a breeding item normally calls it) and re-fires the {@code ADD_BREEDING_PARTICLES} entity
   * status on every pass. Only a positive breeding age is actionable; a baby (negative age) and an
   * already-ready adult (zero age) are left untouched, so vanilla food/cooldown semantics own the
   * actual breeding decision.
   */
  static boolean shouldLiftBreedingCooldown(int breedingAge) {
    return breedingAge > 0;
  }

  private static boolean moveTo(MobEntity mob, Vec3d target, double speed) {
    if (mob.getNavigation() == null || target == null) {
      return false;
    }
    mob.getNavigation().startMovingTo(target.x, target.y, target.z, speed);
    return true;
  }

  /**
   * Apply or remove an attribute modifier idempotently.
   *
   * @return {@code 1} when a modifier was (re)applied, {@code -1} when one was removed,
   *         {@code 0} when nothing changed.
   */
  private static int setModifier(EntityAttributeInstance instance, UUID id, String name, double value) {
    if (instance == null) {
      return 0;
    }
    EntityAttributeModifier existing = instance.getModifier(id);
    if (value <= 0.0) {
      if (existing != null) {
        instance.removeModifier(id);
        return -1;
      }
      return 0;
    }
    if (existing != null && Math.abs(existing.getValue() - value) < MODIFIER_EPSILON) {
      return 0; // unchanged — never rewrite an equal modifier
    }
    if (existing != null) {
      instance.removeModifier(id);
    }
    instance.addTemporaryModifier(new EntityAttributeModifier(
        id, name, value, EntityAttributeModifier.Operation.ADDITION));
    return 1;
  }
}
