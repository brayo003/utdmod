package com.utdmod.marl;

/** Output of a Minecraft-compatible skeleton policy (requested action before validation). */
public record MinecraftPolicyOutput(SkeletonAction requestedAction, long inferenceNanos,
                                    String diagnostic) {
    public MinecraftPolicyOutput {
        if (requestedAction == null) requestedAction = SkeletonAction.HOLD;
        if (diagnostic == null) diagnostic = "";
        if (inferenceNanos < 0) inferenceNanos = 0;
    }
}
