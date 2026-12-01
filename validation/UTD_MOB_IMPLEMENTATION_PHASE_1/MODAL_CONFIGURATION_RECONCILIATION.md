# Modal Configuration Reconciliation (Phase 1.1 — Issue 4)

**Repository:** `/home/lenovo/Git/new_world`
**Task:** Inspect the actual configuration-loading path, shipped `utd-mod-config.properties`, defaults,
generated configuration and documentation. Resolve the contradiction involving `modal_enabled=true`
versus the documented default-off assumption. Establish the intended default and make source, shipped
configuration and documentation consistent.
**Evidence classes:** `[SRC]` verified in source · `[TEST]` automated test · `[INFER]` inference ·
`[RUNTIME-UNVERIFIED]` runtime claim not exercised.

---

## 1. Verdict

**PASS** — the intended default is **OFF (`false`)**. The compiled default and the shipped file are now
both `false`, and `docs/release/CONFIGURATION.md` documents `false`. The code was already correct; the
anomaly was the shipped `modal_enabled=true` (a validation-session leftover) and the doc that mirrored it.

---

## 2. The contradiction (as found)

| Surface | Location | Value |
|---|---|---|
| Compiled field default | `UTDConfig.java` L42 `public static boolean modalEnabled = false;` | **false** |
| Missing-key default | `UTDMod.loadConfig()` L129 `getProperty("modal_enabled", "false")` | **false** |
| Dedicated test | `ModalConfigTest.MA1_defaultModalEnabledIsFalse` asserts field `== false` | **false** |
| Shipped bundled file (before) | `src/main/resources/utd-mod-config.properties` L85 | **true** |
| Release doc (before) | `docs/release/CONFIGURATION.md` L16 `Default in file` | **true** |

Runtime consequence `[SRC]`: `loadConfig()` reads the bundled resource, so with the old shipped `true`,
`UTDConfig.modalEnabled` became `true` at startup despite the compiled default and the audit's
"modal inactive by default" contract.

This exact mismatch was already logged as an open item in
`validation/UTD_MOB_IMPLEMENTATION_PHASE_1/KNOWN_LIMITATIONS.md` §3.

---

## 3. Configuration-loading path `[SRC]`

`UTDMod.onInitialize()` → `loadConfig()` (`UTDMod.java` L47-48, L124-139):

```java
try (InputStream is = UTDMod.class.getClassLoader().getResourceAsStream("utd-mod-config.properties")) {
    if (is != null) {
        props.load(is);
        UTDConfig.modalEnabled = Boolean.parseBoolean(props.getProperty("modal_enabled", "false"));
        ...
        MobConditioningConfig.load(props);
    }
} catch (IOException e) { ... }
```

- Source: the **bundled classpath resource** (`src/main/resources/utd-mod-config.properties`), copied into
  the jar by `processResources`. There is **no** external config-directory file
  (`docs/release/CONFIGURATION.md` §intro). `[SRC]`
- **Generated configuration:** the only generated artefact is the build-time copy under
  `bin/main/utd-mod-config.properties` (a build output mirror, not a source of truth). No runtime-generated
  config file exists. `[SRC]`
- Boot log: `UTDMod` L50 prints `[UTD] modalEnabled = <value>` (the effective runtime value). `[SRC]`
- Tests that need modal set `UTDConfig.modalEnabled = true` explicitly and restore it
  (`ModalIntegrationLoopTest`, `ImpulseSchedulingContractTest`, `ModalPersistenceTest`, `AspectEventWiringTest`,
  `ChunkTensionSerializationRemediationTest`, `LiveSemanticTelemetryCompletenessTest`) — consistent only if
  the default is off. `[SRC]`

---

## 4. Establishing the intended default — evidence

Evidence that the intended default is **OFF (`false`)**:

1. **Compiled default is `false`** (`UTDConfig.java` L42) and the **missing-key fallback is `"false"`**
   (`UTDMod.loadConfig()` L129). The code's canonical default is off. `[SRC]`
2. **A dedicated regression test pins it** — `ModalConfigTest.MA1_defaultModalEnabledIsFalse`
   ("modalEnabled should default to false"). `[TEST]`
3. **Production guidance is explicit** — `docs/CONTROLLED_EXPERIMENT_DESIGN.md` P6: *"`modalEnabled = false`
   in production"*, and its config template prints `modal_enabled: false`. `[SRC]`
