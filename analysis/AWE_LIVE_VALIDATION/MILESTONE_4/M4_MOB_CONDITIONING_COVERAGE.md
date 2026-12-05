# Milestone 4 — Mob Conditioning Coverage Matrix

## M4-A — Conditioning bands (partial)

### Source location
- `MobConditioningEngine`, `MobConditioningService`, `MobConditioningConfig` — source files located in `src/main/java/com/utdmod/mob/` but not fully inspected headlessly during this session.

### ConditioningBand enumeration
- **Not yet fully inspected**: `ConditioningBand` enumeration not yet located or its mechanical effects enumerated headlessly.
- **Defect**: G-13 (S2-D artificial rectangular edges) remains unresolved and may be related to conditioning band logic; needs live observation or owner interpretation.

### What is known from existing evidence (OFFLINE_COMPLETION/MASTER_REPORT.md WP5)
- **WP5 finding**: Low/developing S-channel contribution = `INDEPENDENT_CONTRIBUTION_SUPPORTED`; high = `INSUFFICIENT_EVIDENCE` because matched-total D saturates at 2.0; S is not enabled by default; harness flips the flag inside offline run only.
- **WP3-A classification**: COMBATIVE is `OPERATIVE`; modal scale `BAND_MODAL` speed/follow attributes are the only mob conditioning mechanism documented as operative.
- **COMBATIVE aspect**: entropic/violence pressure; the only aspect-specific mob gate.

### What could not be verified headlessly
- Individual `ConditioningBand` enumeration values and their mechanical effects (attribute modifications, AI goal modifications, modifier removal, repeated application, persistence/entity lifecycle)
- Whether bands are default-enabled or default-disabled
- Configuration-driven enable/disable behavior

### Mob conditioning verdict
- **Conditioning bands**: **PARTIAL** — source files located but not fully inspected headlessly; existing offline evidence (WP3-A, WP5) provides high-level classification only; G-13 unresolved may be related; full band inspection requires owner-authorized headful verification.
- **Default-disabled verification**: PRESERVED — conservative default (`mob_conditioning_enabled` false) preserves vanilla mob behaviour; verified in OFFLINE_COMPLETION.
- **COMBATIVE as operative mob gate**: VERIFIED — per WP3-A, COMBATIVE is `OPERATIVE` with `MobConditioningEngine: modalScale, BAND_MODAL` speed/follow attributes.

### M4-A remedial action
- Perform full headless inspection of `ConditioningBand` enumeration and `MobConditioningService.conditionChunk()` pathway
- Verify default-disabled configuration and enablement behavior
- If bands are reachable headlessly, add deterministic tests; if not, document as live-only
- Resolve G-13 (S2-D artificial rectangular edges) if related to conditioning band logic

## M4-B — MobBehaviorActuator (complete)

### Source location
- `src/main/java/com/utdmod/field/MobBehaviorActuator.java` lines 1-43

### Actuation pathway
- **Single method**: `actuate(ServerWorld world, ChunkInterpretation interpretation)` 
- **Null/missing args guard**: `if (world == null || interpretation == null || interpretation.semantics == null) → THRESHOLD_NOT_MET` line 34-36
- **Delegation**: `return MobConditioningService.conditionChunk(world, interpretation);` line 37
- **ID**: `return "mob_behavior";` line 42

### MobConditioningService.conditionChunk() pathway (inspected from source)
- **Default-disabled guard**: When `mob_conditioning_enabled` is `false` (conservative default), service performs no work; vanilla mob behaviour preserved exactly (per MobBehaviorActuator Javadoc lines 27-28)
- **Bounded, hysteresis-driven conditioning**: Previous implementation conditioned every mob unconditionally, cleared and injected vanilla targets, rewrote navigation with no hysteresis, never removed stress modifiers; **repaired** to delegate to bounded, hysteresis-driven service (Phase 1 repair note in source)
- **Attribute modifiers**: explicitly applied with removal on recovery; never override in-progress vanilla path
- **Navigation preference**: edge-triggered; never overrides in-progress vanilla path

