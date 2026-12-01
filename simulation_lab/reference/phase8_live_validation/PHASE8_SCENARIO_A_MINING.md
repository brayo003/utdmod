# PHASE 8 SCENARIO A — GENUINE MINING

**Status:** Tested / Passed
**Player:** `UTDProbe` (mineflayer controller, real protocol, survival)
**Site:** quarry box around spawn, chunks `(11,12)` and `(12,12)`, world 200±, y −32…64
**Mode:** `minebox`

---

## 1. Event provenance

| Measurement | Count |
|---|---|
| Blocks broken by the connected player | 320 |
| `PlayerBlockBreakEvents.AFTER` fired | 320 |
| `addMiningTension(...)` accepted | 320 |
| MINING perturbations in `experiment.jsonl` | 320 |

The three counts agree exactly. This is the key control: the substrate was driven by real player
block-break events through the production event handler, not by a test harness calling the
substrate API directly. No perturbation was injected via RCON or commands.

---

## 2. Substrate response per chunk (run 1)

| Chunk | Max activation | Tick | Max memory | Tick | Max field depth | Peak state |
|---|---|---|---|---|---|---|
| `(12,12)` | **1.0489718120713225** | 6210 | **1.3593608601957663** | 6510 | 0.012696648031216076 | STRAINED |
| `(11,12)` | 0.5321095698943696 | 6345 | 0.4553877492355909 | 7405 | 0.008288551084084982 | STABLE at peak |

Observations:

- The primary chunk reached activation > 1.0, i.e. the field is not clamped at 1 in this path.
- Memory overshoots activation (1.359 vs 1.049) and peaks ~300 ticks later — the expected
  storage/integration lag rather than a mirror of activation.
- The neighbour chunk reached roughly half the primary peak, consistent with spatial coupling
  rather than per-chunk isolation.
- `peak_activation` is retained monotonically after the peak and equals the observed maximum in
  both chunks.

---

## 3. Discrete state transition

| Time | Chunk | Old → New | Tension | Tick | Hysteresis field |
|---|---|---|---|---|---|
| 17:09:26 | `(12,12)` | CALM → STRAINED | 0.35123 | 5695 | `STATE_HYSTERESIS=0.08` |
| 17:10:05 | `(12,12)` | STRAINED → CALM | 0.26835 | 6475 | `STATE_HYSTERESIS=0.08` |

The upward crossing occurred just above 0.35 and the downward crossing just above 0.35 − 0.08 =
0.27, which is consistent with a 0.35 entry threshold plus a 0.08 hysteresis band. The loop
CALM → STRAINED → CALM completed under genuine load and then decayed, so the transition is not a
one-way latch.

`src/main/java/com/utdmod/tension/ChunkTensionData.java` owns this classification; no threshold
was edited during Phase 8.

---

## 4. Region formation

```
[REGIONS] Region 1 state=DORMANT size=2 age=5 meanT=0.0430 maxT=0.0640
          varT=0.0004 activeFrac=0.000 meanDepth=0.0012 meanMem=0.0000
          maturity=0.0010 contribution=0.0010 centroid=(11.5,12.0)
```

- First `[REGIONS]` line: 17:08:36.
- Region 1 spans both mined chunks (size 2), centroid exactly between them.
- It formed while mining was still in progress, i.e. adjacency-driven clustering is live, not
  deferred to save time.
- `meanMem=0.0000` at formation with `meanDepth=0.0012` shows depth precedes memory, matching the
  intended slow-memory semantics.

Full state trajectory and identity behaviour are in REGIONAL_IDENTITY_RUNTIME.

---

## 5. Actuator consequences of mining

| Actuator | Outcome observed | Verified in world |
|---|---|---|
| `resource_regeneration` | 90 successful ore placements across the session | 11 sampled blocks verified twice + 6 further samples after restart |
| `settlement_structure` | 1 placement, `SETTLEMENT_MARKER`, `hay_block` at `(198,98,201)` | verified |
| `grass_wear` | `dirt_path` created at `(184,91,200)` inside a mined chunk | verified |
| `particle_visual` | SUCCESS on every evaluated chunk | visual only, not block-verified |

Ore gate evidence (representative):

```
[CAUSAL-CHAIN] Ore crystallization SUCCESS tick=4760 chunk=12,12 pos=(193,-1,200)
               ore=lapis_ore veinSize=1
[CAUSAL-CHAIN] Ore crystallization SUCCESS tick=5360 chunk=12,12 pos=(193,-27,200)
               ore=diamond_ore veinSize=4
[CAUSAL-CHAIN] Ore crystallization SUCCESS tick=6095 chunk=11,12 pos=(177,-18,200)
               ore=emerald_ore veinSize=4
```

Distinct ores (lapis, iron, diamond, emerald, gold) were produced, with varying `veinSize`, so the
actuator is selecting ore type rather than emitting a fixed block. Gate rejections were also
present and dominate raw counts (`gate NOT MET` far exceeds `SUCCESS`), confirming the threshold
path is still restrictive under ordinary load.

---

## 6. What mining did **not** produce

- No STORM: `StormChunks=0` throughout.
- No FRACTURED chunk: `FracturedChunks=0`; maximum activation 1.05 did not reach a fracture
  condition in the observed window.
- No path eligibility: mining-chunk corridor strength was high (6.777e-4) but the mining
  interpretation did not yield an intent that passes the gate (see SCENARIO_B §6 for the
  eligibility matrix).

These are reported as observed absences, not failures — no threshold was altered to force them.

---

## 7. Verdict

**Tested / Passed.** 320 real player breaks produced 320 handler invocations, a >1.0 activation
peak, a monotone-then-decaying memory trace, two completed hysteresis state transitions, live
two-chunk region formation, and verified world mutations (ores, a settlement marker, a worn path)
— all through the production decision path with unchanged constants.
