# OD-09 — AWE-3 Historical Guard: Disposition Proposal

Programme: `POST_G_COMPLETION_PROGRAMME — Final Engineering Closure`
Evidence directory: `analysis/FINAL_PRE_LIVE_CLOSURE/`
Baseline HEAD: `6a997755b235f5bd84590bc8d583b8cd8560973e` (branch `main`)
Status: **DRIFT — NOT A REGRESSION** · Acceptance: **PROPOSAL ONLY (owner decision outstanding)**

Tag legend: `[SRC]` verified in source · `[TEST]` verified by an automated test · `[MEASURED]` executed
measurement · `[INFER]` architectural inference · `[BLOCKED]` owner decision outstanding.

---

## 1. What "the AWE-3 historical guard" is

`[SRC]` The guard is the set of **stage-scoped historical regression assertions** embedded in the AWE-3
evidence harness at
`simulation_lab/reference/java/com/utdmod/reference/environment/Awe3Evidence.java`.
They are not a runtime feature; they run only when the AWE-3 evidence programme is executed. Three
assertions form the guard:

| Check | Assertion | Source |
|---|---|---|
| `C11_awe2_regression.production_sources_unchanged` | `EnvironmentalProcess.java`, `EnvironmentalScheduler.java` still hash-match `analysis/AWE2_MANIFEST.sha256` | `Awe3Evidence.java:533-537` → `manifestUnchanged` (`:1119-1139`) |
| `C12_awe25_regression.production_sources_unchanged` | `SuccessionProcess.java`, `SuccessionState.java` still hash-match `analysis/AWE25_MANIFEST.sha256` | `Awe3Evidence.java:567-571` → `manifestUnchanged` |
| `C13_persistence.no_new_nbt_keys` | `LocalEcologyState.toNbt()` exposes **exactly** the key set `[dist, env, envtick, s, tick, type]` | `Awe3Evidence.java:615-617, 652-653` |

`manifestUnchanged` (`[SRC]`, `Awe3Evidence.java:1119-1139`) reads the named historical manifest,
and for each listed production file returns `false` if the file is absent or its current SHA-256
differs from the recorded value. `C13` instead compares an **inline literal** key list against the
live NBT key set.

### Related but distinct guard (production-source contract)

`[SRC]` The reference simulator also carries a separate **production-source contract** guard:
`simulation_lab/reference/contract/source_hashes.txt` (34 pinned files) verified by
`ContractVerifier.verify(...)` (`simulation_lab/reference/java/com/utdmod/reference/contract/ContractVerifier.java`),
which calls `System.exit(2)` ("Refusing … production source contract changed") from
`Phase3Verification`, `ReferenceMain`, `PathParityHarness`, `PersistenceVerifier`,
`EventPathwayVerifier`, `ProductionParityHarness`, `RegionParityHarness` and `ExperimentFramework`.
This guard predates AWE-3 (introduced in the Phase-1 reference simulator, then 30 sources). It is
reported separately in §7 because it also currently reports a mismatch, for a **different** reason.

---

## 2. What the guard was intended to protect

`[SRC]` AWE-3 ("endogenous substrate coupling", see `analysis/AWE3_SOURCE_ATTRIBUTION.md`) added the
ecological source `G_endogenous` to the substrate derivative. The guard is a **historical provenance
checkpoint**: it asserts that AWE-3 itself altered nothing in the *earlier* stages it depends on —

- the AWE-2 environmental process (`EnvironmentalProcess`, `EnvironmentalScheduler`),
- the AWE-2.5 succession process (`SuccessionProcess`, `SuccessionState`),
- the AWE-2.5 persistence **schema** (the exact `LocalEcologyState` NBT key set).

In other words, it freezes the AWE-2 / AWE-2.5 / Phase-3 baseline at AWE-3 time so a later reader can
prove AWE-3 was additive. This is exactly the "historical provenance checkpoint" role named in
check.txt §13. `[INFER]`

At AWE-3 closure the guard passed: `analysis/AWE3_VALIDATION/SUMMARY.txt` records
`checks=37 failures=0 verdict=PASS`, and `checks.csv:21-28` records `C11/C12…production_sources_unchanged = PASS`
and `C13_persistence.no_new_nbt_keys = PASS, "[dist, env, envtick, s, tick, type]"`. `[SRC]`

---

## 3. Which historical hashes it records

`[SRC]` The guard records hashes from two frozen historical manifests plus one inline list:

