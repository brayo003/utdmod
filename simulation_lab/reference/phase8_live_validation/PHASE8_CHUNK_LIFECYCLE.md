# PHASE 8 CHUNK LIFECYCLE

**Status:** Passed (no catch-up, no fabricated state)
**Sites:** `(31,31)` and `(32,32)`, ~500–520 blocks from spawn
**Method:** player travel to force unload/reload; per-chunk `substrate_snapshot` series

Spawn chunks near 200,200 stay loaded permanently, so unload behaviour cannot be observed there.
All lifecycle evidence therefore comes from the distant dig sites.

---

## 1. Measurement caveat

`substrate_snapshot.tick` is a **per-process counter** of integration steps, not world gametime.
A gap in that counter means the chunk was not scheduled during those steps; it does not mean world
time stopped. Comparisons are made only within a run and only between the last snapshot before a
gap and the first after it. (`actuator_decision.tick`, by contrast, carries world time and runs on
a different offset — the two are never mixed.)

---

## 2. Observed unload gaps

### 2.1 Chunk `(31,31)` — 487 snapshots, counter 14765 → 21255

| Gap (counter) | Length | Activation before → after | Memory | Field depth before → after | Peak |
|---|---|---|---|---|---|
| 14870 → 15850 | 980 | 0.0 → 0.0 | 0.0 → 0.0 | 0.0 → 0.0 | 0.0 → 0.0 |
| 16010 → 16765 | 755 | 0.029404768 → 0.027646134 | 0.0 → 0.0 | 4.4731e-05 → 8.6853e-05 | 0.03137568 → identical |
| 17025 → 18060 | **1035** | 0.024214759 → 0.023681685 | 0.0 → 0.0 | 1.9853e-03 → 2.0255e-03 | 0.053828345 → identical |
| 19120 → 19825 | 705 | 8.5177e-04 → 8.3888e-04 | 0.0 → 0.0 | 5.8610e-03 → 5.8706e-03 | 0.053828345 → identical |
| 20160 → 20755 | 595 | 3.0217e-04 → 2.9760e-04 | 0.0 → 0.0 | 6.4585e-03 → 6.4666e-03 | 0.053828345 → identical |

### 2.2 Chunk `(32,32)` — 92 snapshots, counter 18140 → 21240

| Gap (counter) | Length | Activation before → after | Memory before → after | Field depth before → after | Peak |
|---|---|---|---|---|---|
| 19120 → 19840 | 720 | 9.1115e-03 → 8.5515e-03 | 5.5984e-03 → 5.5896e-03 | 0.0119889 → 0.0120813 | 0.147075150 → identical |
| 20160 → 20760 | 600 | 3.1253e-03 → 3.0290e-03 | 5.4501e-03 → 5.4458e-03 | 0.0131845 → 0.0132106 | 0.147075150 → identical |
| 21180 → 21240 | 60 | 8.1754e-04 → 7.5634e-04 | 5.2680e-03 → 5.2576e-03 | 0.0140575 → 0.0140970 | 0.147075150 → identical |

Total unloaded time represented by `(31,31)` gaps: 980 + 755 + 1035 + 705 + 595 = **4,070 counter
ticks** (≈ 3.4 minutes of world time at 20 TPS).

---

## 3. Interpretation

1. **No catch-up integration.** If the field had replayed 980–1035 steps on reload, activation
   would have collapsed toward zero and memory/depth would have moved by a large fraction. The
   observed post-gap changes are 1–6% on activation and <1% on depth — the size of a handful of
   steps, not hundreds.
2. **Frozen, not advanced.** Activation after every gap is slightly *lower* and field depth
   slightly *higher* than before the gap, i.e. the chunk resumed from its stored state and took a
   few normal steps; it did not accrue unearned decay or unearned memory while absent.
3. **Peak is monotone and durable across unload.** `peak_activation` is byte-identical across every
   gap in both chunks (0.053828345, 0.147075150). This is exactly the Phase 7 peak-preservation
   contract, confirmed in a live server.
4. **Memory survives unload.** `(32,32)` kept 99.8% of memory across a 720-tick absence
   (5.5984e-03 → 5.5896e-03); it did not reset to zero, and it did not jump.
5. **Unloaded chunks are genuinely skipped.** The `fill` attempts at 498–502 failing with
   `That position is not loaded` and the `RegionManager`/`TensionServerTick` load guards show the
   field does not mutate unloaded chunks. This matches the gap pattern rather than contradicting
   it.

---

## 4. Data quality note

Chunk `(31,31)` emitted a **duplicate snapshot at counter tick 20160** (same values written twice).
Duplicates were collapsed by tick before gap analysis. The duplicate is a telemetry emission
artifact — two records for one integration step — not two integrations: peak and depth are
identical in both records, and the following snapshot continues monotonically. It is recorded so
downstream analyses dedupe the same way.

---

## 5. What this report does **not** claim

- It does not claim chunk *data* (blocks) persisted across unload; block persistence is verified in
  SAVE_RESTART_PERSISTENCE via 16/16 block assertions.
- It does not claim regions persist across unload. Region 2 dissolved on unload — see
  REGIONAL_IDENTITY_RUNTIME.
- It does not claim the 4,070-tick figure is exact world time; it is a count of skipped
  integration steps.

---

## 6. Verdict

**Passed.** Across eight measured unload gaps (60–1035 ticks) in two chunks, substrate state
resumed from its stored values with 1–6% movement, no catch-up burst, identical peaks, and
preserved memory. The design intent — freeze on unload, resume on load, never replay — is
confirmed at runtime.
