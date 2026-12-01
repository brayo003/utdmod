package com.utdmod.mob;

import org.junit.jupiter.api.AfterEach;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;

import java.util.Properties;

import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertTrue;

/**
 * Unit tests for {@link MobConditioningConfig} — the independent General Mobs conditioning switch.
 */
class MobConditioningConfigTest {

  @BeforeEach
  @AfterEach
  void resetSwitch() {
    MobConditioningConfig.setEnabled(false);
  }

  @Test
  void defaultIsDisabled() {
    assertFalse(MobConditioningConfig.enabled,
        "the conditioning layer must default off so vanilla behaviour is the out-of-the-box state");
  }

  @Test
  void loadReadsEnabledTrue() {
    Properties p = new Properties();
    p.setProperty(MobConditioningConfig.KEY_ENABLED, "true");
    MobConditioningConfig.load(p);
    assertTrue(MobConditioningConfig.enabled);
  }

  @Test
  void loadReadsEnabledFalse() {
    Properties p = new Properties();
    p.setProperty(MobConditioningConfig.KEY_ENABLED, "false");
    MobConditioningConfig.setEnabled(true);
    MobConditioningConfig.load(p);
    assertFalse(MobConditioningConfig.enabled);
  }

  @Test
  void loadMissingKeyFallsBackToDisabled() {
    Properties p = new Properties();
    p.setProperty("some_other_key", "true");
    MobConditioningConfig.setEnabled(true);
    MobConditioningConfig.load(p);
    assertFalse(MobConditioningConfig.enabled, "a missing key must fall back to the conservative default");
  }

  @Test
  void loadNullIsNoOp() {
    MobConditioningConfig.setEnabled(true);
    MobConditioningConfig.load(null);
    assertTrue(MobConditioningConfig.enabled, "a null properties source must not change the current value");
  }

  @Test
  void keyIsStable() {
    assertTrue("mob_conditioning_enabled".equals(MobConditioningConfig.KEY_ENABLED),
        "the property key is part of the documented configuration surface and must not drift");
  }
}