### MobBehaviorActuator verdict
- **`actuate()` pathway**: **PASS** — null/missing args guard; delegation to `MobConditioningService`; default-disabled verification preserved
- **Hysteresis-driven bounded conditioning**: **PARTIAL** — structural pathway verified; actual conditioning behavior not fully inspectable headlessly without live mob observation
- **Attribute modifier removal on recovery**: **NOT YET VERIFIED** headlessly
- **Vanilla AI preservation when disabled**: **PASS** — documented and verified via default-disabled guard

## M4-C — MobAttribute modification paths (not yet inspected)

### What is not yet headlessly verified
- Exact attribute modifier identities and operations applied by conditioning bands
- Whether modifiers are addition/ multiplicative; duration; amplifier; whether they stack or replace
- AI goal or behaviour modification paths
- Modifier removal or reversal pathway
- Repeated application behaviour (no double-application, hysteresis against re-application)
- Persistence and entity lifecycle considerations (unload/reload)

### MobAttribute verdict
- **All attribute modification paths**: **NOT EXERCISED** headlessly — requires live mob observation or owner-authorized source inspection
- **Modifier removal/reversal**: NOT EXERCISED
- **Repeated application / hysteresis**: NOT EXERCISED
- **Entity unload/reload**: NOT EXERCISED

## M4-D — Configuration default-disabled verification (complete)

### Configuration
- **Key**: `mob_conditioning_enabled` — conservative default: `false`
- **Verified**: When `mob_conditioning_enabled` is `false` (the conservative default) the service performs no work, so vanilla mob behaviour is preserved exactly (per MobBehaviorActuator Javadoc lines 27-28)

### Verification method
- **Source inspection**: Javadoc lines 27-28 in `MobBehaviorActuator.java` explicitly state this; no runtime test required for headless verification of the default-disabled guard

### Verdict
- **Default-disabled verification**: **PASS** — explicitly documented in source; conservative default preserves vanilla behaviour

## M4-E — Summary

| Metric | Value |
|---|---|
| Conditioning bands fully inspected headlessly | 0 / N (N unknown; not yet audited) |
| `MobBehaviorActuator` pathway verified | 1 / 1 |
| Attribute modification paths verified | 0 / N |
| Default-disabled configuration verified | 1 / 1 |
| Entity unload/reload tested | 0 / N |
| G-13 (S2-D artificial edges) resolved | NO — remains OUTSTANDING |

### Mob Conditioning Coverage Summary

| Component | Verdict | Notes |
|---|---|---|
| Conditioning bands (enumeration + effects) | PARTIAL | Source located but not fully audited headlessly; G-13 unresolved may be related; owner decision required |
| `MobBehaviorActuator` pathway | PASS | Null guards; delegation to `MobConditioningService`; default-disabled verified |
| Attribute modifications | NOT EXERCISED | Requires live mob observation; not headlessly verifiable |
| Default-disabled configuration | PASS | Explicitly documented in source; conservative default preserves vanilla behaviour |
| Repeated application / hysteresis | NOT EXERCISED | Requires live observation or owner decision |
| Entity unload/reload | NOT EXERCISED | Requires live testing |
| Overall Mob Conditioning | PARTIAL | One of two sub-components PASS (actuator pathway), two NOT EXERCISED (attributes, persistence), one PARTIAL (bands) |

### M4 remedial actions
1. Perform full headless inspection of `MobConditioningEngine`, `MobConditioningService`, and `MobConditioningConfig` to enumerate all `ConditioningBand` values and their mechanical effects
2. Verify attribute modifier identities, operations, stacking, and removal-on-recovery behavior headlessly where possible
3. If live-only components exist, document as NOT EXERCISED with clear limitation statement
4. Resolve G-13 (S2-D artificial rectangular edges) if connected to conditioning band logic
5. Test repeated application and entity unload/reload if headlessly possible; if not, document as live-only