package com.utdmod.integration.justquests;

import com.erikedits.justquests.data.objective.QuestObjective;
import com.mojang.serialization.Codec;
import com.mojang.serialization.MapCodec;
import com.mojang.serialization.codecs.RecordCodecBuilder;
import com.utdmod.api.UTDEnvironmentApi.EnvironmentSnapshot;

import java.util.Optional;

import net.minecraft.text.Text;

/**
 * JustQuests objective {@code utdmod:region_state}.
 *
 * <p>A thin DFU adapter: it decodes the quest JSON and delegates evaluation to {@link RegionStateRule}
 * so the predicate itself is testable without JustQuests on the classpath. The objective never
 * self-evaluates — it is only advanced when UTD calls {@code QuestProgressService.advance(...)}.
 */
public record UTDRegionStateObjective(
    Optional<String> state,
    int minAge,
    double minMaturity,
    int minChunks,
    boolean requireRegion) implements QuestObjective {

    public static final String TYPE_ID = "utdmod:region_state";

    public static final MapCodec<UTDRegionStateObjective> MAP_CODEC = RecordCodecBuilder.mapCodec(instance ->
        instance.group(
            Codec.STRING.optionalFieldOf("state").forGetter(UTDRegionStateObjective::state),
            Codec.INT.optionalFieldOf("minAge", 0).forGetter(UTDRegionStateObjective::minAge),
            Codec.DOUBLE.optionalFieldOf("minMaturity", 0.0).forGetter(UTDRegionStateObjective::minMaturity),
            Codec.INT.optionalFieldOf("minChunks", 0).forGetter(UTDRegionStateObjective::minChunks),
            Codec.BOOL.optionalFieldOf("requireRegion", true).forGetter(UTDRegionStateObjective::requireRegion)
        ).apply(instance, UTDRegionStateObjective::new));

    @Override
    public String typeId() {
        return TYPE_ID;
    }

    @Override
    public int requiredCount() {
        return 1;
    }

    @Override
    public String displayName() {
        return "UTD region state";
    }

    @Override
    public Text display() {
        return Text.literal("Reach a region of state '"
            + state.orElse("any") + "' (minAge=" + minAge + ", minMaturity=" + minMaturity + ")");
    }

    /** Evaluates the local environment snapshot through the companion-free rule. */
    public int amount(EnvironmentSnapshot env) {
        return rule().amount(env);
    }

    public RegionStateRule rule() {
        return new RegionStateRule(state, minAge, minMaturity, minChunks, requireRegion);
    }
}
