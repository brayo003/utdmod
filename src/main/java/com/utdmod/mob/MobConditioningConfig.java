package com.utdmod.mob;

import java.util.Properties;

/**
 * Independent feature switch for General Mobs conditioning.
 *
 * <p>Deliberately <b>separate</b> from {@link com.utdmod.config.UTDConfig}: that class is pinned
 * by the reference-source contract and must not be edited by this phase. This switch is also
 * independent of every other UTD experimental system (modal, semantic telemetry, substrate
 * tuning) — enabling General Mobs conditioning never silently enables an unrelated feature.
 *
 * <p>Default is {@code false} (conservative): with the switch off, the actuator performs no work
 * and vanilla mob behaviour is preserved exactly.
 */
public final class MobConditioningConfig {

  /** Property key read from {@code utd-mod-config.properties}. */
  public static final String KEY_ENABLED = "mob_conditioning_enabled";

  /** Master switch. Volatile so a reload is visible to the server tick thread. */
  public static volatile boolean enabled = false;

  private MobConditioningConfig() {}

  public static void load(Properties props) {
    if (props == null) {
      return;
    }
    enabled = Boolean.parseBoolean(props.getProperty(KEY_ENABLED, "false"));
  }

  /** Test seam: force the switch without a properties file. */
  public static void setEnabled(boolean value) {
    enabled = value;
  }
}
