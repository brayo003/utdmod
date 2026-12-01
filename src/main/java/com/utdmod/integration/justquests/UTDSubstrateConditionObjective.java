package com.utdmod.integration.justquests;

import com.erikedits.justquests.data.objective.QuestObjective;
import com.mojang.serialization.Codec;
import com.mojang.serialization.MapCodec;
import com.mojang.serialization.codecs.RecordCodecBuilder;
import com.utdmod.api.UTDEnvironmentApi.EnvironmentSnapshot;

import net.minecraft.text.Text;

/**
 * JustQuests objective {@code utdmod:substrate_condition}.
 *
 * <p>A thin DFU adapter: it decodes the quest JSON and delegates evaluation to
 * {@link SubstrateRule} so the predicate itself is testable without JustQuests on the classpath.
 * Every field is a guaranteed minimum; exact floating-point equality is never required.
 *
 * <p>The objective never self-evaluates — it is only advanced when UTD calls
 * {@code QuestProgressService.advance(...)}.
 */
public record UTDSubstrateConditionObjective(
    double minLocalTension,
    double minActivation,
    double minMemory,
    double minFieldDepth,
    double minStructuralResistance) implements QuestObjective {

    public static final String TYPE_ID = "utdmod:substrate_condition";

    public static final MapCodec<UTDSubstrateConditionObjective> MAP_CODEC = RecordCodecBuilder.mapCodec(instance ->
        instance.group(
            Codec.DOUBLE.optionalFieldOf("minLocalTension", 0.0).forGetter(UTDSubstrateConditionObjective::minLocalTension),
            Codec.DOUBLE.optionalFieldOf("minActivation", 0.0).forGetter(UTDSubstrateConditionObjective::minActivation),
            Codec.DOUBLE.optionalFieldOf("minMemory", 0.0).forGetter(UTDSubstrateConditionObjective::minMemory),
            Codec.DOUBLE.optionalFieldOf("minFieldDepth", 0.0).forGetter(UTDSubstrateConditionObjective::minFieldDepth),
            Codec.DOUBLE.optionalFieldOf("minStructuralResistance", 0.0)
                .forGetter(UTDSubstrateConditionObjective::minStructuralResistance)
        ).apply(instance, UTDSubstrateConditionObjective::new));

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
        return "UTD substrate condition";
    }

    @Override
    public Text display() {
        return Text.literal("Local substrate meets thresholds (tension=" + minLocalTension
            + ", activation=" + minActivation + ", memory=" + minMemory
            + ", fieldDepth=" + minFieldDepth + ", resistance=" + minStructuralResistance + ")");
    }

    /** Evaluates the local environment snapshot through the companion-free rule. */
    public int amount(EnvironmentSnapshot env) {
        return rule().amount(env);
    }

    public SubstrateRule rule() {
        return new SubstrateRule(
            minLocalTension, minActivation, minMemory, minFieldDepth, minStructuralResistance);
    }
}