- `analysis/AWE2_MANIFEST.sha256` — 22 entries. The two the guard reads:
  - `c6c8da0d1e9138f9c2ee3d3bb24e0ed72b6b58e7d1fc1aea749268232315eb92  src/main/java/com/utdmod/environment/EnvironmentalProcess.java`
  - `d980bccb0615c0e5d42cb79842da43380b6806491c6f505938d7ebfe96efc045  src/main/java/com/utdmod/environment/EnvironmentalScheduler.java`
- `analysis/AWE25_MANIFEST.sha256` — 28 entries. The two the guard reads:
  - `8656afd5f3efb5d68edea9a5f311878b6a44f99d96dc3eeee673c953aa52d2d8  src/main/java/com/utdmod/ecology/SuccessionProcess.java`
  - `05d0d2de6b9a92950506497ce10705815af420c0ac30302b4c1f22eb35e73c19  src/main/java/com/utdmod/ecology/SuccessionState.java`
- inline literal (C13): `[dist, env, envtick, s, tick, type]`.

Both manifests are **untracked in Git** (`??`), as are the four guarded production files: this
baseline exists only as manifest text, not as a committed tree. `[SRC]`

---

## 4. Which later source changes caused its current status

`[MEASURED]` Running the guard against the current tree yields **`checks=37 failures=2`** (recorded at
`analysis/AWE7_VALIDATION_REPORT.md:121-132` and `analysis/AWE6_VALIDATION_REPORT.md:242-259`). Two
checks fail, both caused by *later, documented* stages — never by AWE-3:

### 4.1 `C12_awe25_regression.production_sources_unchanged` — FAIL

`[MEASURED]` Current `SuccessionProcess.java` hash is
`3205be098a5205006592b2388d388839bcac11fc595cae011d39b0a532734b96`, which differs from the AWE-2.5
pin `8656afd5…`. (`SuccessionState.java` still matches `05d0d2de…`; `C11` still passes.)

Cause: **AWE-4** added a documented 6-argument overload of `SuccessionProcess.step(...)` accepting
neighbour propagule pressure. `[SRC]`
- `analysis/AWE4_INTEGRATION_MODEL.md:12` documents the overload.
- `analysis/AWE4_VALIDATION_REPORT.md:210` records `AWE25_MANIFEST.sha256 | 24/28 OK | … SuccessionProcess.java …`.
- `analysis/AWE4_MANIFEST.sha256:28` re-pins the file at the **new** hash `3205be09…` — identical to
  the current working hash.
- `analysis/AWE1_INITIALIZATION/AWE_PROGRAM_STATUS.md:434-435` states the guard "has been modified"
  for exactly this reason.

### 4.2 `C13_persistence.no_new_nbt_keys` — FAIL

`[MEASURED]` `C13`'s inline assertion encodes the **AWE-2.5** schema. **AWE-6** added a migration
marker key: `LocalEcologyState.KEY_TIME_BASE = "tbase"` (`[SRC]`, `LocalEcologyState.java:182,193`,
written in `toNbt()`). The live key set is therefore no longer
`[dist, env, envtick, s, tick, type]`. `[SRC]`
- `analysis/AWE6_VALIDATION_REPORT.md:242-259` documents the `tbase` purpose, bounds, default,
  migration, copy/reset and continuation tests, and explicitly states the C13 assertion "encodes the
  AWE-2.5 schema, which AWE-6 is chartered to extend."
- `analysis/AWE6_VALIDATION_REPORT.md:269` records `AWE2_MANIFEST.sha256 | 18/22 | status file,
  LocalEcologyState.java (tbase), …`.

All 35 other AWE-3 checks pass, **including every behavioural check** (`[MEASURED]`, per the AWE-6/AWE-7
reports). The guard was neither edited nor its evidence refreshed.

---

## 5. Are those changes legitimate and independently evidenced?

`[MEASURED]` **Yes.** For each failing assertion there is an independent, later, frozen manifest that
re-pins the changed artifact at its current hash, plus a stage report documenting the change:

| Failing check | Later stage | Independent evidence that the change is legitimate |
|---|---|---|
| C12 (SuccessionProcess) | AWE-4 | `AWE4_MANIFEST.sha256:28` pins `3205be09…` (= current); `AWE4_INTEGRATION_MODEL.md`; `AWE4_VALIDATION_REPORT.md:210` |
| C13 (`tbase`) | AWE-6 | `AWE6_IMPLEMENTATION_REPORT.md`; `AWE6_VALIDATION_REPORT.md:242-259,269`; `LocalEcologyState.java:182,193` |

No behaviour is asserted to have changed: AWE-7 re-verification produced a byte-identical numerical
digest, and the AWE-6 report records a row-level AWE-2.5 rerun supporting "no dynamical behaviour
changed". `[MEASURED]`

