# PHASE 6 IMPLEMENTATION PLAN

**Status:** executed. This plan records the intent, justification, expected outcome and
verification obligation for every production change *before* the change was made. It is the audit
trail that distinguishes a justified correction from tuning-to-pass.

**Constraint set (binding):**
- No production equation, coefficient, default, threshold or gameplay magnitude may change unless a
  documented defect requires it and a regression test exists.
- Preserve public and telemetry APIs unless the defect is the API semantics.
- Do not touch historical Phase 1–5 artifacts.
- No Minecraft launch, no CLASS D mutation, no ecology activation.
- Missing measurements are not zero; decision functions are not world mutation.

---

## 1. Workstream A — stable region identity (P1-1)

### A.1 Defect

`RegionManager.refresh` re-assigns `id = 1..N` on every refresh. Lifecycle diagnostics, ecology
history (`historyByRegion`, `stressByRegion`, `previousStateByRegion`, `lowTensionTicksByRegion`) and
player enter/exit tracking all key on that ephemeral id. A traversal-order change, split or merge can
therefore move accumulated state to a different physical component or emit a spurious
created/destroyed pair.

Live evidence: `corrected_region_timeline.jsonl` shows region `1` growing/shrinking and a transient
region `2` at ticks 24,000–26,000. Because ids are positional, the timeline alone cannot prove the
same physical component kept its id across those refreshes.

### A.2 Alternatives considered

| Option | Why rejected |
|---|---|
| Re-key `id` itself to be stable | Breaks the Phase 3A parity contract (`RegionParityHarness` asserts 1..N) and downstream telemetry readers. |
| Use centroid proximity as identity | Two nearby components can swap; centroid moves under growth. Not a stable key. |
| Persist identity to disk | Larger change, save-format risk, not required to fix the in-session defect. |
| **Additive `identityId` with best-overlap inheritance** | **Chosen.** Keeps the 1..N contract, provides a stable key, minimal blast radius. |

### A.3 Design

1. `Region` gains a final `int identityId` and `getIdentityId()`.
2. The legacy constructor delegates to the new constructor with `identityId = id`, so every existing
   call site (tests, fixtures, reference oracle) keeps identical semantics.
3. `RegionManager` gains a monotonic `nextIdentityId` (never reused) and `totalRegionsCreated`.
4. On refresh, each new component inherits the identity of the previous region with the largest
   chunk overlap; otherwise it allocates a fresh identity.
5. Lifecycle diagnostics (`created`/`destroyed`/`merged`/`stateChanged`) and player enter/exit events
   key on `identityId`.
6. `RegionEcologyManager` maps key on `identityId`.
7. Telemetry adds `region_identity` to the region entry in `field_summary` JSON and to
   `region_summary.csv`, retaining `region_id`.

### A.4 Expected outcome

- Field dynamics unchanged; `verifyPhase3Regions` still 13 fixtures / 441 comparisons / 0 failures.
- The same physical component keeps one identity across refreshes; a genuinely new component gets a
  new identity.
- `id` still 1..N every refresh.

### A.5 Verification obligation

- `RegionIdentityTest`: legacy constructor parity; identity independent of id.
- `verifyPhase3Regions` (id contract).
- Runtime procedure: two refreshes across a region split/merge check identity inheritance (plan §2).

### A.6 Risk and rollback

Low. Additive field and keying change. Rollback = revert the keying of ecology/player maps and the
diagnostic arguments; the field itself is inert if unused.

---

## 2. Workstream B — Memory config connectivity (P1-2)

### B.1 Defect

`ParameterSet.applyConfigOverrides` mapped `substrateMemoryGain`/`substrateMemoryDecay` only to
`v2MemoryGain`/`v2MemoryDecay`, which no production equation reads. The live Memory equation reads
`memoryFormationGain` (`FieldDerivative:117,242`) and `memoryDecayRate` (`FieldDerivative:247`).
Operators could enable tuning, change documented keys, and observe no effect.

### B.2 Alternatives considered

| Option | Why rejected |
|---|---|
| Rename the config keys | Breaks existing config files and the documented surface. |
| Delete the legacy fields | Compatibility break; separate migration decision (P2-1). |
| Wire every legacy key to a plausible equation term | Would change the verified field core without defect evidence. |
| **Add the two live mappings, keep legacy assignments** | **Chosen.** Behaviour-neutral at defaults; fixes the documented contract. |

### B.3 Expected outcome

- At defaults, `memoryFormationGain = 0.02` and `memoryDecayRate = 0.0002` — identical to before.
- Parameter hash at defaults stays `19c3e762…`.
- With `substrateGameplayTuningEnabled=true`, the two documented keys now take effect.

### B.4 Verification obligation

- `ParameterConnectivityTest`: override reaches live fields; defaults unchanged.
- Full `verifyProductionParity` and `verifyPhase2Arithmetic` remain green.
- Runtime procedure: optional controlled tuning session (plan §6).

### B.5 Explicit non-goal

`v2ActivationDecay`, `v3FieldDepthGain`, `readinessFieldScale` and `depthGrowthGain` remain inert.
They are documented in `analysis/FACTOR_READ_SITES.md`; no arbitrary wiring.

