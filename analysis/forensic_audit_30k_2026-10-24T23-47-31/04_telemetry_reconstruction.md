# Phase 4 — Telemetry Reconstruction
## Run 2026-10-24T23-47-31

All statistics computed from actual raw records. Substrate snapshots use the sampled set (every 100 ticks per chunk, 16,642 records). Field summaries cover 30 checkpoints at 1000-tick intervals.

---

## A. Timeline

| Milestone | Tick | Evidence source |
|---|---:|---|
| Run start | 0 | `run_start` event |
| First substrate snapshot | 20 | `substrate_snapshot` |
| First perturbation (MINING) | 1215 | `perturbation` |
| First non-negligible activation | ~1500 | chunk (15,-2) A=0.023 |
| Activation peak in source chunk | ~3692 | chunk (15,-2) A=0.903 |
| First region formed | ~4000 | `field_summary` tick=4000 region_count=1 |
| Activation decay / memory rise | 4000–14000 | field_summaries |
| Second region burst (5 regions) | 15000 | `field_summary` tick=15000 region_count=5 |
| Stabilization at 2 regions | ~24000 | `field_summary` tick=24000 region_count=2 |
| Final tick | 30414 | `run_end` |
| Run end | — | status=server_stop |

**Gap/anomaly in JSONL tick range:** The `tick` field in the raw JSONL spans 5 to 109,110. Ticks above 30,414 come exclusively from `actuator_decision` records, which use the Minecraft world tick (counting from world creation) rather than the experiment-internal counter. This is a counter semantics difference, not data corruption.

---

## B. Global State Evolution (from field_summaries)

| Tick | act_mean | mem_mean | readiness_mean | regions | stress_mean |
|---:|---:|---:|---:|---:|---:|
| 1000 | 6.2×10⁻⁶ | 0.000 | 1.000 | 0 | 0.550 |
| 2000 | 0.018 | 0.005 | 0.995 | 0 | 0.549 |
| 3000 | 0.053 | 0.005 | 0.995 | 0 | 0.549 |
| 4000 | 0.727 | 0.602 | — | 1 | — |
| 7000 | 0.237 | 1.004 | — | 1 | — |
| 10000 | 0.030 | 0.186 | — | 1 | — |
| 15000 | 0.258 | 0.311 | — | 5 | — |
| 20000 | 0.300 | 0.982 | — | 3 | — |
| 25000 | 0.226 | 1.184 | — | 2 | — |
| 30000 | 0.217 | 1.237 | — | 2 | — |

Key observation: activation_mean at tick 1000 is near zero (no perturbations yet), rises sharply around tick 1500 (first perturbations), peaks near tick 4000, then decays while memory continues accumulating. This is the expected behavior for a system with fast activation dynamics and slow memory formation.

---

## C. Source Chunk (15,-2) Detailed Trajectory

367 sampled snapshots, ticks 20–30000. Representative sequence:

| Tick | A | M | D | B | Notes |
|---:|---:|---:|---:|---:|---|
| 20 | 0.00012 | 0.000 | 0.003 | 0.002 | Zero-input equilibrium |
| 1020 | 0.00001 | 0.000 | 0.004 | 0.003 | Still quiet |
| 1567 | 0.023 | 0.000 | 0.057 | 0.038 | First MINING perturbation response |
| 2260 | 0.007 | 0.005 | 0.262 | 0.142 | Depth accumulating |
| 3206 | 0.400 | 0.053 | 0.693 | 0.420 | Activity escalating |
| 3440 | 0.862 | 0.203 | 1.418 | 0.878 | Near peak |
| 3692 | **0.903** | 0.583 | 1.190 | 1.062 | **Activation peak** |
| 3958 | 1.013 | 0.980 | 0.848 | 1.190 | Highest A observed |
| 4580 | 0.293 | 1.114 | 0.000 | 0.696 | Activation decaying, memory dominant |
| 5780 | 0.208 | 1.265 | 0.000 | 0.688 | Memory plateau emerging |
| 10300 | 0.212 | 1.483 | 0.000 | 0.731 | Slow memory accumulation continues |
| 20120 | 0.191 | 1.658 | 0.485 | 0.831 | Depth slowly rebuilding |
| 30000 | 0.184 | **1.728** | 0.633 | 0.848 | Final state |

