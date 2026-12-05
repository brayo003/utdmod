# PASS_FREEZE_MANIFEST — UTD Live Campaign

**Freeze timestamp:** 2026-12-06 00:35 EAT (Africa/Nairobi)
**Operation:** Campaign-evidence freeze + campaign reconciliation (read-only on
production source; additive documents only).
**Nature:** This is an *evidence baseline*, **not** a declaration that the entire
campaign has passed. Known failures are preserved unchanged. See
`RECONCILIATION_REPORT.md` for the three explicit closing statements.

---

## 1. Repository, branch and provenance at freeze

| Field | Value |
|---|---|
| Repository root | `/home/lenovo/Git/new_world` |
| Remote | `origin  git@github.com:brayo003/utdmod.git` |
| Branch (checked out) | `defect-correction-baseline` |
| HEAD | `93ae4cc046b217141a82cab37641d516ed74ced8` |
| `origin/defect-correction-baseline` | `93ae4cc` (identical to local HEAD) |
| `origin/main` | `a63713e` |
| local `main` | `6a99775` (behind `origin/main` by 5) |
| Working tree | **CLEAN** at freeze time; only untracked addition is `analysis/AWE_LIVE_VALIDATION/PASS_FREEZE/` (this package). No `git reset`/`clean`/`revert`/`commit` performed. |
| Source provenance | The PASS reports span two epochs: (a) Stage 1–3 historical Run 1 evidence (branch `main` lineage, working tree later recorded dirty at `a63713e`); (b) Continuation batch on `defect-correction-baseline`. The current tree is committed at `93ae4cc`. |

### Build artifact

| Artifact | SHA-256 |
|---|---|
| `build/libs/utdmod-1.4.0-road-ecology.jar` | `c62004a8b6cef88f667e19b8907ed036ae1e019b821e53578d45965276cd7605` |
| Deployed server jar (`runtime/server/mods/…`) | `c62004a8…276cd7605` (identical) |
| Deployed client jar (`runtime/client_utd/mods/…`) | `c62004a8…276cd7605` (identical) |

**Provenance note (not a defect):** `analysis/AWE_LIVE_VALIDATION/S3B_RERUN4/JAR_SHA256.txt`
records `d952a9c564593214142bae57dde4a001c46aa624ff51d2558acac714ae2aa50f`, an *earlier*
rebuild used at S3-B rerun-4 time. The Run 1 / Continuation evidence was produced against
`c62004a8…cd7605`. The two are different builds; both are recorded so the PASS verdicts are
correctly attributed to the artifact that produced them.

### Runtime baseline (Run 1 / Continuation)

- Minecraft `1.20.4`, Fabric Loader `0.18.1`, Fabric API `0.97.3+1.20.4`
- Java OpenJDK `17.0.17`; Baritone `1.10.4`
- Companions: architectury `11.1.17`, Jade `13.3.1`, JustQuests `0.5.3`, scriptor `1.2.1`
- Server: `level-name=world_run1_s3b`, `level-seed=20261205`, RCON `25575`

### Test suite

Not re-run during this freeze (the operation forbids modifying/rebuilding production
source). The last recorded project-wide results are **UNCHANGED**: offline completion
`./gradlew test` PASSED (1,514 tests, 0 failures); Milestone 3 report records 1,631 tests,
0 failures. These are historical records, not re-established here.

---

## 2. Freeze rules applied (verbatim from the task)

- A PASS must mean that its **actual acceptance criteria were satisfied**.
- **Do NOT upgrade** `PARTIAL PASS` → PASS, `INCONCLUSIVE` → PASS, `BLOCKED` → PASS, or
  `NOT EXERCISED` → PASS.
- A headless PASS does **not** establish a live-runtime PASS.
- A successful individual actuator experiment does **not** establish combined operation.
- A successful persistence subtest does **not** establish complete lifecycle validation.
- Where only part of an experiment passed, the partial result is preserved and the
  outstanding criteria are named.

Every verdict below is the **verbatim historical verdict** from the authoritative report
and/or `COMPREHENSIVE_CAMPAIGN_CONTINUATION/ACCEPTANCE_MATRIX.md`. No historical report was
rewritten and no verdict was upgraded. Where a frozen PASS carries recorded sub-criteria or
scope limitations, those limits are reproduced here — the PASS is frozen **at its true
scope**, not generalised.

---

## 3. Frozen PASS experiments (19)

Legend for the **Frozen verdict** column: *clean PASS* = all stated acceptance criteria
satisfied with no unaddressed sub-criterion; *PASS w/ recorded limitation* = ledger verdict
PASS, with a specific scope/sub-criterion limitation preserved (PASS frozen at that scope).

### Stage 1 — Initialization and baseline

