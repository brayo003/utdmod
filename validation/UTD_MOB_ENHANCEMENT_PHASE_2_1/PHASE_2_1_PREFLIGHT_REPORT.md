# UTD General Mobs — Phase 2.1 Preflight Report

**Phase:** 2.1 — Runtime Compatibility Preflight, Configuration Isolation and Test Readiness Audit
**Mode:** STRICTLY READ-ONLY (no Minecraft/server/client launched; no mods installed; no configuration changed; no Git state modified)
**Scope:** Determine whether the actual UTD runtime environment can support an isolated, controlled compatibility test with Mob AI Tweaks (MAT) 1.6.4 for Minecraft 1.20.4.
**Predecessor:** Phase 2.0 (`/home/lenovo/Git/new_world/validation/UTD_MOB_ENHANCEMENT_COMPATIBILITY_AUDIT/`) identified MAT as the more viable candidate but did not establish runtime compatibility.

---

## 1. Overall findings

1. **The actual instance runs Fabric Loader 0.18.1, not the 0.15.10 declared in UTD's project build file.**
   The prompt anticipated a possible Loader 0.15.10 in the instance. This expectation is **not** met by the evidence. The instance's on-disk Loader identity is **0.18.1**, proven by two independent artifacts:
   - `/home/lenovo/.minecraft/versions/fabric-loader-0.18.1-1.20.4/fabric-loader-0.18.1-1.20.4.json` (`"id": "fabric-loader-0.18.1-1.20.4"`, `"inheritsFrom": "1.20.4"`)
   - `/home/lenovo/.minecraft/instances/utd/.fabric/remappedJars/minecraft-1.20.4-0.18.1/` (directory name encodes the loader version Loom remapped against)
   The value `0.15.10` in `/home/lenovo/Git/new_world/gradle.properties` (line 13) is a **Gradle build dependency declaration**, not the runtime instance version. The two are distinct and must not be conflated.

2. **MAT 1.6.4's minimum Loader requirement (`>=0.15.11`) is satisfied by the instance.**
   `0.18.1 >= 0.15.11` → **runtime Loader compatibility for MAT = PASS** at the constraint level. See `RUNTIME_ARTIFACT_IDENTITY.md` §5.

3. **MobAwareness 1.0.0's minimum Loader requirement (`>=0.19.3`) is NOT satisfied by the instance.**
   `0.18.1 < 0.19.3` → **runtime Loader compatibility for MobAwareness = BLOCKED / FAIL**. This corroborates the Phase 2.0 recommendation not to adopt MobAwareness.

4. **Neither enhancement mod is installed.** The instance `mods/` directory contains only `baritone-*`, `fabric-api-0.97.3+1.20.4.jar`, and `utdmod-1.4.0-road-ecology.jar` (plus non-loadable `.bak` files). No duplicate/conflicting live versions of UTD or of either enhancement mod exist.

5. **`mob_conditioning_enabled` is NOT enabled, and cannot be enabled via any external file.** No `utd-mod-config.properties` exists anywhere in the instance; the UTD configuration is a **classpath resource embedded in the UTD JAR** read via `getResourceAsStream` (no external override is read). The **installed** JAR's bundled config does **not** contain the key at all, so `getProperty("mob_conditioning_enabled", "false")` yields `false`. The **source-tree** resource, by contrast, now carries `mob_conditioning_enabled=false`. Verdict: **NOT EXERCISED** — enabling conditioning requires a **JAR-level resource change or a rebuilt UTD JAR**, plus explicit authorization. (Also note: the installed JAR's bundled config sets `modal_enabled=true`, so the instance currently runs with the **modal substrate active**, unlike the source default.)

6. **MAT configuration isolation is PARTIAL.** The villager, line-of-sight, passive-flee, melee, skeleton and zombie feature groups are individually gated by text config keys and can be disabled. However `MoveControlMixin` and `BodyControlMixin` (and several combat/collection mixins) contain **no configuration gate** — they cannot be disabled through configuration. See `MAT_CONFIGURATION_CATALOGUE.md`.

7. **The historical fatal Loader error is stale.** `fabricloader.log` records a `ZipException: zip END header not found` for the loader jar at `2025-12-07 04:18:20`. The current loader jar was written at `2025-12-07 04:41:23` (≈23 minutes later) and **passes `unzip -t` with no errors detected** (SHA-256 `9221ab46…`, 24,445,539 bytes). The corruption has been repaired; the current artifact is intact.

---

## 2. Runtime compatibility verdict (constraint level)

| Mod | Required Fabric Loader | Actual instance | Result | Basis |
|---|---|---|---|---|
| **Mob AI Tweaks 1.6.4** | `>=0.15.11` | `0.18.1` | **PASS** (satisfied) | `fabric.mod.json` depends; instance version dir |
| **Mob Awareness 1.0.0** | `>=0.19.3` | `0.18.1` | **FAIL / BLOCKED** (not satisfied) | `fabric.mod.json` depends; instance version dir |
| **UTD (utdmod 1.4.0-road-ecology)** | `>=0.15.10` | `0.18.1` | **PASS** (satisfied) | installed JAR `fabric.mod.json` depends |

