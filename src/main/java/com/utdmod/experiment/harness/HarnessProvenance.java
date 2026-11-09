package com.utdmod.experiment.harness;

import com.utdmod.provenance.SessionProvenance;
import net.fabricmc.loader.api.FabricLoader;

import java.util.Map;

/**
 * Reads the existing runtime provenance and version metadata for harness records.
 *
 * <p>This only <em>reads</em> {@code SessionProvenance}; the provenance instrumentation itself is
 * untouched. All lookups are defensive: a missing container or a headless test environment degrades
 * to {@code "unknown"} rather than throwing.
 */
public final class HarnessProvenance {

  public static final String UNKNOWN = "unknown";
  public static final String UNAVAILABLE = "unavailable";

  private HarnessProvenance() {}

  /** A compact, stable provenance identifier for correlation with the provenance record. */
  public static String provenanceId() {
    try {
      Map<String, Object> record = SessionProvenance.capture();
      String artifact = UNAVAILABLE;
      String jar = UNAVAILABLE;
      Object executable = record.get("executable");
      if (executable instanceof Map<?, ?> m) {
        artifact = str(m.get("loaded_artifact_type"));
        jar = str(m.get("running_jar_sha256"));
      }
      Object complete = record.getOrDefault("provenance_complete", false);
      Object verified = record.getOrDefault("provenance_verified", false);
      return "artifact=" + artifact + ";jar=" + jar
          + ";complete=" + complete + ";verified=" + verified;
    } catch (Throwable t) {
      return UNAVAILABLE;
    }
  }

  private static String str(Object value) {
    return value == null ? UNAVAILABLE : String.valueOf(value);
  }

  public static String minecraftVersion() {
    try {
      return net.minecraft.SharedConstants.getGameVersion().getName();
    } catch (Throwable t) {
      return UNKNOWN;
    }
  }

  public static String fabricLoaderVersion() {
    return modVersion("fabricloader");
  }

  public static String fabricApiVersion() {
    return modVersion("fabric-api");
  }

  public static String utdVersion() {
    return modVersion("utdmod");
  }

  private static String modVersion(String modId) {
    try {
      return FabricLoader.getInstance()
          .getModContainer(modId)
          .map(c -> c.getMetadata().getVersion().getFriendlyString())
          .orElse(UNKNOWN);
    } catch (Throwable t) {
      return UNKNOWN;
    }
  }
}
