package com.utdmod.mob;

import org.junit.jupiter.api.Test;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertSame;
import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.junit.jupiter.api.Assertions.assertTrue;

/**
 * Unit tests for {@link SpeciesConditioning} — the approved-species table.
 *
 * <p>Only the six species approved by the architecture audit may be present, and each must map to
 * a species-specific group and attribute target. {@link SpeciesConditioning#of} itself is not
 * exercised here because it reads {@code EntityType}, a Minecraft registry that requires a live
 * bootstrap; that path is covered by source inspection and the registration/execution audit.
 */
class SpeciesConditioningTest {

  @Test
  void approvedSpeciesSet_isExactlyTheSixAuditedSpecies() {
    assertEquals(6, SpeciesConditioning.values().length,
        "exactly six species are approved; adding another requires a new audit decision");
    assertSame(SpeciesConditioning.COW, SpeciesConditioning.valueOf("COW"));
    assertSame(SpeciesConditioning.SHEEP, SpeciesConditioning.valueOf("SHEEP"));
    assertSame(SpeciesConditioning.PIG, SpeciesConditioning.valueOf("PIG"));
    assertSame(SpeciesConditioning.ZOMBIE, SpeciesConditioning.valueOf("ZOMBIE"));
    assertSame(SpeciesConditioning.SKELETON, SpeciesConditioning.valueOf("SKELETON"));
    assertSame(SpeciesConditioning.VILLAGER, SpeciesConditioning.valueOf("VILLAGER"));
  }

  @Test
  void groupMapping_isSpeciesFamilySpecific() {
    assertEquals(SpeciesConditioning.Group.PASSIVE, SpeciesConditioning.COW.group());
    assertEquals(SpeciesConditioning.Group.PASSIVE, SpeciesConditioning.SHEEP.group());
    assertEquals(SpeciesConditioning.Group.PASSIVE, SpeciesConditioning.PIG.group());
    assertEquals(SpeciesConditioning.Group.HOSTILE, SpeciesConditioning.ZOMBIE.group());
    assertEquals(SpeciesConditioning.Group.HOSTILE, SpeciesConditioning.SKELETON.group());
    assertEquals(SpeciesConditioning.Group.VILLAGER, SpeciesConditioning.VILLAGER.group());
  }

  @Test
  void attributeTarget_usesExistingEffectiveVanillaAttributes() {
    // Phase 1 correction: vanilla 1.20.4 skeletons have no GENERIC_ATTACK_SPEED and
    // BowAttackGoal timing ignores it, so both approved hostile species target the
    // existing GENERIC_MOVEMENT_SPEED attribute that feeds vanilla navigation speed.
    assertEquals(SpeciesConditioning.AttributeTarget.MOVEMENT_SPEED,
        SpeciesConditioning.ZOMBIE.attributeTarget());
    assertEquals(SpeciesConditioning.AttributeTarget.MOVEMENT_SPEED,
        SpeciesConditioning.SKELETON.attributeTarget());
    for (SpeciesConditioning s : SpeciesConditioning.values()) {
      assertTrue(s.attributeTarget() == SpeciesConditioning.AttributeTarget.MOVEMENT_SPEED
              || s.attributeTarget() == SpeciesConditioning.AttributeTarget.NONE,
          "only existing effective attributes may be targeted");
    }
  }

  @Test
  void villagersUseNoAttributeTarget() {
    assertEquals(SpeciesConditioning.AttributeTarget.NONE, SpeciesConditioning.VILLAGER.attributeTarget());
    assertEquals(SpeciesConditioning.AttributeTarget.NONE,
        SpeciesConditioning.VILLAGER.attributeTarget(),
        "villagers are owned by the dedicated VillageActuator");
  }

  @Test
  void ofRejectsNullMob() {
    // Null-safety of the resolver entry point (does not touch the entity-type registry).
    assertEquals(null, SpeciesConditioning.of(null));
  }
}