| ID | Title | Frozen verdict | Authoritative report | Supporting telemetry / observation |
|---|---|---|---|---|
| S1-A | Startup / mod initialisation (8 actuators) | clean PASS | `analysis/AWE_LIVE_VALIDATION/STAGE1/S1-A.md` | Server log actuator registration; `world_a` |
| S1-B | Optional-dependency isolation (4 cases) | clean PASS | `analysis/AWE_LIVE_VALIDATION/STAGE1/S1-B.md` | clean start/shutdown logs, 4 configs |
| S1-C | Public state provider / Jade | clean PASS | `analysis/AWE_LIVE_VALIDATION/STAGE1/S1-C.md` | `STAGE1/screenshots/S1C_initialized_chunk_17_-3.png`, `S1C_uninitialized_chunk_19_-4.png` |
| S1-D | Baseline performance (measurement) | clean PASS | `analysis/AWE_LIVE_VALIDATION/STAGE1/S1-D.md` | `[FIELD]` tick telemetry |

- **S1-A** — world `world_a`, seed `awe_live_stage1_20261121` (2026-11-21); JAR
  `d586d92d4509e65f184c5130e5258e0bfda5127f241ac55977cd57d16b891278` (post-fix). All 8
  registered actuators present with exact source IDs; JustQuests (4 objectives), Scriptor
  (4 words) and Jade registered; endogenous provider installed. Log-hygiene exceptions
  classified as platform noise. Limitation: functional validation only.
- **S1-B** — 4 isolation cases (JustQuests absent, Scriptor absent, Jade absent, baseline):
  clean start and shutdown, no crash; `IntegrationManager.loadIfPresent` returns false
  without throwing. Limitation: scope = companion absence, not behavioural interaction.
- **S1-C** — Jade DTO→codec→model field trace matched to `/utdserver chunkinfo` ground truth
  for an initialised chunk (17,−3) and an uninitialised chunk (19,−4, labelled
  `uninitialized`, never zeroed). Limitation: data-path validated; L1 on-screen pixel capture
  not performed (carried from ledger).
- **S1-D** — measurement, **not** a gate (OD-01 forbids inventing a threshold). No-player:
  median `1.486 ms` / peak `3.971 ms`; one-player: median `9.034 ms` / peak `19.409 ms`;
  TPS `20.000`; 0 overruns. Limitation: baseline figures only.

### Stage 2 — Substrate and autonomous development

| ID | Title | Frozen verdict | Authoritative report | Supporting telemetry / observation |
|---|---|---|---|---|
| S2-A | Deterministic initialisation | clean PASS | `analysis/AWE_LIVE_VALIDATION/STAGE2/S2-A.md` | two same-seed worlds `world_s2a_1/2` |
| S2-B | Loaded autonomous development | clean PASS | `analysis/AWE_LIVE_VALIDATION/STAGE2/S2-B.md` | `world_s2`, chunk F M 0.166847→0.484750; 129 placements; heartbeat/1200 t |
| S2-C | Endogenous coupling vs matched control | PASS w/ recorded limitation | `analysis/AWE_LIVE_VALIDATION/STAGE2/S2-C.md` | derived GM F 0.651 / C 0.664 vs B 0.391 / D 0.207 |
| S2-D | Spatial differentiation | PASS w/ recorded limitation | `analysis/AWE_LIVE_VALIDATION/STAGE2/S2-D.md` | propagule 6→634→1262; litter 0.0014→0.0715; middle chunk intermediate |
| S2-E | Controlled perturbation and recovery | PASS w/ recorded limitation | `analysis/AWE_LIVE_VALIDATION/STAGE2/S2-E.md` | activation 0→0.032626 within 5 t; rate limit; decay to 3.1e-5 over 2,003 t |

- **S2-A** — exact equality of initialisation across two same-seed worlds, seed
  `awe_live_stage2_20261121`. Biome differentiation demonstrated in S2-B.
- **S2-B** — chunk F memory rose `0.166847 → 0.484750` (+0.318); 129 real block placements;
  heartbeat every 1200 ticks; an **unloaded control chunk remained bit-identical** (no
  evolution). seed `awe_live_stage2b_20261121`.
- **S2-C** — endogenous coupling: derived GM F `0.651` / C `0.664` > control B `0.391` / D
  `0.207`. **Limitation:** "Depth grows faster" was **NOT demonstrated** at the late phase
  (shown instead in S2-B); Condition C was not executed; observability limitation recorded.
- **S2-D** — spatial differentiation confirmed (propagule `6→634→1262`, litter
  `0.0014→0.0715`, middle chunk intermediate). **Limitation:** open owner decision **G-13**
  (accept chunk-granular edges vs demonstrate an irregular field) remains outstanding.
