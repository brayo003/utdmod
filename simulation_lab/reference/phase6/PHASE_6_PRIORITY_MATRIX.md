# PHASE 6 PRIORITY MATRIX

Three priorities only: **P0** blocking, **P1** significant improvement, **P2** deferred.
No P0 was confirmed. Priorities are not inflated.

---

## 1. Matrix

| ID | Issue | Class | Priority | Gameplay impact | Architectural impact | Confidence | Regression risk | Cost | Dependency | Disposition |
|---|---|---|---|---|---|---|---|---|---|---|
| P1-1 | Ephemeral region identity | `IMPLEMENTATION_DEFECT` | **P1** | Medium (region feedback/history keyed to wrong component) | High (identity is the key for lifecycle/ecology/player) | High (source + live timeline) | Low | Medium | None | **Implemented** |
| P1-2 | Memory config keys disconnected | `PARAMETER_CONNECTIVITY_DEFECT` | **P1** | Medium (documented tuning had no effect) | Medium (config contract) | High (source read-site scan) | Very low (defaults 0.02/0.0002) | Low | None | **Implemented** |
| P1-3 | Actuator telemetry double count | `IMPLEMENTATION_DEFECT` | **P1** | Low directly; high for evidence integrity | Medium (measurement) | High (76→152 live arithmetic) | Low | Low | None | **Implemented** |
| P1-4 | Provenance exports unset | `IMPLEMENTATION_DEFECT` | **P1** | None | Medium (reproducibility) | High (source + artifact) | None | Low | None | **Implemented** |
| P1-5 | Cover-sheet labels misstate aggregates | `IMPLEMENTATION_DEFECT` | **P1** | None directly; high for interpretation | Low | High (live 0.0060 vs 0.272052) | None | Low | P1-1 counter | **Implemented** |
| P2-1 | Inert legacy parameter cluster | `OBSOLETE_OR_REDUNDANT_CONFIGURATION` | **P2** | Low | Low–medium | High (F14 source scan) | High if removed/wired | Low to document | None | **Recommendation + doc** |
| P2-2 | S formation not live-reachable | `GAMEPLAY_TUNING_CANDIDATE` / `INSUFFICIENT_RUNTIME_EVIDENCE` | **P2** | High if S is intended to matter | Low | High for non-reachability; low for tuning | High | High (live campaign) | Live authorization | **No production change** |
| P2-3 | F04 capacity vs pre-registered geometry | `EXPECTED_BEHAVIOUR` + `EXPERIMENT_DESIGN_DEFECT` | **P2** | None | Low | High | None | Low | None | **Experiment corrected** |
| P2-4 | Frozen persisted ring | `BOUNDARY_CONDITION_DESIGN` | **P2** | Low–medium at loaded edges | Medium | High (F05 + parity) | High if altered | Medium | None | **Documented** |
| P2-5 | F11/F12/F13 long-term dynamics | `UNRESOLVED_DESIGN_DECISION` / `EXPECTED_BEHAVIOUR` | **P2** | Potential future hysteresis | Medium | Medium | High if forced | High | Future experiment | **Open** |
| P2-6 | Path eligibility at live movement | `GAMEPLAY_TUNING_CANDIDATE` / `INSUFFICIENT_RUNTIME_EVIDENCE` | **P2** | High for path gameplay | Low | High for failure; low for tuning | High | Medium | Live authorization | **No production change** |
| P2-7 | Forestry attribution | `INSUFFICIENT_RUNTIME_EVIDENCE` | **P2** | Medium | Low | High that it is unresolved | None | Medium | Live segment | **Open** |
| P2-8 | Region ecology activation boundary | `UNRESOLVED_DESIGN_DECISION` | **P2** | High if activated | Medium | High (registration commented out) | High (world mutation) | High | Explicit authorization | **No change** |

## 2. Why no P0

A P0 requires a defect that compromises a core mechanic, causes incorrect state, or invalidates
dependent functionality.

- The **field core** (`A/M/D/B/S` equations, transport, stencil, baseline, clamps) is unchanged and
  parity-clean. No core-state error was found.
- Region identity is wrong as a **key**, but region aggregates and field dynamics are correct. The
  consequence is lost/misattributed history, not corrupted substrate state. P1 is the correct level.
- Memory config disconnect and telemetry/provenance defects affect tuning and evidence, not the
  running mechanic. P1.
- S/path live unreachability is a gameplay distribution question, not a broken equation. P2 by rule:
  tuning candidates do not block progress.

## 3. Ordering rationale

1. **P1-1** first: it establishes the stable keys that P1-5 and future ecology work depend on.
2. **P1-2** independent and behaviour-neutral.
3. **P1-3/P1-4/P1-5** telemetry/provenance integrity; needed before any new live campaign so results
   are trustworthy.
4. **P2-3** experiment correction can run in parallel and does not touch production.
5. **P2-2/P2-6** are blocked on explicit authorization for gameplay tuning / live runtime.
6. **P2-4/P2-5/P2-7/P2-8** remain open by design.

## 4. Deferral conditions

| Issue | Deferral condition |
|---|---|
| P2-1 | Defer removal until a config-migration policy exists. Document now. |
| P2-2 | Defer any gate/default change until an authorized live campaign shows the intended activity band cannot reach the gate and a tuning target is agreed. |
| P2-3 | Only the experiment is deferred; production is already correct. |
| P2-4 | Defer policy change until a gameplay requirement for edge behaviour exists. |
| P2-5 | Defer until a ≥10,000 s multi-cell study is authorized. |
| P2-6 | Defer threshold change until sustained live walking/sprinting reaches the calibration band or fails it reproducibly. |
| P2-7 | Defer until an isolated forestry live segment is run. |
| P2-8 | Defer until explicit authorization to mutate ecology. |
