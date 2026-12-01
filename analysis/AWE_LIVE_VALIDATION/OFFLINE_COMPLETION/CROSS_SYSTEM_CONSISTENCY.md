# WP7 — Cross-System Consistency Audit

**Scope:** multi-aspect identity, AWE-3 M/D forcing, ecological S forcing, ancientness and region
lifecycle. **Method:** source inspection plus the WP3–WP6 numerical evidence. **No redesign and no
model change was performed.** Items are reported, not fixed, unless explicitly marked as already
fixed instrumentation.

## 1. Identity model

| Surface | Definition | Consistency |
|---|---|---|
| `Region.id` | local array index | stable per refresh, not durable |
| `Region.identityId` | durable identity across refresh | used by ecology persistence and events |
| `membershipFingerprint` | order-independent hash of `Set<ChunkPos>` | deterministic; changes when membership changes |
| `RegionState` | DORMANT / GROWING / STRAINED / FRACTURED / ANCIENT | computed in `Region.getState()` |
| `SuccessionModel.Stage` | local ecological stage, including `ANCIENT` | separate concept from region state |
| `EcologyPolicy` | region→local policy projection, including `ANCIENT` | maps region state; can also follow local maturity |

**Finding 1 — shared `ANCIENT` label across two concepts.** Region ancientness is age+maturity;
local succession `ANCIENT` is a mature local stage. `RegionEcologyManager` maps a region to
`EcologyPolicy.ANCIENT` and then treats `policy == ANCIENT || succession.isMature()` as the ANCIENT
composition (`RegionEcologyManager.java:2073`). This is an explicit, commented coupling but the
shared name invites the reader to treat the two as the same predicate. WP6 proves they are
numerically independent.

**Finding 2 — no conflicting ancient definition.** `2.25` and `3200` occur only once in production
(`Region.java:265`). No duplicate or drifting copy exists.

## 2. Duplicate and conflicting definitions

| Item | Locations | Finding |
|---|---|---|
| Active/strained tension `0.35` | `TensionThresholds.CHUNK_STRAINED_THRESHOLD`; `UTDConfig.regionActiveTensionThreshold`; hard-coded in `Region.getState()` GROWING branch | **Three copies of one number.** `UTDConfig.regionActiveTensionThreshold` has **zero consumers** (dead constant). The hard-coded `meanTension >= 0.35` in GROWING is unreachable: the preceding STRAINED branch already returns for `meanTension >= 0.35`. The GROWING state therefore depends only on `maturity > 0.35`. |
| Fractured `0.60` | `TensionThresholds.CHUNK_FRACTURED_THRESHOLD`; `StormManager` uses its own 0.60 case value | Same numeric value, different purpose (storm amplifier vs region state). Not a conflict, but a duplicated literal. |
| Maturity cutoffs `0.5` / `0.35` | `Region.getState()` | Local literals with no named constants and no documented derivation. |
| `S` (substrate Structural Resistance) vs `GS` (ecological structural-resistance forcing) | `SubstrateState.structuralResistance`; `EndogenousSource.structuralResistanceForcing` | Different quantities with overlapping names. `GS` drives `S`; they are not interchangeable. The distinction is documented in `EndogenousSource` but easy to misread. |
| `meanDepth` description | `Region.getMeanDepth()` comment says “Mean substrate field depth — historical age of the region” | **Doc error:** field Depth is not region age. `RegionSnapshot` documents it correctly as “mean substrate field depth”. |

## 3. Missing consumers / unused surface

| Surface | Consumer status | Consequence |
|---|---|---|
| `ARCANE` intensity | labels/replay/telemetry only | no gameplay actuator; documented in WP3-C |
| `BIOLOGICAL` intensity | labels/replay/telemetry only | no gameplay actuator; documented in WP3-C |
| `THERMAL`, `HYDROLOGICAL` | no sources, no consumers | reserved schema only |
| `UTDConfig.regionActiveTensionThreshold` | none | dead configuration constant; must not be mistaken for the live threshold |
| `Region.meanMemory`/`meanDepth` in `getState()` | not read | region state is intentionally not a proxy for M/D (verified in WP6) |

