package com.utdmod.api;

import com.utdmod.tension.AspectType;

import net.minecraft.server.world.ServerWorld;
import net.minecraft.util.Identifier;
import net.minecraft.util.math.ChunkPos;

import java.util.Collections;
import java.util.EnumMap;
import java.util.Map;

/**
 * Immutable request submitted through {@link UTDActuationProvider}.
 *
 * <p>A request carries only externally meaningful inputs: the target world and chunk, the
 * registered source id, an event type, bounded aspect channel inputs and a bounded disturbance
 * magnitude. The current world tick used for rate limiting and the event stamp is derived from the
 * supplied world by the provider, so a caller cannot spoof time.
 *
 * <p>The aspect map is defensively copied into an unmodifiable {@link EnumMap}; a {@code null} map
 * becomes empty. Passing a request never grants access to UTD internals beyond the seven-step
 * validation chain.
 *
 * @param requestId            caller-supplied correlation id; may be {@code null}, in which case
 *                             {@link UTDActuationProvider#submit(ActuationRequest)} allocates one
 * @param world                target world
 * @param sourceId             a registered source id (see {@link SubstrateSourceRegistry})
 * @param eventType            non-null event-type identifier
 * @param target               target chunk; may be {@code null} only to elicit a {@code NO_CHUNK}
 *                             rejection (never a force-load)
 * @param aspectInputs         optional aspect channel inputs, each in {@code [0, 1]}
 * @param disturbanceMagnitude bounded magnitude in {@code [0, }{@link SubstrateEvent#MAX_DISTURBANCE}{@code ]}
 */
public record ActuationRequest(
    String requestId,
    ServerWorld world,
    String sourceId,
    Identifier eventType,
    ChunkPos target,
    Map<AspectType, Double> aspectInputs,
    double disturbanceMagnitude
) {
    public ActuationRequest {
        EnumMap<AspectType, Double> copy = new EnumMap<>(AspectType.class);
        if (aspectInputs != null) {
            copy.putAll(aspectInputs);
        }
        aspectInputs = Collections.unmodifiableMap(copy);
    }

    /**
     * Build a request whose correlation id is allocated by the provider on submit.
     *
     * @see #ActuationRequest(String, ServerWorld, String, Identifier, ChunkPos, Map, double)
     */
    public static ActuationRequest of(ServerWorld world, String sourceId, Identifier eventType,
                                      ChunkPos target, Map<AspectType, Double> aspectInputs,
                                      double disturbanceMagnitude) {
        return new ActuationRequest(null, world, sourceId, eventType, target, aspectInputs,
            disturbanceMagnitude);
    }
}
