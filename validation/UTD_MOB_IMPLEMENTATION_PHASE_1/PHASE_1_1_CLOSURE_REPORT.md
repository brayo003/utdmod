# UTD GENERAL MOBS — PHASE 1.1 CLOSURE REPORT

**Repository:** `/home/lenovo/Git/new_world`
**Phase:** UTD GENERAL MOBS — PHASE 1.1 CLOSURE AUDIT AND TARGETED REPAIRS
**Evidence directory:** `/home/lenovo/Git/new_world/validation/UTD_MOB_IMPLEMENTATION_PHASE_1/`
**Baseline commit:** `6a997755b235f5bd84590bc8d583b8cd8560973e` (branch `main`)
**Environment:** Linux, OpenJDK 17.0.17, Gradle 8.6 (wrapper), Fabric Loom 1.4.6. No Minecraft/server launch.

**Evidence classes:** `[SRC]` verified in source · `[TEST]` automated test result · `[INFER]` inference ·
`[RUNTIME-UNVERIFIED]` runtime claim not exercised this phase.

---

## 1. Objective

Close four outstanding issues in the completed General Mobs (Phase 1) implementation **before** live
validation:

1. Villager ownership (`VillageActuator` vs `MobConditioningService`).
2. Breeding semantics (`setBreedingAge(0)`, `lovePlayer(null)`).
3. Environmental causality (every `MobConditioningEngine` channel → producer).
4. Modal configuration reconciliation (`modal_enabled`).

---

## 2. Verdict summary

| # | Issue | Verdict | Source change required? |
|---|---|---|---|
| 1 | Villager ownership | **PASS** | No (delegation verified sound) |
| 2 | Breeding semantics | **PASS** | Yes (removed `lovePlayer(null)`; kept bounded cooldown lift) |
| 3 | Environmental causality | **PASS** | No (audit-only) |
| 4 | Modal configuration | **PASS** | Yes (shipped file + doc aligned to code) |

**Overall: PASS.** All four issues are closed at the source/automated level. Live behavioural effects
remain `[RUNTIME-UNVERIFIED]` (server launch prohibited this phase) and are carried forward as the only
open items, unchanged from Phase 1's `KNOWN_LIMITATIONS.md`.

---

## 3. Per-issue closure

### Issue 1 — Villager ownership → **PASS**

**Verified source facts `[SRC]`:**
- `VillageActuator` (id `"village"`) is the **sole** owner of villager conditioning; it is registered in
  `FieldActuatorRegistry.initialize()` and executes per interpreted chunk.
- `MobConditioningService.conditionChunk` explicitly **skips** `SpeciesConditioning.Group.VILLAGER` before
  any read or write.
- No villager field is written by two systems in the same pass → no duplication, no conflict, no missing
  behaviour.
- The General Mobs engine's villager ladder (`evaluateVillager`, villager band set) is **latent parity
  code** — unreachable in production because of the skip; exercised only by unit tests.

**Inference `[INFER]`:** delegation preserves the single-writer invariant and satisfies the General Mobs
architecture (villager is an approved *species descriptor*, conditioned via the dedicated actuator).