No circular *data* dependency was found in the aspect vector: inputs flow from the contribution table
to `ModalState` to semantics/actuators; nothing writes back into the contribution table.

## 4. Circular dependencies

| Cycle | Evidence | Assessment |
|---|---|---|
| `core.RegionManager` ↔ `ecology.RegionEcologyManager` | `RegionManager` imports `RegionEcologyManager` for reset/restore (lines 332, 356, 361); `RegionEcologyManager` imports `RegionManager` for region lookup (lines 609, 659, 1065) | **Static bidirectional package dependency.** It is deliberate (hydration + region lookup both need each other) but makes the two packages a single unit for testing and initialization order. No runtime failure observed. |
| `api` ↔ `core`/`ecology` | `RegionManager` emits `api.UTDEventProvider`; `DefaultUTDStateProvider` reads core/ecology managers; managers notify the environment API | **Layering cycle** at package level. The API is used both as a downstream surface and as an event bus. It works, but the dependency direction is not acyclic. |
| `integration` ↔ `api` | adapters call `api` providers; `api` sinks are backed by integration actuation | Expected adapter boundary; no feedback loop in state reads. |

## 5. Numerical / definition consistency

| Finding | Evidence | Status |
|---|---|---|
| Modal decay has no `dt` factor, so λ behaves per integration step, not per second | WP3-B: measured time = `0.25 × ln2/λ`; 75 % shorter than the continuous reading; Euler error ≤0.223 % | **Reported**, not changed. Ambiguous docstring `dI = σ(x)(1−I) − λ·I` does not state units. |
| M/D forcing is additive and bounded, but its net effect is partially absorbed by decay/ceiling | WP4: open-loop direct 0.046/0.559/1.247 vs final ΔM 0.026/0.287/0.581; residual negative | Consistent with the logistic design; not double-counted. |
| S forcing path is distinct from M/D forcing | WP5: B ≠ D at matched total (low/developing); C raises only S | Supported. |
| Ancientness ignores M/D | WP6 cross cases | Verified. |
| Region state ignores age except for ANCIENT | `Region.getState()` uses age only in the ancient predicate; the STRAINED comment explicitly rejects age as pressure | Consistent with the S3-B fix. |

## 6. Observability gaps

| Gap | Status |
|---|---|
| GM/GD/GS were not observable | **FIXED** (G-02): `/utdserver coupling`, chunkinfo, Jade coupling section |
| Scheduler/workload samples lacked work units/epochs/backlogs | **FIXED** (G-04): `SchedulerTelemetry` in `field_summary` |
| Jade plain terrain block cannot receive server data | **OPEN / RUNTIME_ONLY**: Jade 13.3.1 requires a block entity |
| No actuator-level readout for ARCANE/BIOLOGICAL | **BY DESIGN today**: they have no actuator; labels/telemetry are the only surface |
| Region `meanDepth`/`meanMemory` are exposed but not used for state | Observable, intentionally non-causal; documented here to prevent misreading |

## 7. Recommended (not implemented) consistency actions

These are suggestions only; none was applied:

1. Replace the three copies of `0.35` with `TensionThresholds.CHUNK_STRAINED_THRESHOLD`, or delete
   the dead `UTDConfig.regionActiveTensionThreshold`.
2. Remove the unreachable `meanTension >= 0.35` clause in the GROWING branch, or name the maturity
   cutoffs.
3. Document `ModalState` λ explicitly as per-step, or schedule a sanctioned `dt` correction.
4. Rename local `SuccessionModel.Stage.ANCIENT` (for example `CLIMAX`) to separate it from
   `RegionState.ANCIENT`.
5. Fix the `Region.getMeanDepth()` comment.
6. Consider breaking the `core` ↔ `ecology` static cycle via an interface if testability becomes a
   problem. This is a structural refactor, not a bug fix.

## 8. Conclusion

No cross-system inconsistency was found that invalidates the WP3–WP6 results. The material findings
are: a dead/duplicated 0.35 threshold, an unreachable GROWING clause, ambiguous decay units, a
shared `ANCIENT` label, and a bidirectional `core`↔`ecology` dependency. All are documented for a
future owner decision. No redesign, coefficient change or criterion change was made.
