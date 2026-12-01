# Mob Validation Plan (Section K)

**Audit:** Section K — controlled validation plan.
**Type:** plan only. **No test below has been run in this audit**; every scenario is `UNTESTED` / `PROPOSED`.
**Constraint:** the audit environment is headless (no graphical client, no human input, no multiplayer). Tests requiring direct human observation are flagged **BLOCKED**; the plan favours **measurable, instrumented, server-side** evidence.

---

## 1. Purpose and principle

Determine **causal** coupling between UTD interpreted state and vanilla mob behaviour. A mob "looking interesting" is **not** evidence. Every test must isolate a controlled substrate condition and measure a **behavioural** difference against a **no-UTD** control under a **fixed seed**.

Standard controlled-session protocol (project convention): 1 min idle → 1–2 min burst → 3 min sustained mining → 3 min recovery, run under RCON with step counters/timers. Use `/tp` (never walk) between areas to avoid baseline interference.

---

## 2. Controlled-variable matrix (Section-K conditions)

All arms use the **same seed, same spawn set, same world region shape, same session length**; only one variable changes per row.

| ID | Arm | UTD conditioning | Substrate condition | Purpose |
|---|---|---|---|---|
| V-01 | Baseline | **absent** (mod not loaded) | n/a | Reference for pure-vanilla behaviour |
| V-02 | UTD-disabled | present, **disabled** | n/a | Confirms conditioning is the only difference (config-off control) |
| V-03 | UTD-enabled | present, enabled | ambient | Full system vs control |
| V-04 | Single condition | enabled | **one** substrate channel driven | Isolate one channel's effect |
| V-05 | Combined conditions | enabled | ≥2 channels jointly | Interaction / precedence (branch-order) |
| V-06 | Cross-species | enabled | one fixed environment | Different species, same field |
| V-07 | Cross-environment | enabled | different fields | Same species, different fields |
| V-08 | Chunk transitions | enabled | loaded→unloaded→loaded | Lifecycle/edge behaviour |
| V-09 | Restart persistence | enabled | field built, then restart | Field survives; mob conditioning reproduces |

**Disabling conditioning:** prefer `UTDConfig.modalEnabled`/tuning flags where they exist; note that the mob actuator itself is **always registered** and has no dedicated off-switch (`VERIFIED IN SOURCE`) — V-02 must therefore be realised by running the control world **without** UTD loaded, or by an explicit test-only flag if one is added (`PROPOSED`). Do **not** claim V-02 can be produced by an existing config toggle; it cannot today.

---

## 3. Scenarios (reproducible)

1. **Passive-ladder scenario** — sheep/cow/pig group in a chunk driven through the passive ladder by increasing `ecologicalStress` (via controlled mining burst) and observing flee/migrate/explore transitions.
2. **Hostile-ladder scenario** — zombie/skeleton group in a `conflictTendency`/`territorialPressure` gradient; observe follow-range and approach behaviour (modal **off**, since `modalEnabled=false`).
3. **Corridor scenario** — build a corridor of sustained traffic; observe whether passives/hostiles prefer the corridor target and whether `corridorStrength` crossing produces a movement change.
4. **Villager scenario** — village driven through `COLLAPSE`→`RECOVER`→`CREATE_SETTLEMENT`; observe breeding-age control and navigation stop/resume (confirm `restock()` untouched).
5. **Spawn-ecology scenario** — force `STRAINED`/`FRACTURED` chunk state; measure passive cull and hostile pack composition / enderman-witch speed coupling.
6. **Transition scenario** — teleport a fixed mob group across a loaded/unloaded boundary; measure whether edge-triggered conditioning and recovery hold.
7. **Restart scenario** — persist a built field, restart, confirm the field and the resulting conditioning reproduce (`SHA-256`-pinned JAR, `/utdexp diag add` + `/utdexp anchor` neighborhood snapshots).

---

## 4. Measurements (Section-K list)

| Metric | Instrument | Note |
|---|---|---|
| **Behavioural response frequency** | event counts per unit time per species | requires a behaviour-tagging telemetry path |
| **Movement distribution** | position sampling / displacement histograms | distinguish corridor-follow vs vanilla wander |
| **Target selection** | target id/type sampling | detect `setTarget(null)`/inject artefacts |
| **Fleeing / approach behaviour** | target-distance time series | |
| **Habitat occupancy** | per-chunk mob counts over time | vs `TensionSpawnEcology` modifiers |
| **Group separation / cohesion** | pairwise-distance stats | group coupling is `PROPOSED`; only spawn-level today |
| **Goal conflicts** | navigation recompute rate, stuck detection | principal risk (deliverable 07) |
| **CPU time / MSPT** | `TickTimeProfiler`, `InvocationProfiler`, actuator invocation timing | distribution, not mean |
| **Entity-count scaling** | repeat at 10 / 50 / 200 mobs | per-pass cost curve |
| **Vanilla regressions** | vanilla-behaviour assertions vs V-01 | must not fire when conditioning is off |

---

## 5. Causal-coupling discipline

- Every claim of coupling must satisfy: **one** controlled substrate change → **measurable** behavioural delta vs control → **reproducible** under the fixed seed → **absent** when conditioning is off (V-01/V-02).
- Report **effect size and variance**, not anecdotes. Distinguish *numerical reproduction* from *parameter identification*.
- Mark any "looks different" observation as `UNCONFIRMED` until instrumented.
- Persist all runs as an evidence package (`EVIDENCE_INDEX.md` + `EVIDENCE_MANIFEST.sha256`) pinned to the JAR SHA-256.

---

## 6. Blocked / not-testable in this environment

| Test type | Status | Reason |
|---|---|---|
| Human-input mob observation | **BLOCKED** | headless (no client/human) |
| Graphical behaviour capture | **BLOCKED** | headless |
| Multiplayer group behaviour | **BLOCKED** | headless (no multiplayer) |
| Measurement of any V-01…V-09 arm | **NOT TESTED** | no live session run in this audit |

---

## 7. Findings (Section K)

1. A reproducible, seed-controlled, one-variable-at-a-time plan exists (§2–§3) and maps to the Section-K measurement list (§4).
2. **No off-switch for the mob actuator exists today**; V-02 must be realised by unloading UTD or adding a test-only flag (`PROPOSED`).
3. The plan explicitly separates **causal** coupling from visual interest (§5).
4. All arms are **UNTESTED**; human/graphical/multiplayer arms are **BLOCKED** in this environment.
