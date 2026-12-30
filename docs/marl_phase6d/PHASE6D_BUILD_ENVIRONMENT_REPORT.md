# Phase 6D build environment report

Java: OpenJDK 17.0.17. The repository wrapper pins Gradle 8.6. Initially, default wrapper cache writes failed under read-only `/home/lenovo/.gradle`; an isolated `/tmp/utd-gradle-home` was created. Its wrapper distribution was populated from the pre-existing read-only Gradle 8.6 installation. The wrapper version then succeeded without changing Gradle versions.

The restricted sandbox could not enumerate network interfaces or open Gradle’s loopback daemon socket (`Operation not permitted`). With the isolated cache, Gradle started, but Fabric Loom initially lacked Minecraft 1.20.4 and intermediary artifacts. The exact Gradle and Loom cache contents were copied from the existing global cache into `/tmp`, then the pinned build completed offline. Final command: `GRADLE_USER_HOME=/tmp/utd-gradle-home ./gradlew build --offline --no-daemon`. Result: `BUILD SUCCESSFUL`, including test/check, JAR remap, and sources remap. The exact final output is `simulation_lab/marl_phase6d/results/gradle_build_final.log`.

Gradle prints toolchain discovery warnings for nonexistent `/usr/lib/jvm/openjdk-17`, `openjdk-21`, and `openjdk-25` paths. The configured Java 17 installation is usable; build and tests passed. Gradle 9 deprecation warnings remain non-blocking. Gradle locking was not disabled.
