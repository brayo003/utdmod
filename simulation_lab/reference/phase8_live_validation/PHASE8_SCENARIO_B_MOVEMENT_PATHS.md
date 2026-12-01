# PHASE 8 SCENARIO B — MOVEMENT AND PATH FORMATION

**Status:** Tested / **Negative result** (no path eligibility reached)
**Player:** `UTDProbe`, survival, on a constructed grass walkway
**Site:** 200-block grass platform at y=95/96, chunks `(14,12)` … `(19,12)`

This scenario deliberately attempts to satisfy the grass-wear gate through locomotion alone. It
**did not** reach eligibility. The negative result is reported as-is; no threshold was lowered and
no impulse coefficient was raised to manufacture a pass.

---

## 1. Test setup

```
fill 230 95 199 300 95 201 minecraft:grass_block     (213 blocks)
fill 230 96 199 300 100 201 minecraft:air
```

Two locomotion patterns, both with real client physics:

| Segment | Pattern | Duration | Distance / turns |
|---|---|---|---|
| 1 | straight walk, `+X` | 17 s recorded (18 s commanded) | **73.0 blocks**, then left the platform edge (y 96→87→82, position unloaded) |
| 2 | paced sprint, alternating at x∈[232,260] | 90 s | 16 direction reversals |

Mode `walkline` used `survival` (not creative) specifically so movement impulses are not skipped.

---

## 2. Perturbations accepted

| Detail | Count |
|---|---|
| `walk` | 343 (340 in the walkway chunks, 3 elsewhere/boundary) |
| `sprint` | 1766 |
| **Total MOVEMENT** | **2109** (run 2 aggregate) |

Per chunk for the 340 walkway-walk sample:

| Chunk | Walk perturbations |
|---|---|
| `(14,12)` | 38 |
| `(15,12)` | 73 |
| `(16,12)` | 74 |
| `(17,12)` | 73 |
| `(18,12)` | 76 |
| `(19,12)` | 6 |

The drop to 6 in `(19,12)` is a boundary artifact: the walk overshot the 300-block platform edge
(recorded position x≈304, y falling 96→87), so the bot left the walkway and the run ended with the
entity outside loaded terrain. Only the tail of the run reached `(19,12)`.

Movement amounts came from `TensionServerTick` (`walk 0.0015`, `sprint 0.0022`) with no override;
creative and spectator movement is skipped by design, which is why survival mode was mandatory.

---

## 3. Grass-wear gate readings

Corridor strength is `(Σ |T_neighbor − T_center|) / 4`; eligibility requires corridor strength
≥ `1e-6` **and** road formation tendency ≥ `0.45` (plus intent rules).

| Chunk | Max `corridor_strength` | Max `road_formation_tendency` | Max activation |
|---|---|---|---|
| `(14,12)` | 2.789e-07 | 2.994e-03 | 0.01995 |
| `(15,12)` | 5.291e-07 | 2.791e-03 | 0.01857 |
| `(16,12)` | 6.670e-07 | 1.971e-03 | 0.01313 |
| `(17,12)` | 4.494e-07 | 1.238e-03 | 0.00825 |
| `(18,12)` | 2.325e-07 | 1.261e-03 | 0.00840 |
| `(19,12)` | 1.523e-07 | 7.750e-04 | 0.00517 |
| `(19,13)` | 4.173e-08 | 3.823e-04 | 0.00255 |
| `(20,12)` | 1.153e-07 | 6.410e-04 | 0.00427 |
| `(21,12)` | 3.188e-08 | 2.878e-04 | 0.00192 |

- Corridor strength peaked at **6.67e-07**, i.e. **~0.67× the 1e-6 gate** — never reaching it.
- Road formation tendency peaked at **2.99e-03**, i.e. **~0.0066× the 0.45 gate** — two orders of
  magnitude short.
- Peak activation stayed below 0.02; the chunks never approached the STRAINED regime.

### 3.1 Decision counts

| Chunk | `grass_wear` outcome counts |
|---|---|
| `(14,12)` | 744 × THRESHOLD_NOT_MET |
| `(15,12)` | 733 × THRESHOLD_NOT_MET |
| `(16,12)` | 718 × THRESHOLD_NOT_MET |
| `(17,12)` | 703 × THRESHOLD_NOT_MET |
| `(18,12)` | 688 × THRESHOLD_NOT_MET |
| `(19,12)` | 673 × THRESHOLD_NOT_MET |

**Zero SUCCESS, zero world writes.** The actuator was evaluated on every integration step and
correctly declined each time.

---

## 4. World-write verification

Independent scan of the whole walkway after the run:

```
scan 228 93 199 304 99 201 dirt_path
→ matches: []   (568 unloaded corner blocks, zero dirt_path)
```

No path block was created by movement. Note that mining in the same run did produce one
`dirt_path` at `(184,91,200)` — that path came from the **mining** interpretation's elevated
corridor strength (6.777e-4, ~678× the threshold), not from movement. The contrast is the useful
signal: the gate works, and movement alone does not supply enough spatial tension contrast.

---

## 5. Interpretation

Movement impulses are small (0.0015–0.0022) and highly uniform across adjacent chunks. With 2109
accepted perturbations, activation rose only to ~0.02, so:

- the per-step impulse magnitude is far below what is needed to build a local maximum;
- walking a straight line distributes tension evenly, which **reduces** the neighbour/centre
  gradient the corridor metric depends on;
- sprinting raised the count more than the gradient (1766 sprint vs 343 walk, yet corridor
  strength still peaked below 1e-6).

This is a coherent behaviour for a substrate-mediated gate, not a broken actuator: the actuator
did write when the gate was met in the mining scenario.

---

## 6. Eligibility rule and matrix (observed)

`GrassWearActuator.isPathEligible` is an **OR**, not an AND:

```
eligible = (intent == CREATE_ROAD)
        || (corridorStrength >= 1e-6)
        || (roadFormationTendency >= 0.45)
```

| Path | Corridor | Road | Intent | Eligible | Actuator result |
|---|---|---|---|---|---|
| Walkway `(14…19,12)` | ≤6.67e-07 ✗ | ≤2.99e-03 ✗ | null | **no** | THRESHOLD_NOT_MET |
| Mining chunk `(11,12)` | 6.777e-04 ✓ | 8.46e-02 ✗ | null | **yes** | wrote `dirt_path` |
| Mining chunk `(12,12)` | 6.777e-04 ✓ | 1.11e-01 ✗ | null | **yes** | path attempts |
| Ocean site `(31,31)` | 1.74e-06 ✓ | 4.43e-03 ✗ | null | **yes** | `NO_VALID_SURFACE`, 0 worn |

This resolves the apparent contradiction: road tendency is a *sufficient* alternative, not a
required condition. The walkway failed because **both** sufficient conditions failed by a wide
margin. Where corridor strength passed — as in the mining chunks and at the ocean-dig site — the
actuator became eligible and attempted a write. The ocean site then failed on surface resolution
(no grass to convert), which is a separate, correctly separated stage
(`outcome_stage = NO_VALID_SURFACE`, `blocks_worn = 0`, `world_accepted = false`).

---

## 7. Verdict

**Tested / Failed to reach eligibility (negative result).** 2109 genuine movement perturbations
were applied; corridor strength reached at most 0.67× its gate and road tendency at most 0.007×
its gate; the actuator declined 4259 times and wrote nothing; an independent scan found no
`dirt_path` on the walkway. Deterministic, evidence-backed, and left untuned.
