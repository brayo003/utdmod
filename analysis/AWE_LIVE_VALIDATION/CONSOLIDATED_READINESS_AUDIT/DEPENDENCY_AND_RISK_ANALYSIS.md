# DEPENDENCY_AND_RISK_ANALYSIS.md
## UTD Consolidated Readiness Audit — Dependency and Risk Analysis

**Audit date:** 2026-12-17  
**Branch:** `defect-correction-baseline` @ `316fbff`, working tree

---

## 1. Work-item dependency graph

The following items are drawn from `CORRECTION_BACKLOG.md`. Arrows indicate "must precede."

```
[D1 JAR commit + build] ──────────────────────────────────────────┐
                                                                    ▼
                                                          [C-03 S3-G re-run]
                                                          [C-01 S3-B re-run]
                                                          [C-02 S3-C re-run]
                                                               (all 3 require D1 JAR)

[C-04 fresh world] ───────────────────────────────────────────────► (C-01, C-02, C-03)

[B-01 mob conditioning config] ────────────────────────────────────► [mob live validation
                                                                       (S5-E/F, future)]

[D-01..D-05 new tests] ─────── no dependencies ──────────────────── can run in parallel

[B-02 scheduler telemetry hook] ──────────────────────────────────► [D-05 (optional)]
                                                                    [E-01 endurance setup]

[E-01 acceptance criteria] ───────────────────────────────────────► [E-01 endurance run]
[E-02 profiling] ─────────────────────── no dependencies
```

**Critical path to S3-G PASS:**
1. Commit working tree (A+B+D1 changes).
2. Build release candidate JAR and record SHA-256.
3. Deploy to dedicated server and client; verify hash.
4. Run C-03 (S3-G live 5,000-tick replay) against that JAR.
5. If zero toggling confirmed: S3-G PASS.

**Critical path to S3-B/S3-C PASS:**
1. Same JAR as above.
2. Fresh world (C-04).
3. Run C-01 (S3-B re-run) with direct mineat to SEVERELY_DEGRADED.
4. Run C-02 (S3-C re-run) with stone mining + direct forestry.

The test-gap items (D-01 through D-05) are independent of the live campaign and of each other. They can be written and merged before or after the live run.

---

## 2. Conflict analysis between corrections

| Pair | Potential conflict | Assessment |
|------|-------------------|------------|
| D1 guard × DIRT_PATH protection | Both guard `restoreGroundToGrass` | No conflict: `isRecoverableGround` checks `DIRT_PATH` first; `isRestorationAllowed` adds the durable-wear gate second. Guards are orthogonal. |
| D1 guard × cover placement actuator | Cover placement calls a different code path (`EcologicalVegetationActuator`); does not go through `restoreGroundToGrass` | No conflict. |
| B-01 (mob conditioning enable) × any succession/terrain code | Mob conditioning runs in `MobConditioningService` which is entirely separate from `SuccessionModel`, `TerrainMutationSafety`, and `RegionEcologyManager` | No conflict. |
| B-02 (telemetry hook) × substrate integration | Telemetry is gated and orthogonal; disabling performs no allocation. No field evolution or actuator decisions are changed. | No conflict. |
| C-01 through C-04 (protocol changes) × production source | Protocol changes are run-time procedure, not source code. No conflict with any source file. | No conflict. |
| D-01 through D-05 (new tests) × existing test suite | New tests are additive (new test files). Existing test classes are not modified. | No conflict possible. |
| E-01 (endurance criteria) × current 1,672 tests | Entirely new scenario; no interaction with existing test targets. | No conflict. |

**Conclusion:** No pair of corrections listed in `CORRECTION_BACKLOG.md` conflicts. All items may proceed in parallel except where sequencing is required by the dependency graph above.

---

## 3. Risk register

### R-01: D1 live validation failure — HIGH PRIORITY RISK

**Risk:** The D1 JAR passes all 1,672 headless tests but fails the live 5,000-tick S3-G criterion (toggling re-appears in a world scenario not covered by the unit tests).

**Likelihood:** Low. The guard operates at a single call site (`restoreGroundToGrass`), is backed by a persistent `durableWear` value that survives reload, and 8 unit tests cover the edge cases. The remaining uncertainty is whether the live server's exact timing (cell resolution at real world coordinates, natural wear generation from genuine movement) replicates the conditions the unit tests model with fake ledgers.

**Impact:** High — S3-G would remain FAIL; the entire campaign acceptance is blocked.

**Mitigation:**
- Before deploying, verify that at least one live movement pass in a fresh world generates a non-zero `durableWear` value visible via `chunkinfo` (Step 1 of the D1 live protocol).
- If the durable-wear cell does not appear within 200 movement ticks, halt and investigate whether the spatial ledger is loading correctly from the new JAR.
- Keep the pre-D1 JAR (`.bak-*`) intact so rollback is a file copy.

**Fallback:** If the guard fires but `durableWear` accumulates too slowly to protect the ecological recovery window (i.e., wear has decayed to zero before recovery fires), the protocol's Step 4 (expiry check) would reveal this. The fix would be a parameter adjustment to `WEAR_DECAY_HALF_LIFE` or the `WEAR_PRUNE_EPSILON`, which is a configuration change, not a source change.

---

### R-02: Disturbance delivery still insufficient for S3-B/S3-C PASS