- **S2-E** — controlled perturbation and recovery: activation `0.000000 → 0.032626` within 5
  ticks; observed/predicted proportionality `0.977/0.999`; rate limit `RATE_LIMITED`;
  recovery decay to `3.1e-5` over 2,003 ticks. **Limitation:** one acceptance sub-item — an
  ecological `localDisturbance` increase — was **NOT DEMONSTRATED**.

### Stage 3 — Ecology and actuators

| ID | Title | Frozen verdict | Authoritative report | Supporting telemetry / observation |
|---|---|---|---|---|
| S3-A | Vegetation establishment | clean PASS | `analysis/AWE_LIVE_VALIDATION/STAGE3/S3-A.md` | in-world `short_grass` placements at ticks 17305(×2)/18505, chunk (−20,−12) |
| S3-D | Terrain wear and path formation | clean PASS | `COMPREHENSIVE_CAMPAIGN_CONTINUATION/EXPERIMENTS/S3-D_terrain_wear.md` | `RAW/s3d_wear_loop.txt`, `RAW/s3d_wear_verify.txt` |
| S3-E | Resource regeneration (live) | clean PASS | `COMPREHENSIVE_CAMPAIGN_CONTINUATION/EXPERIMENTS/S3-E_resource_regeneration.md` | `RAW/S3E_ore_census_20261205.txt` (133 deposits) |
| S3-I | Individual actuator coverage — `village` | PASS w/ recorded limitation | `COMPREHENSIVE_CAMPAIGN_CONTINUATION/EXPERIMENTS/S3-I_village.md` | `RAW/s3i_village.txt` (957 SUCCESS; Age 6000→5797→0) |

- **S3-A** — world `world_b`, seed `awe_live_stage3_20261122` (2026-11-22); 3 `short_grass`
  placements verified in-world, bounded to `MAX_PLACEMENTS_PER_EVALUATION=2`, cooldown 1200
  ticks; control chunk (−24,−12) clean.
- **S3-D** — 10 movement passes (`utd-8…17`); DIRT + DIRT_PATH placed along the walked route
  (7 `dirt_path` / 4 `dirt` at chunk 187,187); control route clean; ledger + surface persist
  after reload. Two recorded findings (A7 threshold-granularity; A8 agent ends at Y=0) do not
  invalidate the verdict.
- **S3-E** — resource-regeneration actuator placed **133 ore deposits** (127 emerald, 6 gold)
  into the region chunks during live unattended operation. **Limitation:** deposits observed
  only in the first ~1.5 h (cause undetermined). Per-chunk coverage of crystals remains a
  Stage-3 detail; the live placement criterion is satisfied.
- **S3-I** — `village` actuator: registration+dispatch PASS (1,142,725 invocations, all
  `NO_TARGET` with no villagers); trigger PASS (2 villagers → **957 `SUCCESS`**); intended
  output PASS (breeding-age `6000 → 5797 → 0`; stress brake at Age=0). **Limitation:**
  COLLAPSE/TRADE/MIGRATION/SETTLEMENT/PROSPERITY branches **NOT EXERCISED** (thresholds
  unreachable in a HEALTHY region — scope caveat).

### Stage 4 — Persistence, dormancy and lifecycle

| ID | Title | Frozen verdict | Authoritative report | Supporting telemetry / observation |
|---|---|---|---|---|
| S4-C | Persistence vs. initialisation (save-reload) | clean PASS | `COMPREHENSIVE_CAMPAIGN_CONTINUATION/EXPERIMENTS/S4-B_S4-C_persistence.md` | `RAW/S4_pre_restart_*.txt`, `RAW/S4_post_restart_*.txt`, `RAW/S4_pre_shutdown_serverlog_tail.txt` |

- **S4-C** — a save/reload restored the **evolved** state (not re-initialised). **Scope
  limitation:** proven for the single DORMANT region (identity=1) present in `world_run1_s3b`;
  the four-region matrix (GROWING/STRAINED/ANCIENT) that S4-B's full acceptance requires is
  **not** part of this PASS. S4-B remains PARTIAL and is **not** frozen as PASS.

### Stage 5 — Companion integrations and public API

