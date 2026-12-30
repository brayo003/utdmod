package com.utdmod.mob;

import net.minecraft.entity.EntityType;
import net.minecraft.entity.mob.MobEntity;

/**
 * The species approved by the UTD mob architecture audit for General Mobs conditioning.
 *
 * <p>Only these six species are conditioned. Every other vanilla mob (chickens, wolves,
 * spiders, bees, dolphins, wandering traders, and all variants such as drowned/husk/stray/
 * zombie-villager) is <b>deliberately excluded</b> and keeps its vanilla behaviour untouched.
 * Exclusion is the safe default: the audit identified un-approached variants (flying, aquatic,
 * tamed, raider) as mis-fit for generic conditioning.
 *
 * <p>Species are resolved by exact {@link EntityType}, not by superclass, so a variant
 * (e.g. {@code DrownedEntity extends ZombieEntity}) is never silently captured.
 *
 * <p>The conditioning <em>magnitudes</em> for the three passive grazers (cow/sheep/pig) are
 * identical by design: the audit found no source-grounded species-specific behavioural
 * difference between them, and inventing one would contradict the "do not invent
 * species-specific behaviour" constraint. The three hostile species differ concretely
 * ({@link #attributeTarget()}): both hostile species are conditioned on
 * {@code GENERIC_MOVEMENT_SPEED}. Minecraft 1.20.4 skeletons do not expose
 * {@code GENERIC_ATTACK_SPEED}, and vanilla {@code BowAttackGoal} timing is independent of it;
 * movement speed is present and feeds vanilla path speed.
 */
public enum SpeciesConditioning {

  COW(Group.PASSIVE, AttributeTarget.MOVEMENT_SPEED),
  SHEEP(Group.PASSIVE, AttributeTarget.MOVEMENT_SPEED),
  PIG(Group.PASSIVE, AttributeTarget.MOVEMENT_SPEED),
  ZOMBIE(Group.HOSTILE, AttributeTarget.MOVEMENT_SPEED),
  SKELETON(Group.HOSTILE, AttributeTarget.MOVEMENT_SPEED),
  /** Villagers are conditioned by the dedicated {@code VillageActuator}; this descriptor exists
   *  for parity/testing and is intentionally not re-applied by the General Mobs layer. */
  VILLAGER(Group.VILLAGER, AttributeTarget.NONE);

  /** Behavioural family; the conditioning band set is selected by group. */
  public enum Group { PASSIVE, HOSTILE, VILLAGER }

  /** Which vanilla attribute a hostile species' stress modifier is written to. */
  /** Effective vanilla attribute target. ATTACK_SPEED is not a valid live target. */
  public enum AttributeTarget { MOVEMENT_SPEED, NONE }

  private final Group group;
  private final AttributeTarget attributeTarget;

  SpeciesConditioning(Group group, AttributeTarget attributeTarget) {
    this.group = group;
    this.attributeTarget = attributeTarget;
  }

  public Group group() {
    return group;
  }

  public AttributeTarget attributeTarget() {
    return attributeTarget;
  }

  /**
   * Resolve the approved species for a mob, or {@code null} when the mob is not an approved
   * species (in which case it must be left completely untouched).
   */
  public static SpeciesConditioning of(MobEntity mob) {
    if (mob == null) {
      return null;
    }
    EntityType<?> type = mob.getType();
    if (type == EntityType.COW) return COW;
    if (type == EntityType.SHEEP) return SHEEP;
    if (type == EntityType.PIG) return PIG;
    if (type == EntityType.ZOMBIE) return ZOMBIE;
    if (type == EntityType.SKELETON) return SKELETON;
    if (type == EntityType.VILLAGER) return VILLAGER;
    return null;
  }
}