**Decision:** No ownership change made — no source evidence of a real defect (task: *"Change ownership only
if source evidence demonstrates a real defect."*).

Full detail: [VILLAGER_OWNERSHIP_AUDIT.md](file:///home/lenovo/Git/new_world/validation/UTD_MOB_IMPLEMENTATION_PHASE_1/VILLAGER_OWNERSHIP_AUDIT.md).

---

### Issue 2 — Breeding semantics → **PASS**

**Authoritative Minecraft 1.20.4 semantics `[SRC]`** (decompiled `AnimalEntity`, `PassiveEntity`):
- `setBreedingAge(0)` = *clear/lift breeding state* (adult, no post-breed cooldown). Does **not** begin
  breeding and does **not** bypass the food gate.
- `lovePlayer(null)` = *force/refresh love state* (`loveTicks = 600`), fires `ADD_BREEDING_PARTICLES`, and
  **bypasses the vanilla food-gate** as a sustaining mechanism.

**Defect found and corrected `[SRC]`:** the shipped `applyPassive` called `lovePlayer(null)` when
`isInLove()`, which — because it runs every 5 ticks — refreshed the 600-tick love countdown indefinitely
(love effectively permanent), re-fired 7 heart particles per pass, and removed the food cost from breeding.
Correction:
- **Removed** the `lovePlayer(null)`/`isInLove()` block.
- **Retained** the bounded, idempotent `setBreedingAge(0)` cooldown lift, now guarded by a pure policy
  method `shouldLiftBreedingCooldown(int)` (`breedingAge > 0` only) — a baby (negative) or ready adult
  (zero) is untouched.

**Tests added `[TEST]`:** 3 focused tests pin the policy contract (lift only an active positive cooldown;
leave ready adults/babies untouched; idempotent across repeated evaluation).

**Reason for the gameplay change (documented per constraint):** the removed call forced/refreshed love and
bypassed the vanilla food gate; the retained call restores only the intended bounded cooldown lift.

**Remaining `[RUNTIME-UNVERIFIED]`:** the in-world effect of `setBreedingAge` on a live `AnimalEntity`
(no server launch).

Full detail: [BREEDING_SEMANTICS_AUDIT.md](file:///home/lenovo/Git/new_world/validation/UTD_MOB_IMPLEMENTATION_PHASE_1/BREEDING_SEMANTICS_AUDIT.md).

---

### Issue 3 — Environmental causality → **PASS**

**Verified source facts `[SRC]`:**
- All eight `SubstrateSemantics` channels consumed by `MobConditioningEngine` (`ecologicalStress`,
  `environmentalStability`, `migrationPressure`, `corridorStrength`, `territorialPressure`,
  `conflictTendency`, `prosperityPotential`, `explorationTendency`) trace to a **single producer**:
  `SubstrateInterpretationEngine.computeSemantics`. The intent channel (`inferIntent`) and the modal channel
  (`ModalInterpretationEngine.compute` via `InterpretationService`) share producer/frequency/scope.
- Producer is **registered and reachable** (`"mob_behavior"` actuator), running every **5 server ticks**,
  per chunk (with a 3×3/axial neighbourhood for gradient/density/corridor). Not persisted — recomputed each
  pass. Application gated by `mob_conditioning_enabled` (default `false`).
- **Succession registrations are now active** (`UTDMod` L100-101 call `TensionSpawnEcology.register()` and
  `RegionEcologyManager.register()`; previously commented out). The succession tick now executes every 4
  ticks.
- **But succession does NOT write to the substrate/semantic layer** — a grep over `com/utdmod/ecology`
  finds only reads (`RegionalSubstrateState`) and terrain/vegetation/visual writes. It therefore has **no
  path** to `MobConditioningEngine`; any influence on mobs is **INDIRECT/HABITAT** only (vanilla AI reacting
  to changed blocks).

**Inference `[INFER]`:** consistent with the Mob Architecture Audit's own classification ("no mob-facing
API" for succession).

**Explicit non-claim:** **no** assertion is made that ecological degradation or recovery drives mob
behaviour — the complete execution path does not exist in source.

Full detail: [ENVIRONMENTAL_CAUSALITY_MAP.md](file:///home/lenovo/Git/new_world/validation/UTD_MOB_IMPLEMENTATION_PHASE_1/ENVIRONMENTAL_CAUSALITY_MAP.md).

---

### Issue 4 — Modal configuration reconciliation → **PASS**

**Contradiction (as found):** compiled default `UTDConfig.modalEnabled = false` and missing-key fallback
`"false"` — **but** the shipped `utd-mod-config.properties` set `modal_enabled=true`, which
`loadConfig()` reads at boot, so the effective runtime value was `true`, contradicting the "modal inactive
by default" contract the mob audit depends on.

**Intended default `[SRC]` + `[INFER]`:** **OFF (`false`)** — supported by the compiled default, a dedicated
regression test (`ModalConfigTest.MA1_defaultModalEnabledIsFalse`), production guidance
(`docs/CONTROLLED_EXPERIMENT_DESIGN.md` P6), and the audit contract. The `true` value was a
validation-session leftover.

**Reconciliation applied:**
| Surface | Before | After |
|---|---|---|
| `UTDConfig.java` compiled default | `false` | `false` (unchanged) |
| `UTDMod.loadConfig()` missing-key default | `"false"` | `"false"` (unchanged) |
| `src/main/resources/utd-mod-config.properties` | `true` | **`false`** (+ comment) |
| `docs/release/CONFIGURATION.md` | `true` | **`false`** (+ note) |

No scientific coefficient or gameplay tuning parameter was changed — only the modal feature default was made
self-consistent. Historical point-in-time docs recording the old `true` were left unchanged (they describe
past sessions, not the shipping default).

Full detail: [MODAL_CONFIGURATION_RECONCILIATION.md](file:///home/lenovo/Git/new_world/validation/UTD_MOB_IMPLEMENTATION_PHASE_1/MODAL_CONFIGURATION_RECONCILIATION.md).

---

## 4. Evidence separation

### 4.1 Verified source facts `[SRC]`
- Villager: `VillageActuator` sole owner; `MobConditioningService` skips VILLAGER.
- Breeding: exact 1.20.4 `setBreedingAge`/`lovePlayer` semantics from decompiled sources; the shipped
  `lovePlayer(null)` defect; its removal; the retained bounded cooldown lift.
- Causality: single producer `computeSemantics`; 5-tick cadence; per-chunk scope; not persisted; succession
  registered but no write-back to the substrate/semantic path.
- Modal: compiled default `false`; shipped file `true`→`false`; doc `true`→`false`.

### 4.2 Automated test results `[TEST]`
- Focused: `./gradlew test --tests "com.utdmod.mob.*" --tests "com.utdmod.tension.ModalConfigTest"` →
  **BUILD SUCCESSFUL**; the 3 new breeding-policy tests and `ModalConfigTest` pass.
- Full: `./gradlew build` → **BUILD SUCCESSFUL**; aggregate `suites=127 tests=979 failures=0 errors=0
  skipped=0` (Phase 1: 976; +3 new).

### 4.3 Inference `[INFER]`
- Delegation satisfies the architecture.
- Succession influence on mobs is habitat-only (INDIRECT), never a conditioning channel.
- The pre-fix shipped `modal_enabled=true` was a validation-session artifact.

### 4.4 Runtime-unverified claims `[RUNTIME-UNVERIFIED]`
- In-world effect of `setBreedingAge`/absence of love particles on a live `AnimalEntity`.
- Actual effective `modalEnabled` in a live boot (established by source/config inspection, not the boot log).
- Any mob observable-behaviour change, and all MSPT/TPS/tick-time behaviour.

---

## 5. Source changes (minimal, targeted)

| # | File | Change | Issue |
|---|---|---|---|
| 1 | `src/main/java/com/utdmod/mob/MobConditioningService.java` | Removed `lovePlayer(null)`/`isInLove()`; extracted `shouldLiftBreedingCooldown(int)` | 2 |
| 2 | `src/test/java/com/utdmod/mob/MobConditioningServiceTest.java` | Added 3 focused breeding-policy tests | 2 |
| 3 | `src/main/resources/utd-mod-config.properties` | `modal_enabled=true` → `false` (+ comment) | 4 |
| 4 | `docs/release/CONFIGURATION.md` | `modal_enabled` default `true` → `false` (+ note) | 4 |

Issues 1 and 3 required **no** source change (no defect found).

---

## 6. Constraints honoured

| Constraint | Status |
|---|---|
| No Minecraft launch / server launch / live gameplay | **Honoured** — none performed. |
| No unrelated refactoring | **Honoured** — only the two targeted repairs + tests + doc. |
| Preserve existing user changes and Git state | **Honoured** — working tree untouched by git ops; many pre-existing staged/unstaged changes left as-is. |
| No reset / clean / stash / commit / push | **Honoured** — none run. HEAD still `6a997755…`, branch `main`. |
| Document scientific/gameplay parameter changes | **Honoured** — the only gameplay-affecting change (breeding love-state removal) is documented with reason; no coefficients changed. |
| Run focused tests + full build where source changed | **Honoured** — both green (see §4.2). |

---

## 7. Deliverables

| Deliverable | Status |
|---|---|
| `PHASE_1_1_CLOSURE_REPORT.md` | this file |
| `VILLAGER_OWNERSHIP_AUDIT.md` | written — PASS |
| `BREEDING_SEMANTICS_AUDIT.md` | written — PASS |
| `ENVIRONMENTAL_CAUSALITY_MAP.md` | written — PASS |
| `MODAL_CONFIGURATION_RECONCILIATION.md` | written — PASS |
| `TARGETED_TEST_REPORT.md` | written — PASS |
| `EVIDENCE_MANIFEST.sha256` | written — hashes of the evidence package |

---

## 8. Overall verdict

**PASS.** The four issues named in the task are closed:

- **Issue 1 (villager ownership):** PASS — single owner confirmed, delegation sound, no change.
- **Issue 2 (breeding semantics):** PASS — unintended `lovePlayer(null)` manipulation removed, bounded
  cooldown lift retained and unit-tested, live effect `[RUNTIME-UNVERIFIED]`.
- **Issue 3 (environmental causality):** PASS — all channels trace to a registered, reachable producer;
  succession active but not mob-driving; no degradation/recovery→mob claim made.
- **Issue 4 (modal configuration):** PASS — intended default OFF, source/shipped-file/doc now consistent.

Remaining open items are exclusively `[RUNTIME-UNVERIFIED]` and require live validation, which is out of
scope for this phase. No scope was expanded beyond the four issues.

**Closure state: ready for live validation.**
