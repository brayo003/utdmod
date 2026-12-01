# OD-10 — AWE-8 Preservation Anomaly: Investigation and Disposition Proposal

Programme: `POST_G_COMPLETION_PROGRAMME — Final Engineering Closure`
Evidence directory: `analysis/FINAL_PRE_LIVE_CLOSURE/`
Baseline HEAD: `6a997755b235f5bd84590bc8d583b8cd8560973e` (branch `main`)
Status: **CAUSE NOT ESTABLISHED — assets unexplained and protected** · Acceptance: **PROPOSAL ONLY (owner decision outstanding)**

Tag legend: `[SRC]` verified in source · `[MEASURED]` executed measurement · `[INFER]` architectural
inference · `[BLOCKED]` owner decision outstanding.

---

## 1. The recorded anomaly

`[MEASURED]` The AWE-8 validation recorded that the repository's `git status` inventory **shrank and
changed composition** during the AWE-8 work. The primary source of truth is
`analysis/AWE8_VALIDATION/ENVIRONMENT_AND_REPOSITORY_STATE.md:24-26`:

- Initial snapshot: **8,775 entries** (`/tmp/awe8-initial-status.txt`).
- Final snapshot: **8,654 entries** (`/tmp/awe8-final-status.txt`).
- Path comparison: **171 initial-only**, **50 final-only** paths.
- Initial asset entries for `mob-ai-tweaks-1.6.4-1.20.4` and two mod JARs are absent from the final
  status; the final status instead shows an untracked `assets/` tree including
  `mobawareness-1.20.4-fabric-1.0.0`.
- **"Cause is not established."** No recovery or change was attempted.
- Original wording: "prevents asserting that the entire tree is unchanged."

