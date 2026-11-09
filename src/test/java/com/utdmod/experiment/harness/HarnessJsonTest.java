package com.utdmod.experiment.harness;

import org.junit.jupiter.api.Test;

import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertTrue;

/** Deterministic JSON writer used for the machine-readable record artifact. */
class HarnessJsonTest {

  @Test
  void escapesSpecialCharacters() {
    assertEquals("\"a\\\"b\"", HarnessJson.write("a\"b"));
    assertEquals("\"a\\\\b\"", HarnessJson.write("a\\b"));
    assertEquals("\"a\\nb\"", HarnessJson.write("a\nb"));
  }

  @Test
  void serialisesNullsAndNonFiniteNumbers() {
    assertEquals("null", HarnessJson.write(null));
    assertEquals("null", HarnessJson.write(Double.NaN));
    assertEquals("null", HarnessJson.write(Double.POSITIVE_INFINITY));
  }

  @Test
  void serialisesNestedStructures() {
    Map<String, Object> m = new LinkedHashMap<>();
    m.put("name", "utd");
    m.put("count", 3);
    m.put("ok", true);
    m.put("items", List.of(1, 2));
    m.put("none", null);

    String json = HarnessJson.write(m);
    assertTrue(json.contains("\"name\": \"utd\""));
    assertTrue(json.contains("\"count\": 3"));
    assertTrue(json.contains("\"ok\": true"));
    assertTrue(json.contains("\"none\": null"));
    assertTrue(json.startsWith("{"));
    assertTrue(json.endsWith("}"));
  }

  @Test
  void serialisesEmptyCollections() {
    assertEquals("{}", HarnessJson.write(new LinkedHashMap<>()));
    assertEquals("[]", HarnessJson.write(new ArrayList<>()));
  }

  @Test
  void recordProducesValidLookingJson() {
    HarnessMetadata md = HarnessMetadata.builder("utd-json", HarnessProtocolType.MINING)
        .worldSeed("42")
        .build();
    HarnessRecord record = new HarnessRecord(md, new MiningProtocol(
        new net.minecraft.util.math.ChunkPos(0, 0), 1, "minecraft:stone"));
    String json = HarnessJson.write(record.toMap());
    assertTrue(json.contains("\"final_state\": \"INITIALIZING\""));
    assertFalse(json.contains("NaN"));
  }
}