---

## 3. Workstream C — actuator telemetry accounting (P1-3)

### C.1 Defect

`FieldActuatorRegistry` calls `logActuatorInvocation` exactly once per actuation. Chunk-scoped
`logActuatorDecision` rows are detail records for the same actuation, but they also incremented the
invocation/success/failure/timing counters. Live arithmetic: 76 crystallisation placement records
were reported as 152 successes.

### C.2 Design

- Chunk-scoped `logActuatorDecision` writes the detail row only.
- `logGlobalDecision` (`chunk == null`) keeps accounting because it replaces an invocation record.
- Entry construction moved into `buildActuatorDecisionEntry` so both paths share formatting.

### C.3 Expected outcome

- One actuation = one invocation, one success/failure, one timing sample.
- Detail rows still present for forensics.
- Historical sessions must be read with the double-count caveat; raw rows remain valid.

### C.4 Verification obligation

- `ExperimentLoggerAccountingTest`: invocation + decision = 1/1/timing-once; decision alone = 0;
  global decision = 1/1.
- Runtime procedure: compare `summary.json` actuator counts with distinct invocation rows (§3).

---

## 4. Workstream D — provenance export fallback (P1-4)

### D.1 Defect

`run_start.git_commit`, `build.txt` and `manifest.txt` read `-Dgit.commit.id` / `-Dutd.version`,
which the Gradle run task never sets. The embedded `utd_build_provenance.properties` contains the
real values, and `SessionProvenance.capture()` already reads them, so the same event mixed correct and
incorrect identity fields.

### D.2 Design

Add `provenanceValue(manifestKey, systemProperty, fallback)` with resolution order:
explicit system property → embedded manifest → fallback. Use it in all three exports.

### D.3 Expected outcome

- Packaged runs report the real commit/version in all provenance surfaces.
- Unpackaged dev runs still fall back to `unknown`/`dev`.
- No gameplay or measurement values change.

### D.4 Verification obligation

- Existing `SessionProvenanceTest` remains green.
- Runtime procedure: assert `build.txt.git_commit` is 40-hex and equals
  `run_start.provenance.build.git_commit` (§4).

---

## 5. Workstream E — cover-sheet semantics (P1-5)

### E.1 Defect

The cover sheet reported the number of live regions as "Regions formed" and reported end-of-run
active-chunk extrema as "Peak activation/readiness/depth". Live session actual peak `A=0.272052`
versus cover sheet `0.0060`.

### E.2 Design

- `RegionManager.totalRegionsCreated` counts distinct identities created this session.
- `ExperimentLogger` tracks `sessionPeakActivation`, `sessionPeakReadiness`, `sessionPeakDepth` at
  field-summary cadence and resets them per session.
- Labels become: "Regions formed (cumulative)", "Regions active at end", "Average activation (final
  snapshot)", "Peak activation (session)", etc.

### E.3 Expected outcome

- No value fabrication: session peaks are sampled during the run; the final snapshot mean is labelled
  as such.
- Historical cover sheets are understood to have used final-snapshot values under peak labels.

### E.4 Verification obligation

- `RegionIdentityTest` covers the counter accessor.
- Runtime procedure: cross-check labels against `field_summaries.jsonl` and `region_summary.csv` (§5).

---

## 6. Workstream F — experiment correction, not production (P2-3)

Phase 5 F04 executed four arms as 1×1 although the binding pre-registration specified 3×3. Phase 6
re-runs the **pre-registered** geometry:
`F04_P6_growth_long_3x3`, `F04_P6_growth_continuous_3x3`, `F04_P6_saturation_strong_3x3`,
`F04_P6_erosion_long_3x3`, plus a single-variable `F04_P6_custom_0p042_3x3` companion.

No production file is touched. The depth bound question is resolved as `EXPECTED_BEHAVIOUR`
(dynamic capacity vs state clamp) in the issue register.

## 7. Workstream G — realistic-input F01 arms (P2-2 / P2-6)

Phase 5 F01 proved reachability with `CUSTOM 0.039` on every cell. Phase 6 adds arms at the historical
live aggregate rates (movement/mining/forestry, cell-local and all-cell) plus one all-cell
sub-burst `CUSTOM 0.028` arm to separate mathematical reachability from live-like reachability.

No production threshold is changed. The result is a `GAMEPLAY_TUNING_CANDIDATE` with a runtime test
design, not a patch.

---

## 8. Execution order

1. Capture baseline contract and hash (done, `baseline/`).
2. Implement A → C → D → E → B (A first because E depends on its counter).
3. Add regression tests; run focused tests.
4. Run full `./gradlew test --offline -q`.
5. Review production diff; explicitly refresh contract via `refreshReferenceContract
   -PconfirmContractRefresh=true`.
6. Re-run all reference verification and parity.
7. Run corrected F04 and F01 arms; compute metrics; verify determinism.
8. Write reports; record final hashes and porcelain.

## 9. Stop conditions that were honoured

- No equation change was made to make F04 or F01 "pass".
- No threshold was lowered to make live path wear eligible.
- No ecology registration was enabled.
- No Minecraft process was launched.
- No historical report, simulator, fixture or raw record was edited.
