# RESUME HERE — UTD offline completion to live campaign

**You are resuming a campaign that has completed its offline phase and is stopped at the S3-B live
gate. You are not starting a new campaign.**

**Do not restart from S1. Do not repeat completed offline investigations. Do not rerun criteria
already supported by sufficient evidence. Do not launch Minecraft until the campaign owner
explicitly authorizes the next live session.**

## 1. Current state in one screen

| Item | State |
|---|---|
| Repository | `/home/lenovo/Git/new_world` |
| Branch / HEAD | `main` / `6a997755b235f5bd84590bc8d583b8cd8560973e` |
| Working tree | heavily dirty before this phase; preserved; no commits, resets, cleans or stashes |
| Governing spec | `demo/slim/live_campaign` (v2 + amendments A–L) |
| Offline completion | **WP1–WP7 complete**; no Minecraft launched |
| Last completed live stage | S3-A |
| Current live blocker | **S3-B full gate — OUTSTANDING, not PASS** |
| Stages S3-C…S6 | not exercised |
| Offline suite | 1,514 tests, 0 failures, 0 errors, 0 skipped; build successful |

## 2. What is already done — do not redo

1. **G-01:** integration actuation deposits bounded, untyped local ecological disturbance exactly
   once per accepted event. Tested offline.
2. **G-02:** `/utdserver coupling`, `chunkinfo` coupling lines and `couplingDiagnostics` expose
   litter/soil/tree/shrub/habitat plus GM/GD/GS. Read-only; no state creation.
3. **G-03:** Jade has block-entity server data and plain-block client components, and GM/GD/GS
   fields. Codec/tooltip/registration tested offline. Plain-terrain server data is impossible
   through Jade 13.3.1 and remains `RUNTIME_ONLY`.
4. **G-04:** `SchedulerTelemetry` is emitted in `field_summary`; `TickBudget.Snapshot` exposes caps
   and scheduled ticks. Emission compiles; live sampling remains `RUNTIME_ONLY`.
5. **G-05:** `analysis/AWE_LIVE_VALIDATION/AWE_LIVE_MANIFEST.sha256` exists and verifies.
6. **G-06:** five item-level coverage matrices exist (`ACTUATOR_`, `STATE_PROVIDER_`,
   `EVENT_PROVIDER_`, `ACTUATION_REJECTION_`, `MOB_BAND_COVERAGE_MATRIX.md`).
7. **G-07…G-10:** previously fixed instrumentation/evidence gaps rechecked.
8. **G-12:** `PROVENANCE_TABLE.md` records UTD, JustQuests, Scriptor, Jade, Architectury, Fabric API
   and Baritone hashes.
9. **WP3-A:** EXTRACTIVE and COMBATIVE are `OPERATIVE`; ARCANE and BIOLOGICAL are
   `INTERPRETIVE_ONLY`; THERMAL and HYDROLOGICAL are `UNUSED`; none `UNRESOLVED`.
10. **WP3-B:** decay is applied per 0.25 s step with no `dt` factor; measured time equals
    `0.25 × ln2/λ`, about 75 % shorter than the continuous reading. Euler error ≤ 0.223 %.
11. **WP3-C:** per-aspect purpose documented from source; no gameplay role invented.
12. **WP4:** AWE-3 M/D coupling is measurable and maturity-scaled; high maturity crosses the active
    threshold (0.063 → 0.176). No model change.
13. **WP5:** low/developing S contribution is `INDEPENDENT_CONTRIBUTION_SUPPORTED`; high is
    `INSUFFICIENT_EVIDENCE` because matched-total D saturates at 2.0. S is not enabled by default.
14. **WP6:** ancient rule is exactly `maturity > 2.25 && age > 3200`, strict on both sides; M/D do
    not participate.
15. **WP7:** cross-system findings recorded (dead/duplicated 0.35, unreachable GROWING clause,
    ambiguous decay units, shared `ANCIENT` label, `core`↔`ecology` cycle, `getMeanDepth()` doc
    error). No redesign.

Full detail is in `MASTER_REPORT.md`, `WP1_CLOSURE.md` and the individual WP reports in this
directory.

## 3. The single next live action

**Run the S3-B full gate in a fresh disposable world with an independent control region.**

The full protocol is in `REMAINING_LIVE_CAMPAIGN_WORK.md` §2 and `demo/slim/live_campaign` §S3-B,
§13, amendment C and amendment L. The essential points:

- fresh world, seed and initial censuses recorded;
- forestry-only cut to `SEVERELY_DEGRADED`;
- adjacent same-biome control with a **distinct region identity**, unchanged;
- samples at T0, +500, +1000, +1500, +2000, +5000;
- exact first-ground-restoration tick against the 2,000-tick bound;
- save/reload persistence check;
- evidence under `analysis/AWE_LIVE_VALIDATION/CAMPAIGN_EVIDENCE/S3-B/`.

Do not start S3-C or later if the gate fails. Do not change a threshold, rate, equation or
acceptance bound to obtain a pass.

## 4. What remains runtime-only

- S3-B gate and all S3-C…S3-L mechanics.
- S4 scheduler/lifecycle, save/restart, chunk unload and dimension isolation.
- S5-A JustQuests reward-once; S5-B Scriptor casts; S5-C Jade rendering; S5-D four missing
  configurations; S5-E/F mob attribute appearance/reversal; S5-G live event delivery; S5-H live
  rejection.
- S6 endurance, performance, demonstration and live scheduler samples.
- G-11 mining-timeout/`Regions=0` diagnosis.
- G-13 intention/acceptance decision on rectangular edges.
- Jade plain-terrain tooltip data.
- Owner decisions on modal decay units, S-channel default and OD-01 MSPT threshold.

## 5. Preflight before any authorized launch

```bash
./gradlew test
./gradlew build -x test
./gradlew runCampaignEvidenceAudit
```

Record build identity and hashes, world seed, campaign context, start tick and every deviation. A
structural audit `PASS` is not a scientific pass.

## 6. Hard prohibitions

- Do not launch Minecraft outside an explicitly authorized live session.
- Do not edit or regenerate historical evidence, including `S3B_FINAL_GATE_CLEARANCE/`.
- Do not mark S3-B PASS because the uniform-degradation fix was confirmed in rerun 4. The gate is
  separate.
- Do not tune the model to pass a criterion.
- Do not commit, push, reset, clean or stash the pre-existing dirty tree.
- Do not claim the campaign is complete after one stage.