---

## 6. Does the guard remain useful as a historical provenance checkpoint?

`[INFER]` **Yes, as a frozen historical record — not as a living invariant.**
- Its value is that it immutably documents the AWE-2 / AWE-2.5 / AWE-2.5-schema baseline as it stood
  at AWE-3, so the additive nature of AWE-3 can still be demonstrated.
- Its assertions are **stage-scoped**: C12 and C13 encode "no *later* stage may change AWE-2.5
  artifacts", which the programme's own roadmap explicitly contradicts (AWE-4 and AWE-6 were
  chartered to extend those very artifacts). A stage-scoped "nothing later changed" assertion cannot
  remain green indefinitely without either weakening it or freezing all downstream work.
- Therefore the correct disposition is **not** to make it pass, but to record it as a superseded
  stage checkpoint whose two non-behavioural failures are explained by later stages.

---

## 7. Related production-source contract guard — current status

`[MEASURED]` The separate `source_hashes.txt` / `ContractVerifier` guard also reports a mismatch.
Current working-tree hashes vs the manifest pins:

| File | Manifest pin (`source_hashes.txt`) | Current working-tree hash |
|---|---|---|
| `RegionManager.java` | `78cf6b17…` | `32f4d75b…` |
| `TensionManager.java` | `a5400c95…` | `cb270c99…` |
| `TensionServerTick.java` | `186e2e6b…` | `704c4f61…` |
| `ChunkTensionData.java` | `bbe7648c…` | `1c85a629…` |
| `SubstrateState.java` | `b0c11dc6…` | `c641f55e…` |

`[SRC]` All five files show `" M"` in `git status`; `source_hashes.txt` is itself untracked (`??`).
For four of the five, the hash differs from **both** the manifest pin **and** the HEAD-committed hash
(for `TensionManager.java`, HEAD equals the manifest pin but the working tree differs) — i.e. the
divergence is **working-tree drift** from the bounded-work remediation (A5/A6/A7/D), against a
manifest generated at an earlier tree state. It is not a committed regression, and the manifest must
not be rewritten. `[MEASURED]`

This guard is recorded here for completeness. Its disposition is also an owner item (a refresh is
gated by `refreshReferenceContract` requiring `-PconfirmContractRefresh=true`, which this programme
must not run unilaterally). `[BLOCKED]`

---

## 8. Verdict: genuine regression or historical-source drift?

`[MEASURED]` **Historical-source drift.** Both failures are (a) non-behavioural, (b) explained by
later stages that were explicitly chartered to change those artifacts, and (c) evidenced by frozen
later manifests. Every behavioural AWE-3 check still passes. There is **no evidence of a regression**
in substrate, succession, environmental or persistence behaviour attributable to AWE-3.

Accepted restriction honoured: **no historical hash was rewritten to force a pass.** Neither
`AWE2_MANIFEST.sha256`, `AWE25_MANIFEST.sha256`, `source_hashes.txt`, the `Awe3Evidence` C13 literal,
nor the harness itself was modified. `[SRC]`

---

## 9. Disposition proposal (owner acceptance required)

**Proposed disposition — "Freeze as historical checkpoint; do not refresh":**

1. Treat the AWE-3 `C11/C12/C13` guards as a **frozen historical provenance checkpoint**, not a live
   pass/fail gate. Record that AWE-3 reports `checks=37 failures=2` against the current tree and that
   both failures are stage-scoped (AWE-4 overload; AWE-6 `tbase`).
2. **Do not** rewrite `AWE25_MANIFEST.sha256`, the C13 key literal, or the harness. **Do not**
   weaken, skip or refresh any historical manifest. (Consistent with check.txt §13 and §17 stop
   condition "Historical evidence would need to be rewritten to obtain a passing result".)
3. Keep the guard executable so its provenance value is preserved; document in the final report that
   its two non-behavioural failures are expected and explained.
4. Separately disposition the production-source contract guard (§7): keep `source_hashes.txt`
   unmodified; if the owner later wants a green contract run, that refresh must be an explicit,
   recorded owner decision via `refreshReferenceContract -PconfirmContractRefresh=true` — outside
   this programme.

**Effect on AWE-9 closure (PRE-21):** until the owner accepts, `OD-09` remains **BLOCKED** (proposal
prepared, approval not impersonated), and the AWE-9 gate cannot receive an unconditional PASS on this
item.

**Explicit limitations:** no live Minecraft run; no historical manifest refreshed; no source file
modified. Only hash comparisons and document inspection were performed.
