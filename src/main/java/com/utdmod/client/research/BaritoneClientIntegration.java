package com.utdmod.client.research;

import java.lang.reflect.Constructor;
import java.util.function.Supplier;
import net.fabricmc.loader.api.FabricLoader;
import net.minecraft.client.MinecraftClient;

/**
 * Optional-integration bridge between the research client controller and Baritone.
 *
 * <p>Baritone is an <em>optional</em> runtime integration: its API is only a compile-time
 * dependency ({@code modCompileOnly} in {@code build.gradle}) and no Baritone dependency is declared
 * in {@code fabric.mod.json}. This class is the single place that decides whether a Baritone-backed
 * executor may be created. It never references the Baritone API or the Baritone-backed executor
 * class at compile time — the implementation is created reflectively — so a client without Baritone
 * can tick the research controller without triggering a {@link NoClassDefFoundError}.
 */
public final class BaritoneClientIntegration {

  static final String BARITONE_MOD_ID = "baritone";
  static final String BARITONE_EXECUTOR_CLASS = "com.utdmod.client.research.ClientBaritoneExecutor";

  /** The Baritone API class that the API-bearing artifact exposes and the standalone one hides. */
  static final String BARITONE_API_CLASS = "baritone.api.BaritoneAPI";

  private BaritoneClientIntegration() {}

  /** Why a Baritone-backed executor can or cannot be created. */
  public enum Reason {
    /** The Baritone API resolves and a Baritone-backed executor can be constructed. */
    AVAILABLE,
    /** The Baritone mod is not installed in this Fabric runtime. */
    MOD_ABSENT,
    /** The mod is present but the expected API classes cannot be loaded (wrong artifact). */
    API_INCOMPATIBLE
  }

  /** Outcome of a runtime Baritone probe: never inferred from the mere presence of a JAR. */
  public static final class Availability {
    public final boolean available;
    public final Reason reason;
    public final String detail;

    Availability(boolean available, Reason reason, String detail) {
      this.available = available;
      this.reason = reason;
      this.detail = detail == null ? "" : detail;
    }
  }

  /** @return whether the Baritone mod is loaded in the current Fabric runtime. */
  public static boolean isBaritoneLoaded() {
    try {
      return FabricLoader.getInstance().isModLoaded(BARITONE_MOD_ID);
    } catch (Throwable t) {
      // Fabric Loader is not available (e.g. headless unit tests): treat Baritone as absent.
      return false;
    }
  }

  /**
   * Resolves Baritone availability reflectively. Both the mod id and the actual API class must
   * resolve: a mod file that is loaded but does not expose {@code baritone.api.BaritoneAPI} (for
   * example the fully-obfuscated "standalone" artifact) is reported as {@link Reason#API_INCOMPATIBLE}
   * rather than being mistaken for a working integration.
   */
  public static Availability probe() {
    if (!isBaritoneLoaded()) {
      return new Availability(false, Reason.MOD_ABSENT, "baritone mod not loaded");
    }
    try {
      Class.forName(BARITONE_API_CLASS);
    } catch (Throwable t) {
      return new Availability(
          false, Reason.API_INCOMPATIBLE,
          "baritone present but api class " + BARITONE_API_CLASS + " unavailable: "
              + t.getClass().getSimpleName());
    }
    try {
      Class.forName(BARITONE_EXECUTOR_CLASS);
    } catch (Throwable t) {
      return new Availability(
          false, Reason.API_INCOMPATIBLE,
          "baritone-backed executor unavailable: " + t.getClass().getSimpleName());
    }
    return new Availability(true, Reason.AVAILABLE, "baritone api available");
  }

  /**
   * Creates the executor for the current client. Returns a {@link NoOpClientResearchExecutor} when
   * Baritone is absent or when the Baritone-backed implementation cannot be instantiated.
   */
  public static ClientResearchExecutor createExecutor(MinecraftClient client) {
    return selectExecutor(
        isBaritoneLoaded(),
        () -> reflectiveBaritoneExecutor(client),
        () -> NoOpClientResearchExecutor.INSTANCE);
  }

  /**
   * Pure selection logic, separated so both the Baritone-present and Baritone-absent behaviours are
   * independently testable without a real Baritone runtime.
   */
  static ClientResearchExecutor selectExecutor(
      boolean baritoneLoaded,
      Supplier<ClientResearchExecutor> baritoneFactory,
      Supplier<ClientResearchExecutor> fallbackFactory) {
    if (baritoneLoaded) {
      try {
        ClientResearchExecutor executor = baritoneFactory.get();
        if (executor != null) {
          return executor;
        }
      } catch (Throwable t) {
        // A partially-present or incompatible Baritone must not break the client: fall through.
      }
    }
    return fallbackFactory.get();
  }

  private static ClientResearchExecutor reflectiveBaritoneExecutor(MinecraftClient client) {
    try {
      Class<?> type = Class.forName(BARITONE_EXECUTOR_CLASS);
      Constructor<?> constructor = type.getDeclaredConstructor(MinecraftClient.class);
      constructor.setAccessible(true);
      Object instance = constructor.newInstance(client);
      if (instance instanceof ClientResearchExecutor executor) {
        return executor;
      }
    } catch (Throwable t) {
      // Baritone API not actually present at runtime, or an incompatible version.
    }
    return null;
  }
}
