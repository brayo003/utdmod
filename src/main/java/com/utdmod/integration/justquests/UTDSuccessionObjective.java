package com.utdmod.integration.justquests;

import com.erikedits.justquests.data.objective.QuestObjective;
import com.mojang.serialization.Codec;
import com.mojang.serialization.MapCodec;
import com.mojang.serialization.codecs.RecordCodecBuilder;
import com.utdmod.api.EcologySnapshot;

import java.util.Optional;

import net.minecraft.text.Text;

/**
 * JustQuests objective {@code utdmod:succession_stage}.
 *
 * <p>A thin DFU adapter: it decodes the quest JSON and delegates evaluation to
 * {@link SuccessionRule} so the predicate itself is testable without JustQuests on the classpath.
 *
 * <p>The objective never self-evaluates — it is only advanced when UTD calls
 * {@code QuestProgressService.advance(...)}.
 */
public record UTDSuccessionObjective(
    Optional<String> stage,
    int minStageIndex) implements QuestObjective {

    public static final String TYPE_ID = "utdmod:succession_stage";

    public static final MapCodec<UTDSuccessionObjective> MAP_CODEC = RecordCodecBuilder.mapCodec(instance ->
        instance.group(
            Codec.STRING.optionalFieldOf("stage").forGetter(UTDSuccessionObjective::stage),
            Codec.INT.optionalFieldOf("minStageIndex", 0).forGetter(UTDSuccessionObjective::minStageIndex)
        ).apply(instance, UTDSuccessionObjective::new));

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
        return "UTD succession stage";
    }

    @Override
    public Text display() {
        return Text.literal("Reach ecological succession stage '" + stage.orElse("any")
            + "' (minStageIndex=" + minStageIndex + ")");
    }

    /** Evaluates the local ecological snapshot through the companion-free rule. */
    public int amount(EcologySnapshot ecology) {
        return rule().amount(ecology);
    }

    public SuccessionRule rule() {
        return new SuccessionRule(stage, minStageIndex);
    }
}
