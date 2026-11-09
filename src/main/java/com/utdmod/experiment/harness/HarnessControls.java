package com.utdmod.experiment.harness;

import net.minecraft.util.math.ChunkPos;

import java.util.ArrayList;
import java.util.LinkedHashSet;
import java.util.List;
import java.util.Set;

/**
 * Validates and reports control-region isolation.
 *
 * <p>A control region must not share chunks with the intervention target or its observation ring,
 * otherwise the control would be contaminated by the intervention and the intervention-vs-control
 * comparison would be invalid.
 */
public final class HarnessControls {

  private HarnessControls() {}

  /** Result of a control-region isolation check. */
  public record Validation(List<String> warnings) {
    public boolean isolated() {
      return warnings.isEmpty();
    }
  }

  /** Chunk key used for set comparisons, e.g. {@code "12,-4"}. */
  public static String key(ChunkPos p) {
    return p.x + "," + p.z;
  }

  public static List<String> keys(List<ChunkPos> chunks) {
    List<String> out = new ArrayList<>();
    for (ChunkPos p : chunks) {
      out.add(key(p));
    }
    return out;
  }

  /** @return whether every control chunk is disjoint from both target and observation chunks. */
  public static Validation validate(
      List<ChunkPos> target, List<ChunkPos> observation, List<ChunkPos> control) {
    List<String> warnings = new ArrayList<>();
    Set<String> t = new LinkedHashSet<>(keys(target));
    Set<String> o = new LinkedHashSet<>(keys(observation));
    Set<String> c = new LinkedHashSet<>(keys(control));

    for (String s : c) {
      if (t.contains(s)) {
        warnings.add("control chunk " + s + " overlaps an intervention target chunk");
      }
      if (o.contains(s)) {
        warnings.add("control chunk " + s + " overlaps an observation chunk");
      }
    }
    for (String s : o) {
      if (t.contains(s)) {
        warnings.add("observation chunk " + s + " overlaps an intervention target chunk");
      }
    }
    return new Validation(List.copyOf(warnings));
  }
}
