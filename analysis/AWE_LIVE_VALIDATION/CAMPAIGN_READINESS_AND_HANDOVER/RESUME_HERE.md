# RESUME HERE — UTD live campaign

**You are resuming an incomplete campaign, not starting a new one.**
**Campaign Run 1 is stopped at S3-B and is NOT complete.**
**No Minecraft client, server, Baritone or campaign harness was launched during the audit that
produced this package.**

---

## 1. Current state in one screen

| Item | State |
|---|---|
| Branch / HEAD | `main` / `6a997755b235f5bd84590bc8d583b8cd8560973e` |
| Working tree | heavily dirty **before** this audit; nothing reverted or cleaned |
| Governing spec | `demo/slim/live_campaign` (v2 + amendments A–L) |
| Last completed stage | S3-A |
| Current blocker | S3-B full gate (items 5 and 7) |
| Semantic defect status | **Rule N correction confirmed live** in RERUN4; not the blocker |
| Full S3-B gate | **OUTSTANDING** — not PASS |
| Stages S4–S6 | never exercised |
| Criteria classified `RUNTIME_REQUIRED` | 30 of 53 |
| Criteria with no rerun needed | 11 (9 valid + 2 obsolete) |

The authoritative classification of every criterion is `CRITERION_INVENTORY.csv`. Read it before
touching anything.

---

## 2. What is already true (do not re-litigate)

1. **The uniform-degradation recovery defect is fixed.** RERUN4 on the corrected build
   (`d952a9c5…`) produced 2,162 accepted `coarse_dirt -> grass_block` mutations across 2,138
   columns / 54 chunks, `visual_restored=1978`, `visual_regrown=2036`, `visual_exposed=0`.
2. **S3-B is still not PASS.** The full gate requires a fresh forestry cut and an independent
   control. RERUN4 used a preserved uniformly degraded world and the control was not independent.
3. **Item 5 is 168 ticks outside its literal bound.** First ground restoration occurred at tick
   2,168 against a 2,000-tick bound. Do not round this away.
4. **The pre-existing `S3B_FINAL_GATE_CLEARANCE/` run is invalid evidence.** It logged
   `Regions=0` throughout, the harness mining tasks timed out, no censuses were written, and
   telemetry exports failed. Do not cite it as a gate attempt and do not "fix" it by editing logs.
5. **No simulation equation, coefficient, threshold or acceptance criterion may change.**
   If a live result fails, record it; do not tune the model to pass.

---

## 3. The single next action

**Close the S3-B full gate in a fresh disposable world.**

Do this before S3-C..S3-L, S4, S5 or S6. The gate is the campaign's current stop condition.

### 3.1 Preconditions

- Read `demo/slim/live_campaign` §S3-B, §13, amendment C and amendment L again.
- Confirm the build under test is built from the current source state. Record:
  - `git rev-parse HEAD`, `git status --short`;
  - `build/libs/utdmod-*.jar` path and SHA-256;
  - Minecraft, Fabric Loader, Fabric API, Java, companion JAR and Baritone versions/hashes.
- Back up the disposable world before the cut. Never reuse `world_b`, `world_s2`,
  `world_s3b_r4` or `world_s3b_final` as the gate world.
- Confirm `ExperimentLogger` will receive campaign context:
  `-Dutd.campaign.id=... -Dutd.campaign.stage=S3 -Dutd.campaign.criterion=S3-B-final-gate`.
- Confirm no other process is writing to the evidence directory.

### 3.2 Experiment outline (spec-faithful)

1. Fresh world; record seed and initial surface census of the treatment area and the control area.
2. Use the research harness to cut the dominant log type until the area genuinely reaches
   `SEVERELY_DEGRADED` **from forestry alone**. Record the harness id, block count, coordinates and
   world tick. Do not use `/setblock`, `/fill` or direct state injection to manufacture severity.
3. Record the surface treatment: `GRASS_BLOCK -> COARSE_DIRT` (not gravel), cover thinning,
   `DEAD_BUSH` only at `STRAINED+`, irregular pattern.
4. Stop cutting. Leave the area. Sample at T0, +500, +1000, +1500, +2000, +5000 ticks:
   - ground block counts, cover counts, dead bush counts;
   - region identity/state/severity;
   - whether ground restoration precedes cover re-establishment.
5. Control: an adjacent area of the same biome with a **distinct region identity** and no cutting.
   Verify it is unchanged. A control inside the same region is not independent.
6. Save and reload the world; confirm the recovered state is persisted, not re-initialised.
7. Record the exact tick of first ground restoration and compare it to the 2,000-tick bound
   without rounding or post-hoc adjustment.
8. Deposit the bundle under
   `analysis/AWE_LIVE_VALIDATION/CAMPAIGN_EVIDENCE/S3-B/` using the convention in `README.md`.

### 3.3 Stop conditions

Stop and write a defect report if any of the following occurs:

- the treatment cannot reach `SEVERELY_DEGRADED` from forestry alone;
- `Regions=0` persists after the area is loaded and disturbed;
- the harness mining task times out or reports fewer removals than requested;
- the control region is not distinct;
- recovery requires a threshold or equation change;
- a live-only failure appears (works headlessly, fails in Minecraft).

Do **not** proceed to S3-C..S3-G on a failed gate.

---

## 4. After the gate passes

Follow `CONSOLIDATED_RUNTIME_PLAN.md`. The proposed order is:

1. **R1** — S3-B full gate (this action).
2. **R2** — S3-C..S3-G plus the individual actuator criteria S3-H..S3-L.
3. **R3** — S4-A..S4-G on `WORLD_C`.
4. **R4** — S5-A..S5-L on `WORLD_D`, including the API and mob-band matrices.
5. **R5** — S6-A..S6-D on `WORLD_E`, including the demonstration walkthrough.

Do not merge stages just to reduce launches if doing so makes a control ambiguous. The plan groups
experiments that can share a world and a server lifecycle; it does not weaken any control.

---

## 5. Before any live session

Run the offline preflight:

```bash
./gradlew test
./gradlew build -x test
./gradlew runCampaignEvidenceAudit
```

Expected: all JUnit tests pass; the jar builds; the audit reports `NOT_RUN` for bundles that do not
yet exist. A structural `PASS` from the audit is not a scientific pass.

Record in the session log:

- build identity and hashes;
- world name and seed;
- campaign context properties;
- start tick and wall-clock start;
- every deviation from the spec, with the reason.

---

## 6. Do not do these things

- Do not launch Minecraft just to "see if it works" outside a planned session.
- Do not edit historical logs, censuses, manifests or reports.
- Do not mark S3-B PASS because RERUN4 confirmed the fix. The gate is separate.
- Do not treat `S3B_FINAL_GATE_CLEARANCE/` as a valid attempt.
- Do not add a diagnostic command mid-experiment and then continue as if the protocol were
  unchanged.
- Do not change thresholds, coefficients or acceptance bounds to obtain a PASS.
- Do not commit, reset, clean or discard the pre-existing dirty tree.
- Do not claim the campaign is complete after one stage; amendment L forbids it.

---

## 7. Where to record the resume

Append a dated entry to `CAMPAIGN_READINESS_AND_HANDOVER/EVIDENCE_ASSESSMENT.md` §8
("Resume log") after each session, with:

- session id and campaign context;
- criteria attempted;
- bundle path;
- verdict and the exact reason;
- any new defect or deviation;
- next action.

Keep the entry additive. Do not rewrite earlier entries.
