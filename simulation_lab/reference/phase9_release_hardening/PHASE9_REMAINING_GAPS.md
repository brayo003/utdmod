# Phase 9 — Remaining Gaps

**Status:** OPEN register — this file is the release-facing list of what is not proven.
**Artifact:** `utdmod-1.3.jar`, SHA-256 `afb539853c60a34df1ce1b0bdca074d9540f779d07749ee41993ac4edf31d57a`
**Date:** 2026-11-16

A gap is listed here when Phase 9 either did not attempt it or attempted it and could not close
it. A gap is never silently converted into a pass. Severity is about the effect on an
**unconditional 1.3 release**, not about whether the mechanism is believed to work.

---

## 1. Release-blocking gaps (must be closed or explicitly accepted)

| ID | Gap | Status | Why it matters | Remediation |
|---|---|---|---|---|
| G-01 | No real third-party mod integration | **DEFERRED** (offline environment, no third-party JAR/licence review) | The interoperability criterion asks for proof with another mod, not only an API and an example adapter | Install one small third-party Fabric mod (e.g. a crop-growth or HUD mod) in a networked environment; wire the example adapter to its real event; record before/after with integration disabled |
| G-02 | Two simultaneous formed regions not persisted live | **NOT TESTED** | Persistence was proven for one live region at a time; concurrent identity/age/counter persistence is the actual regional-durability claim | Stage two regions in one world, form both, stop/restart, verify both identities and counters |
| G-03 | True live region split/merge not staged | **NOT TESTED** | Split/merge inheritance is unit-tested only; the release claim "regions persist and evolve" is weaker if topology changes are unproven live | Drive a region across a split threshold and a merge threshold with telemetry capture; verify child/parent identity and counters |
| G-04 | Natural-terrain path formation not demonstrated | **NOT TESTED** | Every path was produced on a flat grass platform at y=95; slopes, water, slabs, snow and invalid surfaces were not walked | Run a Baritone or protocol-bot route over natural terrain; verify path eligibility and actuator surface filtering |
| G-05 | `sounds.json` is invalid; all custom UTD sounds are rejected | **CONFIRMED DEFECT** | The client logs `Invalid sounds.json in resourcepack: 'utdmod'`; ritual, ambient and entity sounds do not play | Remove/relocate the top-level `_comment` string (vanilla treats every top-level key as an event object); validate with a resource reload |
| G-06 | `tension_stabilizer` has no item model or texture | **CONFIRMED DEFECT** | Registered item is shown in the creative tab and renders as the missing-model placeholder | Add `assets/utdmod/models/item/tension_stabilizer.json` and a texture (or reuse an existing texture), or remove the item from the creative tab |
| G-07 | Release documentation is not clean | **FAIL** (`PHASE9_DOCUMENTATION_AND_RELEASE_REVIEW.md`) | No install section, no command/API page, stale `docs/INDEX.md`, misleading `START_HERE.md`, no changelog | Add install + command/API docs, archive-banner `START_HERE.md`, refresh the index, add `CHANGELOG.md` |

## 2. Major gaps (should close before calling the build feature-complete)

| ID | Gap | Status | Detail |
|---|---|---|---|
| G-08 | Post-fix per-invocation resource-regeneration timing distribution missing | **NOT TESTED** | The hot vertical scan and hot logging were removed and the direct integration step was measured (median 2.7895 µs), but the actuator's own invocation latency distribution was not instrumented. The 830.7 ms historical tail is not proven gone, only made unlikely by the code change. |
| G-09 | UTD-build MSPT/tick-time percentiles not instrumented | **NOT TESTED** | UTD telemetry exposes TPS/log cadence, not MSPT. Vanilla `/tick query` was available for the comparison server. Add a tick-time sampler to the UTD diagnostics or read `/tick query` during the soak. |
| G-10 | Forced crop-regeneration stress never achieved | **NOT TESTED** | 16 wheat plots at `(690..693, 96, 240..243)` stayed age 0 because regeneration requires `IntentType.RECOVER` or `successionPotential > 0.42`; the stress period exercised mining/block updates instead. |
| G-11 | Formed-region visual/HUD representation not shown | **NOT TESTED** | The graphical session reported `Regions: 0`; region state was observed through chat telemetry, not a player-facing region display. |
| G-12 | UTD-specific memory/GC profile absent | **NOT TESTED** | RSS was sampled for only 4.35 minutes of the 35.5-minute UTD soak (2.18–2.29 GB); no heap, GC-pause or allocation profile was captured. The vanilla comparison sampled the full 30 minutes. |
| G-13 | Sprint-only and alternating walk/sprint corridors not run live | **NOT TESTED** | The ledger uses block distance, so both should deposit the same exposure; headless tests cover the amount selection, but live parity was not measured. |
| G-14 | Route separation across many adjacent corridors not measured live | **NOT TESTED** | One positive and one negative corridor were tested; chunk-local separation is headless-tested only. |
| G-15 | Save-format migration/versioning not tested | **NOT TESTED** | `RegionPersistentState` writes an NBT payload; no downgrade/upgrade or corrupt-file recovery test exists. |
| G-16 | Crash-during-persist atomicity not tested | **NOT TESTED** | Clean stop persistence is proven; a kill during `persistNow` could leave a partially written file (vanilla `SavedData` semantics were relied on). |
| G-17 | Multiplayer concurrency not tested | **NOT TESTED** | All live sessions used one player. Two players walking/mining the same region were not exercised. |

