# Phase 6D artifact verification report

Final artifact: `build/libs/utdmod-1.4.0-road-ecology.jar`, 3,374,780 bytes, SHA-256 `2b9b2c548ac68a9762d7d468eacca4f806a5517d5d0c8156d75f2d8045ab3088`.

The JAR inventory includes the three Task D entity classes, `TaskDAgentEntity`, `TaskDServerCoordinator`, `TaskDCommands`, `TaskDAgentRenderer`, `TaskDMinecraftObjective`, `fabric.mod.json`, and all 20 frozen A1/A2 model resources, including both seed 4105 models. Embedded `utd_build_provenance.properties` reports commit `2e08466de5ba13d0ba1d7113398df327c09846dd`, branch `defect-correction-baseline`, dirty source, fingerprint `e359ac0ed917d656ab704a7353b8268027422b7e3df1891117af25d1d9b859bf`, and 507 files. The fingerprint was independently recomputed from source/resource/build inputs and matches the embedded manifest.

The final offline `./gradlew build` completed successfully after the test suite. Evidence files are `simulation_lab/marl_phase6d/results/artifact_sha256.txt`, `artifact_provenance.properties`, `artifact_jar_inventory.txt`, and `gradle_build_final.log`. The JAR was not installed and Minecraft was not launched.
