# Devin Execution Prompt — UTD Mod Defect Fixes

## Project

Minecraft 1.20.4 Fabric mod. Java 17. Gradle build.
Repo: `/home/lenovo/Git/new_world`
Branch: `main`, HEAD `71cdc8875e712b838ddfa55b88f0e2c9638e3411`
Build command: `./gradlew test`
Baseline: **226 tests, 0 failures**

---

## Your contract

Read `demo/hia/ANTIGRAVITY_BOUNDED_EXECUTION.md` in full before touching any file. That document is your complete technical specification. It contains the exact defect descriptions, the exact changes to make, the exact test class names, the exact test method names, and the exact verification commands for each defect.

This file (`DEVIN_EXECUTION_PROMPT.md`) tells you the order of work and the rules. The bounded execution document tells you what to implement.

---

## Rules — non-negotiable

1. Run `git status --short` before your first edit. Do not modify any file you did not intend to touch.
2. Do not run `git reset`, `git clean`, `git checkout --force`, force-push, or any command that discards existing files or history.
3. Do not commit or push without separate explicit owner approval.
4. Do not change Java version, Gradle version, Fabric version, or any dependency version.
5. Fix **one defect at a time** in the order below. Do not start the next defect until the current one's tests pass.
6. After every defect, run `./gradlew test` and record the total test count and failure count before proceeding.
7. Do not change a test's expected value to make it pass. If a test fails, fix the implementation, not the test.

---

## Additional fixes to fold in

When you reach the defect listed, also apply these extra corrections found during independent review:

- **Defect 4** (ExperimentLogger): fix **both** state-creation paths — `logPerturbationEvent` and `addDiagnosticChunk` both call `getOrCreateSubstrateState`. Fix both to use the read-only accessor.
- **Defect 3** (first-login movement): the spectator/creative guard at the top of `trackPlayerMovement` also initializes the cache to `[0,0,0]` before checking game mode. Fix it so all game modes initialize the cache to current coordinates on first observation.
- **Defect 5** (event magnitudes): `applyCombatPerturbation` in `ResearchPerturbationBridge.java` also constructs `SubstratePerturbation` with hardcoded `0.0` magnitude, same as the mining method. Fix both.

---

## Order of work

Fix in this exact order:

1. **Defect 1 — D-001** — Transport stability (P0)
2. **Defect 2 — D-004** — Movement suppression bypass (P1)
3. **Defect 3 — D-005** — First-login false movement event (P1)
4. **Defect 4 — D-002** — ExperimentLogger creates substrate state (P1)
5. **Defect 5 — D-006** — Event magnitude 0.0 and missing event ID (P1)
6. **Defect 6 — D-016** — Parameter cache ignores preset changes (P1)
7. **Defect 7 — D-008/D-010/D-012** — Modal system: config key, mob modifier lifecycle, inputAccum persistence (P1)

---

## Report format after each defect

```
DEFECT: D-xxx — [name]
STATUS: COMPLETE / BLOCKED
Files changed: [exact list]
Test class added: [class name and location]
./gradlew test output (last 5 lines): [paste here]
Total tests now: [number]   Failures: [number]
```

If BLOCKED, state the exact blocker and stop. Do not proceed to the next defect.

---

## When all 7 defects are done

Run `./gradlew test` one final time. Post the full last 10 lines of output. The total test count must be higher than 226 (you added new tests) and failures must be 0.

Post the final report and wait.