`[MEASURED]` A companion record reached the same conclusion:
`analysis/AWE8_VALIDATION/AWE8_PERFORMANCE_AND_GATE_REPORT.md:17` ("Preservation anomaly … Cause is
unknown … Repository preservation cannot be certified as unchanged; the asset delta is unresolved").

---

## 2. Refined path breakdown (reconstructed by the AWE-9 audit)

`[MEASURED]` The AWE-9 preservation audit reconstructed the exact delta from the surviving snapshots
(`/tmp/awe8-initial-status.txt`, `/tmp/awe8-final-status-all.txt`) and recorded it in
`analysis/AWE9_VALIDATION/REPOSITORY_PRESERVATION_REPORT.md:13-21`:

| Direction | Count | Composition |
|---|---:|---|
| **Initial-only** (present at start, gone at end) | 171 | 169 files below `assets/mob-ai-tweaks-1.6.4-1.20.4/`, plus `assets/mob-ai-tweaks-1.6.4-1.20.4.jar`, plus `assets/the-spell-library-1.0.8.jar` |
| **Final-only** (absent at start, present at end) | 50 | 23 paths below `analysis/AWE8_VALIDATION/` (the AWE-8 evidence itself), plus 27 extracted files below `assets/mobawareness-1.20.4-fabric-1.0.0/` |

`[INFER]` The 23 final-only AWE-8 paths are simply the AWE-8 evidence directory, which AWE-8 created.
The genuinely unexplained motion is: (a) the disappearance of the `mob-ai-tweaks` extracted tree, the
`mob-ai-tweaks` JAR and `the-spell-library-1.0.8.jar`; and (b) the appearance of the
`mobawareness-1.20.4-fabric-1.0.0` extracted tree. The earlier ENVIRONMENT note counted "21 final-only
in AWE-8, 29 unexplained"; the AWE-9 reconstruction refines this to 23 + 27 = 50.

---

## 3. What the records do **not** establish

`[MEASURED]` `REPOSITORY_PRESERVATION_REPORT.md:20` is explicit:

> "The status records establish which paths were present in each snapshot, not who or what changed
> them. They do not establish whether these were generated build artifacts, external extraction,
> concurrent user work, or another process."

`[SRC]` Corroborating this, `build.gradle` references **none** of the three affected assets: its only
`assets/` references are the Phase-G companion JARs (`scriptor-1.2.1-1.20.4-fabric-sgd.jar`,
`Jade-1.20.4-fabric-13.3.1.jar`, `architectury-11.1.17-fabric.jar`, `JustQuests-fabric-1.20.4-0.5.3.jar`).
There is no build task that would create or extract `mob-ai-tweaks`, `mobawareness`, or
`the-spell-library`, so a Gradle build is not a supported explanation. `[INFER]`

`[SRC]` Both mod JARs are documented elsewhere as externally obtained artifacts with known identity —
`validation/UTD_MOB_ENHANCEMENT_COMPATIBILITY_AUDIT/EVIDENCE_INDEX.md:14-15`:
`mobawareness-1.20.4-fabric-1.0.0.jar` (396,560 bytes, sha256 `3f0d596d…`),
`mob-ai-tweaks-1.6.4-1.20.4.jar` (363,773 bytes, sha256 `683668a5…`) — and were recorded as "inspected
read-only and not modified" by that audit.

**No cause is claimed.** The four candidate explanations (generated artifact, external extraction,
concurrent user work, another process) remain unadjudicated, and the evidence does not distinguish
them.

---

## 4. Current state of the affected paths

`[MEASURED]` Current `assets/` contents:

```
assets/architectury-11.1.17-fabric/            (+ .jar)
assets/fabric-api-0.97.3+1.20.4.jar
assets/Jade-1.20.4-fabric-13.3.1/              (+ .jar)
assets/JustQuests-fabric-1.20.4-0.5.3/         (+ .jar, incl. META-INF/jars/fabric-permissions-api-0.3.1.jar)
assets/scriptor-1.2.1-1.20.4-fabric-sgd/       (+ .jar)
```

- `assets/mob-ai-tweaks-1.6.4-1.20.4/` — **absent**
- `assets/mob-ai-tweaks-1.6.4-1.20.4.jar` — **absent**
- `assets/the-spell-library-1.0.8.jar` — **absent**
- `assets/mobawareness-1.20.4-fabric-1.0.0/` — **absent**

`[MEASURED]` The `/tmp/awe8-initial-status.txt` and `/tmp/awe8-final-status.txt` snapshots no longer
exist on disk (ephemeral `/tmp`); their contents survive only as summarised in the AWE-8 and AWE-9
reports. The current tree therefore differs from **both** AWE-8 snapshots (later stages added further
untracked evidence; the current status count is 9,441 lines).

`[MEASURED]` The AWE-8 evidence itself is intact and frozen: `analysis/AWE8_VALIDATION/` is present
with its `AWE8_MANIFEST.sha256` (hash `086fbf89f9c172c559f8fb5abf1315f359e04d434eb106397856e9ae0df59141`),
verified unchanged after the AWE-9 test run (`REPOSITORY_PRESERVATION_REPORT.md:30`).

---

## 5. Preservation actions taken

`[SRC]` Consistent with check.txt §13 ("Do not recreate or delete files merely to make inventories
match") and §17 stop condition ("Repository preservation is at risk"):
- No asset, mod JAR or extracted directory was created, deleted, restored, overwritten or moved.
- No historical manifest was rewritten. No `git reset/clean/stash/checkout/branch/commit/push`.
- The anomaly is recorded as an **unresolved preservation exception**, not silently reconciled.

---

## 6. Verdict

`[MEASURED]` The anomaly is **real and documented**: 171 initial-only and 50 final-only paths, of which
the AWE-8 evidence (23) is expected and the remaining asset motion (disappearance of
`mob-ai-tweaks`/`the-spell-library`, appearance of `mobawareness`) is **unexplained**. The cause is
**not established**, and the repository **cannot be certified as unchanged** for those asset paths.
Historical AWE-8 evidence and manifests are intact. This is a **preservation/provenance** item, not an
engineering-correctness item: no production source, test, build file or world state is implicated.

---

## 7. Disposition proposal (owner acceptance required)

**Proposed disposition — "Record as protected, unreconciled asset drift":**

1. Accept the anomaly as a **known, unreconciled asset drift** in the working tree; record it in the
   final report (`REPOSITORY_PRESERVATION.md`) with the path breakdown of §2 and the "cause not
   established" finding.
2. **Do not** recreate, delete or move any asset to make the inventories match (check.txt §13).
3. **Do not** refresh any historical manifest.
4. If the owner requires a fully reconciled tree, that requires an owner-supplied intended asset
   inventory (the two JARs' known identities are in
   `validation/UTD_MOB_ENHANCEMENT_COMPATIBILITY_AUDIT/EVIDENCE_INDEX.md:14-15`); this programme will
   not reconstruct it unilaterally.
5. Note for the future live campaign: the mod JARs relevant to UTD (MobAwareness, Mob AI Tweaks) are
   currently **absent** from `assets/`; any live profile depending on them must re-supply them under
   owner control before B-27.

**Effect on AWE-9 closure (PRE-22):** until the owner accepts, `OD-10` remains **BLOCKED** (investigation
performed, disposition proposed, approval not impersonated), and the AWE-9 gate cannot receive an
unconditional PASS on this item.

**Explicit limitations:** the original `/tmp` snapshots are no longer available; this investigation
relies on the frozen AWE-8/AWE-9 reports. No asset was inspected by content (only presence/absence and
the hashes already recorded by prior audits). No live Minecraft execution occurred.
