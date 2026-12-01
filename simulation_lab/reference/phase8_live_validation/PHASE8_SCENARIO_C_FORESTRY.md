# PHASE 8 SCENARIO C — FORESTRY

**Status:** Tested / Passed (with one faithfulness note on the `sapling_tree` label)
**Player:** `UTDProbe`, survival, `diglist` mode
**Site:** grass platform, chunk `(19,12)` and `(20,12)`, y=96

---

## 1. Test setup

A controlled cluster was built with ECN commands, then broken by the real player:

```
setblock 310 96 200 oak_log
setblock 310 97 200 oak_log
setblock 310 98 200 oak_log
setblock 311 96 200 oak_log      ← adjacent to the trunk cell (x+1)
setblock 320 96 200 oak_log      ← isolated, 8 blocks from the cluster
```

Break order: `310,98,200 → 310,97,200 → 310,96,200 → 311,96,200 → 320,96,200`.

All five broke successfully with zero failures (`evidence/forestry.log`, `mined: 5`).

---

## 2. FORESTRY perturbation records

Ten records were emitted (5 `perturbation` + 5 `perturbation_applied`), all with
`perturbation_type = FORESTRY`:

| Tick | Chunk | Position | Detail | Base magnitude | Effective |
|---|---|---|---|---|---|
| 12434 | `(19,12)` | 310,98,200 | `mature_tree` | 0.0085 | 0.025 |
| 12434 | `(19,12)` | 310,97,200 | `sapling_tree` | 0.0055 | 0.015 |
| 12434 | `(19,12)` | 310,96,200 | `sapling_tree` | 0.0055 | 0.015 |
| 12434 | `(19,12)` | 311,96,200 | `sapling_tree` | 0.0055 | 0.015 |
| 12456 | `(20,12)` | 320,96,200 | `mature_tree` | 0.0085 | 0.025 |

Effective magnitude exceeds base magnitude in every case (0.0085 → 0.025 and 0.0055 → 0.015), so
the substrate bridge applies a multiplier rather than passing the raw base value through.

---

## 3. Tree-cut deduplication

The producer-side rule is in `src/main/java/com/utdmod/event/TensionEvents.java` (log branch):

- a log adjacent to a recently broken log within `LOG_DEDUP_TICK_WINDOW` is treated as *the same
  tree*: it receives the reduced perturbation and is recorded as **blocks-mined**, not as a tree
  cut;
- otherwise it is a new tree: full perturbation and one `recordTreeCut()`.

Applied to this run:

| Log | Same tree? | Counted as |
|---|---|---|
| 310,98,200 (first) | no recent log | 1 tree cut |
| 310,97,200 | adjacent | block mined |
| 310,96,200 | adjacent | block mined |
| 311,96,200 | adjacent | block mined |
| 320,96,200 (8 blocks away) | not adjacent | 1 tree cut |

**Result: 5 logs → 2 tree cuts + 3 blocks-mined.** The counter does not inflate 5× for a single
felled trunk, and a genuinely separate tree is still counted separately. This matches the intended
semantics exactly.

---

## 4. Faithfulness note: `sapling_tree` label on mature adjacent logs

Logs 2–4 are mature oak logs of an already-grown tree, yet they carry `detail: "sapling_tree"`.
The cause is visible in source: the "same tree" branch calls
`applyForestryPerturbation(..., matureTree = false)`, and that boolean also selects the detail
string. So `sapling_tree` here means *"non-initial log of the same tree"*, not *"a sapling was
cut"*.

This does not change substrate semantics (the reduced 0.0055 impulse is intended for subsequent
logs), but it is a **misleading telemetry label** and is recorded as a documentation/observability
gap rather than a behavioural defect. It was not changed during Phase 8.

---

## 5. World verification

| Position | Expected | Verified |
|---|---|---|
| 310,98,200 | air | yes (before stop and after restart) |
| 320,96,200 | air | yes (before stop and after restart) |

Both checks passed in both the pre-stop and post-restart assertion sets (14/14 overall — see
SAVE_RESTART_PERSISTENCE).

---

## 6. What forestry did **not** do

- No ecology policy fired: no sapling replanting, no growth acceleration, no visible ecology
  mutation. CLASS D remains deactivated by design.
- No `structuresBuilt` / `firesStarted` counters, which remain unsupported (see
  REGIONAL_IDENTITY_RUNTIME §6).
- Region maturity moved by only ~0.003 per tree cut in this window — forestry is a weak signal
  relative to mining, which is consistent with the 0.0085 vs mining impulse scale.

---

## 7. Verdict

**Tested / Passed** for event provenance, impulse scaling, and dedup counting. One **label
fidelity gap** (`sapling_tree` used for adjacent mature logs) is documented and left unchanged.