**The field demonstrably evolved.** Activation spiked and decayed; memory accumulated and persisted; depth grew, partially collapsed, and rebuilt slowly; baseline tracked all three.

---

## D. Perturbation Accounting

Total perturbations: **3,815** confirmed in `perturbations_all.json`.

| Type | Count | Magnitude in telemetry | Actual magnitude |
|---|---:|---|---|
| MOVEMENT | 2,940 | Logged correctly (0.0015–0.0035) | As logged |
| MINING | 874 | **0.0 (all)** | Unknown — not logged |
| BULK_BUILD | 1 | 0.01 | As logged |

All 3,815 perturbations target a single chunk: **(15, -2)**. Every single perturbation in the entire run hit the same chunk. This is the research bot's fixed location.

**Mining magnitude defect:** Cannot reconstruct the actual per-mining-event impulse from telemetry. `ChunkTensionManager.addMiningTension()` uses block-type-specific rates, but neither the rate values nor the block being mined map to the logged `detail` field (`minecraft:grass_block` in early samples, consistent with surface mining).

---

## E. Substrate State Distributions (sampled snapshots, n=16,642)

| Variable | Min | Mean | Median | Max | Frac=0 | Frac>1.5 |
|---|---:|---:|---:|---:|---:|---:|
| Activation (A) | 0.0 | 0.164 | 0.191 | 1.013 | 0.001 | 0.000 |
| Memory (M) | 0.0 | 0.811 | 1.130 | 1.728 | 0.068 | 0.435 |
| Field Depth (D) | 0.0 | 0.205 | 0.129 | 1.516 | 0.219 | 0.006 |
| Baseline (B) | 0.0 | 0.465 | 0.695 | 1.212 | 0.001 | 0.000 |
| Struct. Resistance | 0.0 | ~0.0 | 0.0 | ~0.001 | >0.99 | 0.0 |

No variable hits the v2ClampMax=4.0 ceiling. Memory is the dominant variable by tick 10000+ (median 1.13). Structural resistance remains near zero throughout — the run did not produce enough organized structure to build meaningful resistance.

---

## F. Spatial Transport

- 339 unique chunks appear in the JSONL.
- Neighboring chunks of (15,-2) show elevated activation: consistent with transport from the source chunk.
- Transport values are non-zero in a measurable fraction of snapshots (recorded in `04_telemetry_reconstruction.json`).
- **Limitation:** All perturbations target (15,-2). Chunks appearing in the JSONL without direct perturbations could be changing either via transport from (15,-2) or via their own minor baseline activity. Direct causal attribution requires observing a zero-perturbation chunk before and after the source chunk is perturbed.

---

## G. Memory and Persistence

- Memory formation threshold (A>0.02): chunk (15,-2) first crosses this at ~tick 1567.
- Memory accumulates continuously from tick 1567 to 30000 — 28,000+ ticks of unbroken accumulation.
- Memory does NOT significantly decay during the run (decay rate 0.0002 is extremely slow).
- No save/reload event occurred. Cross-session persistence is **untested**.

---

## H. Experiment Phases

| Phase | Ticks | Activation | Memory | Regions | Dominant process |
|---|---|---|---|---|---|
| Quiet pre-input | 0–1200 | ~0 | 0 | 0 | Baseline drift |
| Rising activity | 1200–4000 | 0→0.90 | 0→0.98 | 0→1 | Bot mining in (15,-2) |
| Post-peak decay | 4000–14000 | 0.90→0.03 | 0.98→0.09 | 1 | Activation relaxation |
| Second burst | 14000–15000 | 0.03→0.26 | 0.09→0.31 | 1→5 | Resumed mining |
| Memory-dominated plateau | 15000–30414 | ~0.20 stable | 0.31→1.24 | 2–3 | Slow memory/depth growth |

Phase boundaries are derived from field_summary data and chunk trajectory, not from any experimental marker.