> **Important:** The requirement that a mod's declared Fabric Loader constraint be satisfied is a **static** check. It is **not** a report of observed runtime compatibility. Per the phase rules, runtime compatibility is **NOT EXERCISED** until an actual runtime test is performed.

---

## 3. Blocking issues

| ID | Blocker | Severity | Status | Impact on Phase 2.2 |
|---|---|---|---|---|
| **BLK-1** | MobAwareness 1.0.0 needs Loader `>=0.19.3`; instance has `0.18.1` | High | Confirmed | MobAwareness cannot be tested in this instance; aligns with Phase 2.0 non-adoption |
| **BLK-2** | The original instance is **not an isolated test environment** — it co-loads unrelated mods (`baritone-api-fabric-1.10.7.jar`, `baritone-standalone-fabric-1.10.4.jar`) and carries no UTD test configuration | Medium | Confirmed | A *controlled, isolated* comparison test should run in a dedicated instance; installing MAT/enabling conditioning in the original instance would modify it (prohibited this phase) |
| **BLK-3** | MAT movement-control mixins (`MoveControlMixin`, `BodyControlMixin`) are **ungated** — not disableable by configuration | Medium | Confirmed | The L2 movement-control feature group cannot be isolated via configuration alone |
| **BLK-4** | No UTD test configuration exists in the instance (`mob_conditioning_enabled` key absent from the installed JAR's bundled config → default `false`) | Low | Confirmed | A test profile must be explicitly created; the installed JAR cannot be enabled by an external file |
| **BLK-5** | The installed UTD JAR's bundled config sets `modal_enabled=true` (source default is `false`) → the instance runs with the modal substrate **active** | Medium | Confirmed | Adds an uncontrolled variable to any mob-conditioning comparison; a controlled test should pin the modal state |

---

## 4. Readiness decision

### **READY WITH ENVIRONMENT BLOCKER**

**Justification.**
- The **Loader/API constraints for MAT are satisfied** by the actual instance (`0.18.1 >= 0.15.11`), so MAT is *technically testable* on the runtime the instance actually uses. There is **no Loader-level blocker for MAT**.
- The blocker is **environmental / isolation**, not compatibility:
  1. The **original instance** is the user's live instance and is **not a clean, isolated test bed** (unrelated Baritone mods present; no UTD test configuration).
  2. A controlled, isolated comparison test (L0 vs L1 vs L2) requires **installing MAT and enabling `mob_conditioning_enabled`**, both of which would **modify the original instance** — explicitly prohibited by this read-only phase.
  3. Therefore the required next step is a **separate, dedicated test instance** populated with:
     - Minecraft **1.20.4**
     - Fabric Loader **≥ 0.15.11** (0.18.1 or newer)
     - Fabric API compatible with 1.20.4
     - the verified UTD JAR (`utdmod-1.4.0-road-ecology.jar`, SHA-256 `110283ff…`)
     - the verified MAT JAR (`mob-ai-tweaks-1.6.4-1.20.4.jar`, SHA-256 `683668a5…`)
     - **without** Baritone or other unrelated third-party mods, to keep observations attributable.

This is the "MAT appears technically testable but the current instance needs a separate compatible environment" case.

---

## 5. What was NOT done (compliance confirmation)

- No Minecraft launcher, game client, or server was launched.
- No mod was installed, copied, moved, or removed.
- The original SKLauncher instance was not modified.
- UTD source, tests, Gradle files, dependencies, and configuration were not modified.
- The MAT and MobAwareness JARs and their extracted directories were not modified (a **read-only** extraction to `/tmp/matcheck` was used for bytecode inspection; the source JARs are untouched).
- No Fabric Loader version was changed.
- No test instance was created or modified.
- No existing configuration file was changed.
- Git state was not modified (no checkout/reset/clean/stash/commit/push).
- No Phase 1, 1.1, or 2.0 evidence was regenerated.

---

## 6. Deliverable index (this phase)

| # | File | Purpose |
|---|---|---|
| 1 | `PHASE_2_1_PREFLIGHT_REPORT.md` | This report |
| 2 | `RUNTIME_ARTIFACT_IDENTITY.md` | Actual instance identity, versions, hashes, compatibility matrix |
| 3 | `MAT_CONFIGURATION_CATALOGUE.md` | Exact MAT config keys, defaults, UTD overlap, isolation |
| 4 | `UTD_INVARIANT_VERIFICATION.md` | Current-source verification of the six UTD invariants |
| 5 | `RESTRICTED_TEST_PROFILE_PROPOSAL.md` | L0 / L1 / L2 proposed profiles (not applied) |
| 6 | `PHASE_2_1_RUNTIME_TEST_PLAN.md` | Staged future runtime campaign, metrics, pass/fail |
| 7 | `INSTRUMENTATION_GAP_REPORT.md` | Observability: available / gaps |
| 8 | `EVIDENCE_INDEX.md` | Absolute-path evidence index |
| 9 | `EVIDENCE_MANIFEST.sha256` | SHA-256 of all Phase 2.1 deliverables |