| ID | Title | Frozen verdict | Authoritative report | Supporting telemetry / observation |
|---|---|---|---|---|
| S5-A | JustQuests integration (evaluation + actuation) | clean PASS | `COMPREHENSIVE_CAMPAIGN_CONTINUATION/EXPERIMENTS/S5-A_justquests.md` | `RAW/S5/s5a_justquests.txt` |
| S5-B | Scriptor integration (registration + word execution) | clean PASS | `COMPREHENSIVE_CAMPAIGN_CONTINUATION/EXPERIMENTS/S5-B_scriptor.md` | `RAW/S5/s5b_scriptor.txt` |
| S5-C | Jade tooltip cross-reference | PASS w/ recorded limitation | `COMPREHENSIVE_CAMPAIGN_CONTINUATION/EXPERIMENTS/S5-C_jade.md` | `RAW/S5/s5c_jade.txt` |
| S5-D | Optional-dependency matrix | PASS w/ recorded limitation | `COMPREHENSIVE_CAMPAIGN_CONTINUATION/EXPERIMENTS/S5-D_optional_dependency.md` | `RAW/S5/s5d_dependency_matrix.txt` |
| S5-H | SubstrateSourceRegistry enforcement | clean PASS | `COMPREHENSIVE_CAMPAIGN_CONTINUATION/EXPERIMENTS/S5-H_registry.md` | `RAW/S5/s5h_registry.txt` |

- **S5-A** — all four `utdmod:*` objective types evaluated positive **and** negative;
  completion → `justquests:command` → `utdquest actuate 0.30` → bounded substrate ΔA
  `0.000000→0.003033`; duplicate completion did not re-fire.
- **S5-B** — 4 words registered (`infuse_region`, `tension_response`, `regional`,
  `region_target`); all executed live (infuse `A→0.040524`; tension_response scales ~6× with
  tension; `regional` fizzles on a no-region chunk; `region_target` no-op without a region).
  **Limitation:** `CHUNK_UNLOADED` / `UNREGISTERED_SOURCE` paths are **source-verified only**
  (not exercised live).
- **S5-C** — every Jade field traced DTO→codec→model and matched to independent
  `utdserver chunkinfo/coupling/regions` ground truth on a GROWING (11) and a DORMANT (12)
  region; absent states labelled (`unavailable`/`chunk not loaded`/`uninitialized`/`none`),
  never a fabricated zero. **Limitation:** **L1** — on-screen pixels not captured.
- **S5-D** — optional-dependency matrix **reduced subset C1/C5/C6/C7/C8**: UTD boots and its
  ecology tick runs with any/all companions removed (`Loading` 43/47/46/47 vs baseline 48); no
  crash in any exercised config; the held-out companion integration line is absent
  (gated, not eagerly referenced); C6 provides live "server starts cleanly without Jade".
  **Limitation:** **C2/C3/C4 NOT EXERCISED** (G-14) — the full 8-configuration matrix is not
  complete.
- **S5-H** — 5-tick per-source/per-chunk rate limit enforced **live** (accept → `RATE_LIMITED`
  with server-log WARN → accept after window); `UNREGISTERED_SOURCE` branch source+unit
  verified. **Limitation:** `UNREGISTERED_SOURCE` verified outside live runtime.

---

## 4. Experiments EXCLUDED from the PASS freeze

Excluded because their recorded verdict is **not** PASS (no upgrade performed):

**FAIL (preserved, not frozen as PASS):** `S3-B`, `S3-C`, `S3-G`.
**PARTIAL:** `S3-H`, `S3-J`, `S4-A`, `S4-B`, `S4-F`, `S4-G`.
**INCONCLUSIVE:** `S3-F`, `S4-D`.
**BLOCKED:** `S3-K` (blocked/inconclusive), `S5-E`, `S5-F`, `S5-G`.
**NOT EXERCISED:** `S3-L`, `S4-E`, `S6-A`, `S6-B`, `S6-C`, `S6-D`.

These remain in the campaign as outstanding or failed and are reconciled in
`RECONCILED_MASTER_MATRIX.md`. None is converted to PASS by this freeze.

---

## 5. Evidence integrity and hashes

- `PASS_FREEZE_SHA256.tsv` — SHA-256 of the 35 frozen PASS report/telemetry/screenshot files
  (36 lines incl. header). Paths are relative to `analysis/AWE_LIVE_VALIDATION/`.
- Original evidence is preserved in place; nothing was moved, renamed or rewritten.
- Frozen evidence copies were **not** deleted from their source locations.
- The top-level `analysis/AWE_LIVE_VALIDATION/AWE_LIVE_MANIFEST.sha256` was **not**
  regenerated (campaign incomplete per §11); the batch manifest
  `COMPREHENSIVE_CAMPAIGN_CONTINUATION/CHECKSUMS/manifest.sha256` is preserved unchanged.

## 6. Repository integrity statement

No production Java source was modified. No equation, coefficient, ecological rate, actuator
threshold, default or AWE-7 reference result was changed. No acceptance criterion was altered.
No defect correction was implemented. No known-failed experiment was rerun. Minecraft was not
launched. No historical evidence was deleted or moved and no historical verdict was rewritten.
No Git commit, tag, reset, clean or revert was performed. This package is purely additive
(untracked `analysis/AWE_LIVE_VALIDATION/PASS_FREEZE/`).
