package com.utdmod.experiment.harness;

import net.minecraft.util.math.ChunkPos;
import org.junit.jupiter.api.Test;

import java.util.List;
import java.util.Map;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertTrue;

/** Phase 2: the three initial protocol specifications. */
class HarnessProtocolTest {

  @Test
  void miningProtocolDescribesRequestedIntervention() {
    MiningProtocol protocol = new MiningProtocol(new ChunkPos(3, -2), 12, "minecraft:oak_log");

    assertEquals(HarnessProtocolType.MINING, protocol.type());
    assertEquals("mining:minecraft:oak_log:12", protocol.protocolId());

    HarnessInterventionSpec spec = protocol.spec();
    assertEquals(HarnessProtocolType.MINING, spec.type);
    assertEquals(new ChunkPos(3, -2), spec.targetChunk);
    assertEquals("minecraft:oak_log", spec.parameters.get("block_id"));
    assertEquals(12, spec.parameters.get("target_block_count"));
    assertTrue(spec.route.isEmpty());
  }

  @Test
  void miningProtocolDefaultsAndClamps() {
    MiningProtocol protocol = new MiningProtocol(new ChunkPos(0, 0), -5, null);
    assertEquals("minecraft:stone", protocol.spec().parameters.get("block_id"));
    assertEquals(0, protocol.spec().parameters.get("target_block_count"));
  }

  @Test
  void movementProtocolRouteAndTarget() {
    List<ChunkPos> route = List.of(new ChunkPos(0, 0), new ChunkPos(1, 0), new ChunkPos(2, 0));
    MovementProtocol protocol = new MovementProtocol(route);

    assertEquals(HarnessProtocolType.MOVEMENT, protocol.type());
    assertEquals(route, protocol.route());

    HarnessInterventionSpec spec = protocol.spec();
    assertEquals(route.size(), spec.parameters.get("waypoint_count"));
    assertEquals(new ChunkPos(2, 0), spec.targetChunk, "movement target is the final waypoint");
    assertEquals(route, spec.route);
  }

  @Test
  void constructionProtocolDocumentsMissingExecutor() {
    ConstructionProtocol protocol = new ConstructionProtocol(new ChunkPos(0, 0), 4, "minecraft:cobblestone");

    assertEquals(HarnessProtocolType.CONSTRUCTION, protocol.type());
    assertFalse(protocol.executorAvailable(),
        "no reliable construction executor exists; the protocol must declare this");
    assertEquals(Boolean.FALSE, protocol.spec().parameters.get("executor_available"));
  }

  @Test
  void protocolMapCarriesDurationsAndIntervention() {
    MiningProtocol protocol = new MiningProtocol(
        new ChunkPos(0, 0), 5, "minecraft:stone", 10, 20, 10, 10);
    Map<String, Object> map = protocol.toMap();

    assertEquals("mining:minecraft:stone:5", map.get("protocol_id"));
    assertEquals("MINING", map.get("type"));
    assertEquals(10, map.get("baseline_ticks"));
    assertEquals(20, map.get("intervention_ticks"));
    assertEquals(10, map.get("observation_ticks"));
    assertEquals(10, map.get("recovery_ticks"));
    assertTrue(map.get("intervention") instanceof Map);
  }
}
