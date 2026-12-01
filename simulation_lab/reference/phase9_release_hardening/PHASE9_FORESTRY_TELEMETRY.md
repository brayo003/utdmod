# Phase 9 — Forestry Telemetry

**Status:** PASS (live-verified)
**Defect:** mature logs from the same tree were labelled `sapling_tree`
**Files:** `TensionEvents.java`, `ResearchPerturbationBridge.java`

---

## 1. Defect and cause [measured from source]

The forestry handler deduplicated logs that belonged to an already-seen tree, but then called:

`applyForestryPerturbation(..., matureTree=false)`

The `matureTree` boolean was reused as the telemetry detail label. Consequently every
same-tree log was labelled `sapling_tree`, even when it was a mature trunk block. The
misclassification was in semantic labelling, not in the dedup count itself.

## 2. Correction

- The impulse class and the semantic label are now separate arguments.
- The first mature-tree log: reduced/qualified as before, label `mature_tree`.
- Same-tree logs: keep the reduced impulse class, label `felled_log`.
- Dedup window expanded from **10 to 200 ticks**. The 10-tick window was shorter than ordinary
  sequential chopping of a four-block trunk, so a single tree was counted as four.
- Underlying event counts were not altered to make the report look better.

## 3. Live test

A four-log oak pillar was created on the disposable server and chopped in ordinary survival
sequence (`y=98, 97, 96, 95`).

| Observation | Before fix | After fix |
|---|---:|---:|
| Region `trees` counter | **4** | **1** |
| Mined counter change | — | +3 (87 → 90) |
| First log label | `sapling_tree` | **`mature_tree`** |
| Same-tree log labels | `sapling_tree` | **`felled_log`** (3 events) |

Measured perturbation records after the fix:

| Tick | Position | Detail | Magnitude |
|---:|---|---|---:|
| 770 | `520,98,502` | `mature_tree` | 0.025 base |
| 830 | `520,97,502` | `felled_log` | 0.015 base |
| 890 | `520,96,502` | `felled_log` | 0.015 base |
| 950 | `520,95,502` | `felled_log` | 0.015 base |

The region counter incremented once, and the semantic labels distinguish the mature-tree event
from the three subsequent same-tree logs.

## 4. Regression tests [measured]

- `ResearchClassificationTest` — mature tree vs sapling/leaf classification and labels.
- `EventMagnitudeTest` — forestry impulse magnitudes and dedup behavior.
- Full suite: 723 tests / 104 classes / 0 failures.

## 5. Limitations

- Dedup uses a 200-tick same-tree window plus adjacency evidence. Two genuinely separate trees
  chopped within the window at nearby coordinates could be merged; the live test covered a
  single four-log pillar, not a dense grove.
- Multi-player attribution and partial tree removal are covered by tests, not by a live
  multi-client scenario.
- The 200-tick window is a heuristic tuned to ordinary sequential chopping, not a universal
  tree-segmentation algorithm.

## 6. Measured evidence vs interpretation

**Measured:** the before/after region counters, perturbation labels and positions, block-break
sequence, and tests.

**Interpretation:** the claim that the label now describes the object being attributed. The live
single-tree case supports it; the dense-grove limitation is stated rather than hidden.

## 7. Evidence

- `evidence/logs/forestry_tree2.log`
- `evidence/reports_meta/forestry_exploration_perturbations.jsonl`
- `evidence/logs/regions_after_forestry2.log`
- server experiment log excerpt in the evidence package