## 3. Minor / disclosed gaps

| ID | Gap | Status | Detail |
|---|---|---|---|
| G-18 | HUD is dense and jargon-heavy | **DISCLOSED** | Overlay shows `Tension`, `Regions`, `Substrate depth`, `Model EXT … [EXTRACTIVE]` and research-observer prose. It obscures a large part of the screen at 854×480. A release HUD should be optional or simplified. |
| G-19 | No human hand-input playtest | **NOT TESTED** | The user explicitly chose not to hand-play; Baritone drove movement/mining while the user observed. Rendering and consequences were validated; human feel, keybinds and framerate were not. |
| G-20 | Dead unregistered mixins remain in source | **DISCLOSED** | `PiglinBrainMixin`, `VillagerEntityTradeMixin`, `CatEntityPhantomMixin`, `EndermanEntityMixin`, `LootTableMixin`, `RaidManagerMixin` are not registered and produce 8 build warnings. Only `SpawnHelperMixin` is active. No runtime effect; delete or document them before a source release. |
| G-21 | Historical Phase 8 termination cause unresolved | **UNRESOLVED, no recurrence** | The Phase 8 log ends mid-tick with no shutdown/exception/OOM/hs_err; Phase 9 ran clean stop/restart cycles and a 35.5-minute soak without recurrence. |
| G-22 | Baritone tab-completer NPE | **THIRD-PARTY** | `BlockOptionalMeta.getManager` NPE on invalid `#mine oak_log 4`; cosmetic, client stayed alive, unrelated to UTD. |
| G-23 | UTD soak RSS window short | **DISCLOSED** | The sampled window covers 4.35 minutes, not the full soak. The full-soak statement is limited to tick cadence and "Can't keep up" events. |
| G-24 | Exploration is session-scoped, not persisted | **BY DESIGN** | First-entry-per-chunk is intentionally per session; teleport destinations are suppressed. This is documented, not a defect, but it means a restart re-arms exploration for already-seen chunks. |
| G-25 | Nether/End regional persistence not exercised | **NOT TESTED** | The persistence validation was overworld-only. |

## 4. What is *not* a gap

For balance, these were closed in Phase 9 and should not appear as open items:

- movement corridor/road failure from Phase 8 (G10); replaced by the traversal ledger and a
  live two-pass path (`PHASE9_MOVEMENT_LIVE_VALIDATION.md`);
- regional durability (Phase 8 G10 FAIL); re-tested live and PASS
  (`PHASE9_REGIONAL_RUNTIME_VALIDATION.md`);
- forestry four-log over-count; fixed and re-validated live and graphically
  (`PHASE9_FORESTRY_TELEMETRY.md`, `PHASE9_GRAPHICAL_CLIENT_VALIDATION.md`);
- fire and structure counters; implemented with next-tick confirmation
  (`PHASE9_EVENT_PRODUCERS_AND_EXPLORATION.md`);
- headless suite (723 tests, 0 failures) and gate scripts (16/16, 28/28, 14/14, Phase 3 clean).

## 5. Exit criteria for removing the conditional verdict

1. G-05 and G-06 fixed in a rebuilt JAR; headless suite and gates re-run; new hash recorded.
2. G-07 documentation set added and `START_HERE.md` archived.
3. G-01, G-02 and G-03 staged live with telemetry and independent verification.
4. G-04 run on natural terrain.
5. G-08/G-09 instrumented so the performance claim is a distribution, not a code-review claim.

Until then the release verdict remains **CONDITIONAL**.