4. **The mob architecture audit (the basis of this phase) depends on the off state** —
   `validation/UTD_MOB_ARCHITECTURE_AUDIT/*` marks the modal path "INACTIVE by default
   (`UTDConfig.modalEnabled = false`)", and the hostile-ladder validation scenario is specified with "modal
   **off**, since `modalEnabled=false`". `[SRC]`
5. **The `true` value is a validation-session artifact** —
   `docs/implementation/CURSOR_POST_AUDIT_IMPLEMENTATION_REPORT.md`: *"Enable `semantic_telemetry_enabled=true`
   and `modal_enabled=true` only for the test session."* The forensic/provenance docs that record
   `modal_enabled=true` describe those live sessions, not the intended shipping default. `[SRC]` + `[INFER]`
6. **`FieldContractStageC`/gap reports** repeatedly state "`modalEnabled` still defaults **false**". `[SRC]`

No evidence supports OFF-vs-ON ambiguity beyond the shipped file (which is itself the anomaly) and the doc
line that merely mirrored it.

**Established intended default: `modal_enabled = false`.** `[SRC]` + `[INFER]`

---

## 5. Reconciliation applied

The anomaly was resolved by aligning the **shipped file** and the **normative doc** to the already-correct
code default. No scientific coefficient or gameplay tuning parameter was changed; only the modal feature
default was made self-consistent.

| Surface | Before | After | Change? |
|---|---|---|---|
| `UTDConfig.java` (compiled default) | `false` | `false` | no (already correct) |
| `UTDMod.loadConfig()` missing-key default | `"false"` | `"false"` | no (already correct) |
| `ModalConfigTest` (contract) | asserts `false` | asserts `false` | no (already correct) |
| `src/main/resources/utd-mod-config.properties` | `modal_enabled=true` | `modal_enabled=false` | **yes** |
| `docs/release/CONFIGURATION.md` (`Default in file`) | `true` | `false` (+ explanatory note) | **yes** |

### 5.1 Shipped file

`src/main/resources/utd-mod-config.properties` now reads:

```properties
# === MODAL SETTINGS ===
# Multi-vector modal substrate system (experimental)
# Default OFF: matches the compiled default (UTDConfig.modalEnabled = false) and the
# "modal inactive by default" contract the mob architecture audit depends on. Enable only
# for a deliberate modal test session (see docs/CONTROLLED_EXPERIMENT_DESIGN.md P6).
modal_enabled=false
```

### 5.2 Documentation

`docs/release/CONFIGURATION.md` §1 now lists `modal_enabled` default `false`, with a note recording that
`true` was a validation-session leftover that contradicted the compiled default and the audit contract.

### 5.3 Historical docs (left unchanged, by design)

Point-in-time audit/provenance documents that record the *then-current* `modal_enabled=true`
(`docs/runtime_integration_audit/*`, `docs/forensic_audit/*`, `docs/implementation/UTD_FINALIZATION_REPORT.md`,
`docs/validation/LIVE_CRYSTALLIZATION_FORENSIC_AUDIT.md`, and the `bin/` build mirror) are **historical
records of past sessions**, not normative defaults. Rewriting them would falsify history. They are noted
here as describing the pre-fix state. `[INFER]`

---

## 6. Documentation intent vs. shipped default

Note that `docs/release/CONFIGURATION.md` §1 has two distinct concepts, now both `false` for modal:

- the **compiled default** (resource missing / key absent) → `false`; and
- the **shipped bundled value** → `false`.

For completeness, `semantic_telemetry_enabled` / `semantic_telemetry_persist` remain shipped as `true`
(compiled default `false`). These were **out of scope** for Issue 4 (which named only `modal_enabled`) and
were deliberately **not** changed. Flagged for the owner as an analogous telemetry-session default.

---

## 7. Conclusion

| Question | Answer |
|---|---|
| Contradiction identified? | Yes — shipped `true` vs compiled default `false` and audit "inactive by default". |
| Intended default | **`false` (off)**. |
| Source consistent? | Yes — compiled default and missing-key fallback are `false`. |
| Shipped configuration consistent? | Yes — changed to `false`. |
| Documentation consistent? | Yes — `CONFIGURATION.md` now `false`, with rationale. |
| Scientific/gameplay coefficients changed? | No — only the modal feature default. |

**Verdict: PASS.**
