# Architecture Change Report

Evidence classes: **[SRC]** verified in source · **[TEST]** automated test result · **[INFER]** architectural inference · **[RUNTIME-UNVERIFIED]** unproven runtime assumption.

---

## 1. Baseline (recorded before editing — Section 12)

| Item | Value |
|---|---|
| Branch | `main` |
| HEAD | `6a997755b235f5bd84590bc8d583b8cd8560973e` |
| Staged changes | 10 |
| Unstaged changes | 180 |
| Untracked files | 3077 |
| Remote | `github.com/brayo003/utdmod` |

No `reset`, `clean`, `stash`, `rm`, commit or push was performed. All pre-existing staged/unstaged/untracked work was preserved. **[SRC]** (re-read at the end of the phase; counts identical to the start.)

---

## 2. Audit vs current source — discrepancies recorded before implementation (Section 1)

The audit `UTD_MOB_ARCHITECTURE_AUDIT` (manifest re-verified this phase: `sha256sum -c` → **11 `/ OK`, exit 0**) was treated as a guide, not as permission to assume its findings still hold. Each item below was re-checked against live source.

| # | Audit statement | Current source | Disposition |
|---|---|---|---|
| D1 | `TensionMobHooks.register()` is commented out at `UTDMod.java:61` (audit §C.1). | Still commented out; line number has drifted (now `UTDMod.java:63`). | **Consistent** — `TensionMobHooks` remains INACTIVE. No change made (out of scope). |
| D2 | `MobBehaviorActuator` conditions unconditionally, clears/injects targets, rewrites navigation every pass without hysteresis, never removes modifiers (audit §A.4/§6). | Confirmed in the pre-change source. | **Repaired** — rewritten as a thin adapter over the new bounded layer (see §3). |
| D3 | Mob layer uses no hysteresis, unlike weather/`ChunkTensionData` (audit §6.3). | Confirmed. | **Repaired** — hysteresis bands added (`HYSTERESIS_AND_RECOVERY_REPORT.md`). |
| D4 | Continuous navigation writes every 5 t (audit §A.6/§6.4). | Confirmed. | **Repaired** — edge-triggered, idle-gated nav policy. |
| D5 | Modal path `INACTIVE` by default because `UTDConfig.modalEnabled = false` (audit §A.9, §6.5). | `UTDConfig` default is `false`, **but** the shipped `utd-mod-config.properties` sets `modal_enabled=true`, so at runtime `UTDConfig.modalEnabled` becomes `true`. | **Discrepancy retained & flagged.** The audit's "inactive by default" describes the field default, not the shipped config. Consequence: `interpretation.modalSemantics` **may be non-null** at runtime, so the hostile modal band is reachable. The engine handles both (null modal → band cannot engage). **[RUNTIME-UNVERIFIED]** whether modal is in fact populated in a session. |
| D6 | `TensionHostileEscalationGoal` etc. are dead code referencing removed 1.20.4 APIs (audit §D–F). | Confirmed unreferenced. | **No change** (out of scope; audit recommends keeping disabled). |
| D7 | Wraith/serpent read raw `SubstrateState` (audit §6.2). | Confirmed. | **No change** (out of scope). New layer deliberately does **not** copy this pattern. |
| D8 | `UTDConfig`, `SubstrateSemantics`, `TensionServerTick` are pinned (contract). | SHA-256 re-verified identical to `simulation_lab/reference/contract/source_hashes.txt`. | **Respected** — none edited (§5). |

---

## 3. Architecture: before → after

### Before (prior `MobBehaviorActuator`)
- One class held all logic; conditional on bare thresholds; ran a full-height AABB query and per-pass `startMovingTo`; called `setTarget(null)` / `setTarget(nearest)`; modifiers applied with no removal path; UUIDs `…0001`–`…0004`; no instrumentation, no switch.

### After
- Logic split into a **pure engine** (`MobConditioningEngine`, no world access, fully unit-testable) and a **runtime driver** (`MobConditioningService`) that owns the only mutable state (the per-entity latch).
- The actuator is a **thin adapter** preserving the `"mob_behavior"` registry key and `ActuatorOutcome` contract, so the existing registration/execution path is unchanged. **[SRC]**
- Attributes: 5 stable UUIDs (`…0001`–`…0005`), each with an explicit removal path when the band disengages.
- Instrumentation counters added; independent config switch added.

### Why this shape **[INFER]**
- **Anti-duplication:** the audit's lightest-viable recommendation is "keep the per-chunk actuator as the single driver; apply bounded, edge-triggered, hysteretic conditioning with explicit recovery." That is exactly this design. Keeping the adapter preserves Gate C reachability for free.
- **Testability without a runtime:** all decision logic is a total function of interpreted inputs, so the behavioural core is provable by world-free JUnit tests; only the world-touching application remains for the live phase.

---

## 4. Shared-infrastructure changes (minimal)

| File | Change | Necessity |
|---|---|---|
| `UTDMod.java` | + imports; `MobConditioningService.registerLifecycle();` after `FieldActuatorRegistry.initialize();`; `MobConditioningConfig.load(props);` in `loadConfig()` | the layer must be reachable AND its latch cleanup registered before the first substrate tick |
| `field/MobBehaviorActuator.java` | rewritten to thin adapter | repair the violating path per Section 6 |
| `resources/utd-mod-config.properties` | + `mob_conditioning_enabled=false` block | independent switch, conservative default |

No other production file was touched. **[SRC]**

> Repair note: `MobConditioningService.registerLifecycle()` was found **imported but not called** during this phase's own verification. The missing call was added (Section 7 — a class that is imported is not thereby registered). This is recorded because it is exactly the "compiles ≠ registered ≠ called" trap named in the task.

---

## 5. Pinned-file integrity

| Pinned file | Contract hash (prefix) | Current hash (prefix) | Match |
|---|---|---|---|
| `config/UTDConfig.java` | `a4f4ef27…` | `a4f4ef27…` | ✅ |
| `interpretation/SubstrateSemantics.java` | `90a4a758…` | `90a4a758…` | ✅ |
| `core/TensionServerTick.java` | `186e2e6b…` | `186e2e6b…` | ✅ |

**[SRC]** — the pinned production contract is byte-identical; the phase satisfied the "must not edit pinned sources" constraint (this is why the new switch lives in `MobConditioningConfig`, not `UTDConfig`).

---

## 6. Artifact-hash disclosure

The audit records the pre-existing jar `build/libs/utdmod-1.4.0-road-ecology.jar` as SHA-256 `110283ff…`. Rebuilding this phase produced a **new** jar (`71557fdd…`) containing the new code — expected, because the jar is a build product, not an evidence artifact. The **pre-existing evidence packages were not regenerated or replaced**:

- `validation/UTD_MOB_ARCHITECTURE_AUDIT/EVIDENCE_MANIFEST.sha256` → **11 `/ OK`, exit 0**.
- `validation/UTD_ROAD_ECOLOGY_CLOSURE/EVIDENCE_MANIFEST.sha256` → **125 `/ OK`, exit 0** (its own `raw/PRE_REPAIR_CANDIDATE.jar` still holds `1b5c695e…`). **[SRC]**

---

## 7. Net change footprint

Tracked-file diffstat: **3 files changed, 63 insertions(+), 173 deletions(-)**. Untracked additions: 12 source/test files. No deletions. **[SRC]**
