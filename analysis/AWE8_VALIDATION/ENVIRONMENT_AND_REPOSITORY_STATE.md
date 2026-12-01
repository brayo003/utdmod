# AWE-8 Environment and Repository State

## Initial state

- Repository: `/home/lenovo/Git/new_world`
- Branch: `main`
- HEAD: `6a997755b235f5bd84590bc8d583b8cd8560973e`
- Stash count: 2
- Initial status snapshot: `/tmp/awe8-initial-status.txt` (8,775 lines)
- Final status snapshot: `/tmp/awe8-final-status.txt`
- AWE-7 evidence: `analysis/AWE7_VALIDATION`; historical report and evidence preserved.
- AWE-8 evidence path did not exist before this work.
- Existing live campaign documentation was inspected and not changed.

## Runtime

- Minecraft project target: 1.20.4; Fabric Loader 0.15.10; Fabric API 0.92.1+1.20.4.
- Project Gradle wrapper target: 8.6; Java toolchain/runtime: 17.
- Executed runtime: OpenJDK 17.0.17, Linux 6.17.4-76061704-generic, amd64.
- CPU: Intel Core i7-6500U @ 2.50 GHz; JVM reported 4 processors.
- JVM max heap: 2,051,014,656 bytes; project Gradle configuration contains Xmx2G.
- Cached Gradle 8.6 used with `/tmp/awe8-gradle`; offline execution. No project build configuration changed.

## Status comparison limitation

Using the same `git status --short --untracked-files=all` form, the initial snapshot contains 8,775 entries and the final snapshot 8,654. Path comparison gives 171 initial-only entries and 50 final-only entries; 21 final-only entries belong to this AWE-8 evidence directory, leaving 29 unexplained final-only entries outside it. Initial asset entries for `mob-ai-tweaks-1.6.4-1.20.4` and two mod JARs are absent from final status; final status instead shows an untracked `assets/` tree including `mobawareness-1.20.4-fabric-1.0.0`. The disappeared initial asset paths include extracted JAR contents. Cause is not established. No recovery/change was attempted. This is an unresolved repository preservation anomaly and prevents asserting that the entire tree is unchanged.

One experiment log generated during validation appeared outside the evidence tree; it was moved intact into `runtime_logs/experiments/2026-11-19T19-30-41/` and included in the AWE-8 manifest. Other unexplained differences were not touched.

No Minecraft process was launched and no world was modified.