**Risk:** Even with direct `utdserver mineat` commands, the disturbance amount or timing is insufficient to drive the region to SEVERELY_DEGRADED, so COARSE_DIRT/GRAVEL surface treatment is never triggered.

**Likelihood:** Low. The succession model is calibrated: at 0.14 trees/s the design reaches FRACTURED in ~214 s. With `utdserver mineat` delivering confirmed block counts, 50 blocks per 100 ticks at the design rate is well within calibration. The key failure mode in the Dec 17 run was Baritone delivering 0–5 blocks instead of 100.

**Impact:** Medium — S3-B/S3-C remain FAIL; surface-treatment features remain unconfirmed live. These are not production-code defects but campaign completeness gaps.

**Mitigation:**
- Monitor `localDisturbance` via `chunkinfo` after each `mineat` batch; if below threshold after 200 ticks, issue another batch.
- Pre-calculate minimum block count: `SEVERELY_DEGRADED` requires `degradationProgress ≥ 3.0`; with FORESTRY weight 1.0, that is ~3.0 impulse-event equivalents. Each `mineat` block delivers one FORESTRY impulse event (weight 1.0, block value 1.0). So 20–30 directed log breaks should be sufficient. Commit to 100 to have a comfortable margin.

---

### R-03: Fresh-world substrate contamination

**Risk:** Reuse of the Dec 17 live world for the correction-batch campaign carries substrate state from prior runs, invalidating control-chunk comparisons.

**Likelihood:** Certain if the Dec 17 world is reused (C-04 addresses this).

**Impact:** High — control comparisons would be invalid; acceptance criteria that depend on control-chunk state could not be evaluated.

**Mitigation:** C-04 requires a fresh world for each scenario re-run. This is a protocol requirement, not a source change. Record the seed and world name in the run record before launch.

---

### R-04: Mob conditioning introduces regression

**Risk:** Enabling `mob_conditioning_enabled=true` (B-01) changes runtime behavior in ways that interfere with other concurrently running actuators in the S3-G window.

**Likelihood:** Low. `MobConditioningService` runs only during the entity-spawn event, which does not overlap with the terrain mutation path (`TerrainMutationSafety`) or succession path (`RegionEcologyManager`). The 766 mob-conditioning tests cover all band boundaries.

**Impact:** Low. If a regression appears, the mob-conditioning enable can be reverted for the S3-G run and mob conditioning tested in a separate, isolated scenario.

**Mitigation:** Enable mob conditioning only for the mob-conditioning scenarios (S5-E/F), not for S3-G terrain validation. Keep the mob feature isolated to its own scenario.

---

### R-05: JAR hash mismatch between server and client

**Risk:** Server and client receive different JARs during the validation run, so server-side behavior and client-side visualization diverge.

**Likelihood:** Low but non-zero based on the Dec 17 run record (hash verification step was recorded after deploy, not after both copies).

**Impact:** Medium — telemetry is server-authoritative and unaffected, but client HUD may display stale state. Mutations are server-side so this would not invalidate the primary acceptance criteria.

**Mitigation:** Before every live run, record `sha256sum` of both server mod path and client mod path and confirm they match the approved candidate hash. Document in the run record.

---

### R-06: Test gap items discovered to be real defects

**Risk:** Writing D-01 through D-05 (multi-region persistence, split/merge bus, dimension isolation, pending-restart delivery, scheduler metrics) reveals an actual defect rather than just a coverage gap.

**Likelihood:** Low for D-01, D-04, D-05 (the code paths are straightforward). Moderate for D-02 (split/merge cache migration) and D-03 (dimension isolation, never exercised).

**Impact:** Medium — if a defect is found, it must be fixed before the release candidate is frozen, adding one more source change and regression test cycle.

**Mitigation:** Prioritize D-02 and D-03 since they have the highest likelihood of surfacing a real issue. Implement them before freezing the release candidate, not after.

---

## 4. Combined impact table

| Work item | Priority for release | Risk if deferred | Dependency on other items |
|-----------|---------------------|------------------|--------------------------|
| Commit working tree + D1 JAR | BLOCKER | S3-G permanently FAIL | None |
| C-03 S3-G live re-run | BLOCKER | Campaign FAIL | D1 JAR deployed, C-04 |
| C-01 S3-B live re-run | HIGH | S3-B FAIL; surface treatment unconfirmed | D1 JAR, C-04 |
| C-02 S3-C live re-run | HIGH | S3-C FAIL; surface distinction unconfirmed | D1 JAR, C-04 |
| B-01 mob conditioning config | MEDIUM | Mob features unvalidated | None |
| D-02 split/merge test | MEDIUM | Potential latent defect undiscovered | None |
| D-03 dimension isolation test | MEDIUM | Potential latent defect undiscovered | None |
| D-01 multi-region persistence | LOW | Test coverage gap only | None |
| D-04 bus pending restart test | LOW | Test coverage gap only | None |
| D-05 scheduler metrics test | LOW | Observability gap only | B-02 optional |
| B-02 scheduler telemetry hook | LOW | Observability gap only | None |
| E-01 endurance criteria + run | MEDIUM (pre-production) | Unknown long-duration behavior | None |
| E-02 O(N) profiling | LOW | Latent scale risk | None |
