package com.utdmod.reference.contract;

import java.util.List;

/**
 * The curated production source dependency list consumed (or referenced for orchestration
 * parity) by the reference simulator. This is deliberately <em>not</em> the whole dirty
 * working tree: unrelated user changes must never enter the equation contract.
 *
 * <p>Every path is relative to the repository root and uses {@code /} separators.
 */
public final class ContractSources {
    private ContractSources() {}

    public static final List<String> ALL = List.of(
        // Core equation authority
        "src/main/java/com/utdmod/config/UTDConfig.java",
        "src/main/java/com/utdmod/tension/FieldDerivative.java",
        "src/main/java/com/utdmod/tension/FieldAttribution.java",
        "src/main/java/com/utdmod/tension/FieldStepContext.java",
        "src/main/java/com/utdmod/tension/SubstrateState.java",
        "src/main/java/com/utdmod/tension/ParameterSet.java",
        "src/main/java/com/utdmod/tension/CouplingMatrix.java",
        "src/main/java/com/utdmod/tension/SubstrateTransport.java",
        "src/main/java/com/utdmod/tension/SpatialStencil.java",
        "src/main/java/com/utdmod/tension/RegionalBaseline.java",
        "src/main/java/com/utdmod/tension/SubstrateObservationModel.java",
        "src/main/java/com/utdmod/coupling/EndogenousSource.java",
        "src/main/java/com/utdmod/coupling/EndogenousProvider.java",
        "src/main/java/com/utdmod/coupling/EndogenousCoupling.java",
        "src/main/java/com/utdmod/ecology/EcologicalEndogenousCoupling.java",
        "src/main/java/com/utdmod/tension/TensionThresholds.java",
        "src/main/java/com/utdmod/tension/ModalParams.java",
        "src/main/java/com/utdmod/tension/ModalState.java",
        "src/main/java/com/utdmod/tension/AspectType.java",

        // Production orchestration / input magnitudes referenced for parity
        "src/main/java/com/utdmod/tension/ChunkTensionData.java",
        "src/main/java/com/utdmod/tension/ChunkTensionManager.java",
        "src/main/java/com/utdmod/core/TensionServerTick.java",
        "src/main/java/com/utdmod/core/TensionManager.java",
        "src/main/java/com/utdmod/core/Region.java",
        "src/main/java/com/utdmod/core/RegionManager.java",
        "src/main/java/com/utdmod/field/GrassWearActuator.java",
        "src/main/java/com/utdmod/event/TensionEvents.java",
        "src/main/java/com/utdmod/research/AspectContributionTable.java",
        "src/main/java/com/utdmod/research/PerturbationType.java",
        "src/main/java/com/utdmod/research/ResearchPerturbationBridge.java",

        // Headless interpretation / replay foundation
        "src/main/java/com/utdmod/interpretation/SubstrateInterpretationEngine.java",
        "src/main/java/com/utdmod/interpretation/SubstrateSemantics.java",
        "src/main/java/com/utdmod/interpretation/DepthNormalization.java",
        "src/main/java/com/utdmod/replay/OfflineFieldReplay.java",
        "src/main/java/com/utdmod/replay/SemanticReplayEvent.java"
    );
}
