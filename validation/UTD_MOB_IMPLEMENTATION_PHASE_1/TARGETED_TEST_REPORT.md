# Targeted Test Report (Phase 1.1 — Closure)

**Repository:** `/home/lenovo/Git/new_world`
**Phase:** UTD GENERAL MOBS — PHASE 1.1 CLOSURE AUDIT AND TARGETED REPAIRS
**Environment:** Linux, OpenJDK 17.0.17, Gradle 8.6 (wrapper), Fabric Loom 1.4.6.
**Constraints honoured:** no Minecraft launch, no server launch, no live gameplay; no reset/clean/stash/
commit/push; existing user changes preserved.
**Evidence classes:** `[SRC]` · `[TEST]` · `[INFER]` · `[RUNTIME-UNVERIFIED]`.

---

## 1. Source changes made this phase (minimal, targeted)

| # | File | Change | Issue |
|---|---|---|---|
| 1 | `src/main/java/com/utdmod/mob/MobConditioningService.java` | Removed `lovePlayer(null)`/`isInLove()` block in `applyPassive`; extracted `shouldLiftBreedingCooldown(int)` policy | 2 |
| 2 | `src/test/java/com/utdmod/mob/MobConditioningServiceTest.java` | Added 3 focused breeding-policy tests (+ imports) | 2 |
| 3 | `src/main/resources/utd-mod-config.properties` | `modal_enabled=true` → `false` (+ comment) | 4 |
| 4 | `docs/release/CONFIGURATION.md` | `modal_enabled` `Default in file` `true` → `false` (+ note) | 4 |

Issues 1 and 3 required **no** source change (audit-only; no defect found).

`git` state was not modified: working tree left as-is, no commit/stash/reset. Branch `main`,
HEAD `6a997755b235f5bd84590bc8d583b8cd8560973e`. `[SRC]`

---

## 2. Focused automated tests `[TEST]`

Command:

```
./gradlew test --tests "com.utdmod.mob.*" --tests "com.utdmod.tension.ModalConfigTest" --console=plain
```

Result: **BUILD SUCCESSFUL** (exit code 0) in ~16 s.

- `:compileJava` compiled the modified `MobConditioningService`.
- `:compileTestJava` compiled the new tests.
- `:test` passed (no failures).

New tests (all green) — `MobConditioningServiceTest`:

| Test | Asserts |
|---|---|
| `breedingPolicy_liftsOnlyAnActivePostBreedCooldown` | `6000 → true`, `1 → true` (only a positive cooldown is lifted) |
| `breedingPolicy_leavesReadyAdultsAndBabiesUntouched` | `0 → false`, `-24000 → false`, `-1 → false` (ready adults/babies untouched) |
| `breedingPolicy_isIdempotentAcrossRepeatedEvaluation` | after a lift `0 → false` (no repeated manipulation) |

Modal-config contract re-verified (unchanged, still green): `ModalConfigTest` (incl.
`MA1_defaultModalEnabledIsFalse`).

---

## 3. Full build `[TEST]`

Command:

```
./gradlew build --console=plain
```

Result: **BUILD SUCCESSFUL** (exit code 0) in ~25 s.

```
> Task :compileJava UP-TO-DATE
> Task :jar
> Task :sourcesJar
> Task :test
> Task :remapJar
> Task :remapSourcesJar
> Task :test
> Task :assemble
> Task :check
> Task :build
```

Test-result aggregate (parsed from `build/test-results/test/*.xml`):

```
suites=127  tests=979  failures=0  errors=0  skipped=0
```

(Phase 1 recorded 976 tests; this phase adds 3 focused breeding tests → 979. No regressions.)

---

## 4. What these tests do and do not prove

**Do prove `[TEST]`:** the code compiles; the breeding policy contract (cooldown-lift only, never touch a
ready adult or baby, idempotent) holds; the modal-default contract test still passes; the entire existing
suite still passes with the changes.

**Do NOT prove `[RUNTIME-UNVERIFIED]` (by design — no server launch):**
- that `setBreedingAge(0)` on a live `AnimalEntity` produces the intended in-world effect;
- the absolute absence of `lovePlayer` particles in a live session (established by **source** removal, not
  by runtime observation);
- that `modalEnabled` is `false` in a live boot (established by source/config inspection, not by the boot
  log `[UTD] modalEnabled = ...`);
- performance/MSPT effects.

Breeding application remains a `CLASS D` (runtime-required) behaviour, exactly as recorded in
`KNOWN_LIMITATIONS.md`.

---

## 5. Commands executed (reproducibility)

```
./gradlew test --tests "com.utdmod.mob.*" --tests "com.utdmod.tension.ModalConfigTest" --console=plain
./gradlew build --console=plain
python3 -c "…parse build/test-results/test/*.xml…"   # counts: 127 suites / 979 tests / 0 failures
```

Logs: `/tmp/utd_phase11_focused_tests.log`, `/tmp/utd_phase11_full_build.log` (transient).

---

## 6. Conclusion

| Check | Result |
|---|---|
| Focused tests | **PASS** |
| Full build | **PASS** (979 tests, 0 failures, 0 errors) |
| Source changes minimal & targeted | **PASS** |
| No unrelated refactoring | **PASS** |
| Git state preserved | **PASS** (no commit/reset/stash/clean/push) |
| Runtime gameplay verification | **NOT EXERCISED** (prohibited this phase) |

**Verdict: PASS** (automated); runtime behaviour remains `[RUNTIME-UNVERIFIED]`.
