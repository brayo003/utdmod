package com.utdmod.integration.justquests;

import com.erikedits.justquests.data.objective.QuestObjective;
import com.mojang.serialization.Codec;
import com.mojang.serialization.MapCodec;
import com.mojang.serialization.codecs.RecordCodecBuilder;
import com.utdmod.api.UTDEnvironmentApi.EnvironmentSnapshot;

import java.util.Optional;

import net.minecraft.text.Text;

/**
 * JustQuests objective {@code utdmod:discover_region}.
 *
 * <p>Completes when the player's own chunk is inside a genuine UTD region meeting the configured
 * criteria. A region is always required (unlike {@code utdmod:region_state}, whose
 * {@code requireRegion} may be disabled), so this objective cannot be satisfied by an
 * uninitialized or region-less chunk.
 *
 * <p>Duplicate rewards are prevented by the progress model itself: the objective's
 * {@link #requiredCount()} is {@code 1} and JustQuests progress is monotonic, so a completed quest
 * moves out of the active set and is never counted again. The objective never self-evaluates — it is
 * only advanced when UTD calls {@code QuestProgressService.advance(...)}.
 */
public record UTDDiscoverRegionObjective(
    Optional<String> state,
    int minAge,
    double minMaturity,
    int minChunks) implements QuestObjective {

    public static final String TYPE_ID = "utdmod:discover_region";

    public static final MapCodec<UTDDiscoverRegionObjective> MAP_CODEC = RecordCodecBuilder.mapCodec(instance ->
        instance.group(
            Codec.STRING.optionalFieldOf("state").forGetter(UTDDiscoverRegionObjective::state),
            Codec.INT.optionalFieldOf("minAge", 0).forGetter(UTDDiscoverRegionObjective::minAge),
            Codec.DOUBLE.optionalFieldOf("minMaturity", 0.0).forGetter(UTDDiscoverRegionObjective::minMaturity),
            Codec.INT.optionalFieldOf("minChunks", 0).forGetter(UTDDiscoverRegionObjective::minChunks)
        ).apply(instance, UTDDiscoverRegionObjective::new));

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
        return "UTD discover region";
    }

    @Override
    public Text display() {
        return Text.literal("Discover a region of state '" + state.orElse("any")
            + "' (minAge=" + minAge + ", minMaturity=" + minMaturity + ")");
    }

    /** Evaluates the local environment snapshot through the companion-free rule. */
    public int amount(EnvironmentSnapshot env) {
        return rule().amount(env);
    }

    public RegionStateRule rule() {
        return new RegionStateRule(state, minAge, minMaturity, minChunks, true);
    }
}
