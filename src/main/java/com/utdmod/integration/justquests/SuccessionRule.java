package com.utdmod.integration.justquests;

import com.utdmod.api.EcologySnapshot;
import com.utdmod.api.SnapshotAvailability;

import java.util.Optional;

/**
 * Companion-free predicate backing the {@code utdmod:succession_stage} JustQuests objective.
 *
 * <p>Succession is a chunk-local ecological property, so this rule evaluates an
 * {@link EcologySnapshot} for the player's own chunk. A snapshot that is not
 * {@link SnapshotAvailability#AVAILABLE} (uninitialized or unavailable) never matches, so a quest
 * cannot be satisfied by an absent local ecological unit.
 *
 * @param requiredStage exact succession-stage name required; empty means any stage
 * @param minStageIndex minimum succession stage ordinal
 */
public record SuccessionRule(Optional<String> requiredStage, int minStageIndex) {

    public boolean matches(EcologySnapshot ecology) {
        if (ecology == null || ecology.availability() != SnapshotAvailability.AVAILABLE) {
            return false;
        }
        if (requiredStage.isPresent()
            && !requiredStage.get().equalsIgnoreCase(ecology.stage())) {
            return false;
        }
        return ecology.stageIndex() >= minStageIndex;
    }

    /** Objective progress contribution: {@code 1} when the condition holds, otherwise {@code 0}. */
    public int amount(EcologySnapshot ecology) {
        return matches(ecology) ? 1 : 0;
    }
}
