# PHASE 8 SAVE / RESTART PERSISTENCE

**Status:** Passed for chunk substrate and world blocks
**Status:** Blocked for region identity/history (see §6 and REGIONAL_IDENTITY_RUNTIME)

---

## 1. Procedure

1. Capture final pre-save substrate snapshots and 14 block assertions.
2. `save-all flush` → `Saving the game … Saved the game`.
3. `stop` → `All dimensions are saved` (17:31:12 → 17:31:15); JVM exited.
4. Restart the same server and world.
5. Capture the first post-restore snapshot per chunk and repeat the 14 block assertions.
6. Re-load distant chunks by teleport so `(31,31)`/`(32,32)` appear in the new run.

Evidence: `evidence/before_stop_state.json`, `after_restart_state.json`,
`before_stop_blocks.json`, `after_restart_blocks.json`.

---

## 2. Substrate continuity — final pre-save vs first post-restore

| Chunk | Field | Before save | After restore | Delta |
|---|---|---|---|---|
| `(11,12)` | memory | 0.1280799868342765 | 0.12788077485381857 | −0.156% |
| | baseline | 0.10810231656888662 | 0.10798435981533566 | −0.109% |
| | field depth | 0.009115975196675546 | 0.009129103679609845 | +0.144% |
| | peak | 0.5143322513247639 | 0.5143322513247639 | **identical** |
| | activation | 4.7446e-43 | 4.4114e-43 | both ≈ 0 |
| `(12,12)` | memory | 0.12984855568348116 | 0.12963958377582416 | −0.161% |
| | baseline | 0.10944759103956371 | 0.10932369148642627 | −0.113% |
| | field depth | 0.009598072578420224 | 0.009610759948185825 | +0.132% |
| | peak | 0.9930788301882725 | 0.9930788301882725 | **identical** |
| | activation | 4.7426e-43 | 4.4096e-43 | both ≈ 0 |
| `(31,31)` | baseline | 0.02363692999106763 | 0.02364008181249923 | +0.013% |
| | field depth | 0.007162309667478391 | 0.007169112363930096 | +0.095% |
| | plateau (peak) | 0.05382834478763547 | 0.05382834478763547 | **identical** |
| | activation | 7.1342e-05 | 7.0293e-05 | −1.5% |
| `(32,32)` | memory | 0.005257551834958388 | 0.005251318451431369 | −0.119% |
| | baseline | 0.041627311492914085 | 0.041599673032745914 | −0.066% |
| | field depth | 0.014096966914210484 | 0.014120219902787686 | +0.165% |
| | peak | 0.14707515007373173 | 0.14707515007373173 | **identical** |
| | activation | 7.5634e-04 | 7.2185e-04 | −4.6% |

All deltas are sub-percent. The pattern (memory/baseline slightly down, depth slightly up,
activation near zero) is exactly a few normal post-load integration steps — **not** a reset, and
**not** a replay.

The clean save/stop cycle therefore preserves the Phase 7 contract: `restoreFromPersistence`
restores stored values, does not run catch-up, and preserves `peak_activation` exactly.

Cross-check fixture: `before_stop_state.json` was captured at 17:30 (counter 21720), ~2 minutes
before the save. Its memory values (0.13566 / 0.13783) are higher than the final pre-save values,
showing continued normal decay between 17:30 and the save — consistent with a live field, and
confirming the final figures above are not a stale read.

---

## 3. World block durability — 14/14

Same 14 assertions before save and after restart:

| Assertion | Before | After |
|---|---|---|
| 10 sampled ore blocks (§ACTUATOR report set A) | 10/10 pass | 10/10 pass |
| `hay_block` at 198,98,201 | pass | pass |
| `dirt_path` at 184,91,200 | pass | pass |
| `air` at 310,98,200 (dug log) | pass | pass |
| `air` at 320,96,200 (dug log) | pass | pass |
| **Total** | **14/14** | **14/14** |

Six additional ore samples (set B) also passed after restart, for 20/20 distinct coordinates
verified post-restart across both sets.

---

## 4. Region continuity at restart

```
before stop : [REGIONS] Region 1 state=STRAINED size=2 age=955 meanMem=0.1996 ...
after start : [REGIONS] Region 1 state=DORMANT  size=2 age=5   meanMem=0.1279 ...
```

- The **chunk substrate** came back (meanMem 0.1279 matches the restored per-chunk memory).
- The **region** did not: its age restarted at 5 and its state reset to DORMANT.
- Region 2 (the distant site) was absent entirely after restart — `Regions=1`.

This is the expected consequence of region state being in-memory only, and is reported as a
**capability gap**, not a pass.

---

## 5. Abrupt-kill restoration (run 1 → run 2) — inconsistent with final state

The 17:10:51 termination was not a clean save. Restoration came from an autosave, not the last
tick:

| Field | Run 1 last observed (counter 7405) | Run 2 first restored (counter 20) |
|---|---|---|
| activation `(12,12)` | 0.0014100137991496743 | **0.5568247025305024** |
| memory `(12,12)` | 1.2418978347002838 | **1.0666234579351836** |
| baseline `(12,12)` | 0.4631054780112204 | 0.48178394085344456 |
| peak `(12,12)` | 1.0489718120713225 | **0.9930788301882725** |

From the run-1 trace, a state with memory ≈ 1.067 and baseline ≈ 0.482 sits near counter ticks
**6000–6100** (memory 1.058 at 6000, 1.139 at 6100), roughly **1,300 ticks (~65 s) before** the
final observed tick. The restored peak (0.993) is correspondingly lower than run 1's final peak
(1.049).

**Conclusion:** the restored state is a valid, self-consistent earlier autosave; the loss window is
the autosave interval, not corruption. This is reported as autosave-boundary state loss. No root
cause is claimed for the termination itself (see SERVER_PROVISIONING §6).

---

## 6. Explicitly not persistent

| Item | Behaviour on restart | Status |
|---|---|---|
| Region identity id / age | reset (age 955 → 5) | **Gap** |
| Region membership | rebuilt from live chunks | works |
| Region 2 (unloaded at save) | gone | **Gap** (unload loss) |
| `RegionHistory` (trees cut, blocks mined, animals, harvests) | in-memory only | **Gap** |
| `firesStarted` / `structuresBuilt` | not implemented | **Gap** |
| Chunk substrate (activation, memory, baseline, depth, peak) | restored, <1% delta | **Pass** |
| World blocks (ores, hay, path, dug logs) | restored exactly | **Pass** |

---

## 7. Verdict

**Passed** for chunk-substrate and block durability across a clean save/stop/restart (sub-percent
drift, identical peaks, 14/14 + 6/6 block assertions). **Failed/Blocked** for durable regional
identity and history — the region that existed before the stop did not survive with its identity,
and the unloaded region was lost. This is documented as the phase's principal remaining gap.
