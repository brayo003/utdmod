# Phase 10 source inventory

Source additions under `src/main/java/com/utdmod/marl/phase10/`:

- `Phase10ObservationContract`, `Phase10Observation`, `Phase10ObservationAdapter`, `Phase10ObservationConfig`, `Phase10ObservationException`: 91-D versioned contract and published Phase 9 adapter reuse.
- `Phase10PolicyModel`, `Phase10PolicyCompatibilityReport`, `Phase10MlpSkeletonPolicy`, `Phase10SkeletonPolicy`, `Phase10Inference`, `Phase10InferenceResult`, `Phase10PolicyOutput`, `Phase10ModelException`: separate checkpoint and learned inference.
- `Phase10StageScheduler`, `Phase10StageRegistry`: public stage eligibility and publication evidence gate; live lifecycle integration remains incomplete as detailed in the audit.
- `Phase10Telemetry`, `Phase10ExecutionTracker`: separate phase telemetry and repeated sample/deadline state.
- `package-info.java`: package documentation.

Production wiring changes are in `MarlSkeletonConfig`, `MarlSkeletonController`, `MarlSkeletonService`, and `UTDMod`. `Phase9ExecutionTracker` and its test changed only for the audited grace-period and current navigation-failure lifecycle repair. `build.gradle` adds the headless Phase 10 classpath task.

Headless bridge and simulator sources are test-only: `Phase10BridgeCli`, `Phase10Environment`, `Phase10ContractTest`. They do not claim live physical execution.

Files are left uncommitted. The repository state and full source list are available with `git status --short --branch` and `rg --files src/main/java/com/utdmod/marl/phase10 src/test/java/com/utdmod/marl/phase10`.
