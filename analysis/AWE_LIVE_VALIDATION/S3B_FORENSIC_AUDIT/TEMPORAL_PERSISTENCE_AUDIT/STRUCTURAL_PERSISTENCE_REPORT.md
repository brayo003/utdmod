# STRUCTURAL PERSISTENCE REPORT
## S3-B Forensic Audit — Phases E (Depth) and F (B, S)

---

## 1. Depth (D): how structural disturbance actually persists

D receives **no direct impulse from mining**. It accumulates through a low-pass ledger:

```
dD = [ledger] × max(0, 1 − D/(2.0 + M̂))  −  (2.0E-5 + 1.0E-4)×D
ledger ≈ 2.0E-4×sat(E_A) + 5.0E-5×M̂ + 1.0E-4×sat(E_flow)
       + 2.0E-3×organization×(A/(1+A)) + 5.0E-5×(B̂_region term)
```

- Mining contributes to D only through **filtered Activation exposure** (E_A, τ = 30 s)
  and, during sustained activity, the organization term. There is **no block-type
  distinction in D accumulation** (all block types contribute identically through A).
- The dominant growth channel during active mining is the organization term
  (2.0E-3 × 0.75 × A/(1+A)), which requires A > 0 — i.e. **only sustained, memory-forming
  levels of activation grow D meaningfully**. Sparse mining (the historical pattern)
  grows D at ~1E-7/step — negligible.
- The effective decay coefficient is **1.2E-4 per step** (the source comment
  "depth half-life ~5 min" undercounts because it uses only `v3FieldDepthDecay`=2.0E-5 and
  omits `depthSelfDamping`=1.0E-4, which is 5× larger).
- D recovery does **not** require any environmental condition. It is unconditional
  exponential-like decay toward the (tiny) ledger-fed equilibrium. Memory does not gate
  D's decay, though M̂ raises the dynamic capacity and the memory-ledger term.
- D is affected by spatial diffusion (v3FieldDepthDiffusionGain 2.0E-4 × ∇²D) — weak.

### D recovery times (near-total excavation, D₀ = 2.058)

| Recovery | Game seconds | In-game days |
|---|---:|---:|
| 10% | 245 | 0.20 |
| 25% | 655 | 0.55 |
| 50% | 1,620 | 1.35 |
| 75% | 3,320 | 2.77 |
| 90% | 5,375 | 4.48 |
| ≈100% (D < 1E-3) | ~30,000–40,000 | ~25–33 |

**Depth persists for roughly 1–5 in-game days at meaningful magnitudes, with a long tail
to ~2–4 in-game weeks. It does not persist for 30 or 90 in-game days.**

### Observed (historical, CONFIRMED)

- Max D anywhere: **0.025** (movement corridor chunk -18,-10), from 23,519 walk impulses
  over months. D from the 531 mining events was ≲ 0.008.
- At run end, D ≈ 2.5E-6 (chunk -6,-4) — effectively zero.
- Movement-corridor D decayed at ~2.6E-9 per step late in the run (ledger≈decay near
  equilibrium), i.e. the observed long tails are coupled ledger-decay balance, not a slow
  intrinsic decay.

## 2. Baseline (B): a tracker, not a store

```
dB = 0.02×(0.25Â + 0.45M̂ + 0.30D̂) + 0.002×(B_region − B) − 0.0105×B
```

- B is driven by local M/D (weights 0.45/0.30) and pulled toward the regional mean of
  persistent contributions (B_region = 0.40M̂ + 0.40D̂ + 0.20×fragility, per
  `RegionalBaseline.persistentContribution`).
- Decay −0.0105×B/step gives B a **~66-step (~16 s) e-fold**, faster than M and D —
  B tracks them with a short lag, bounded above by ~0.02×(sum)/0.0105.
- B cannot preserve consequences after A returns to baseline beyond what M/D themselves
  preserve; it adds no independent long-term persistence.
- Historical: max B observed ≈ 0.005. Reconstructed post-excavation B peaks ~1.16 and
  decays 90% within ~5,655 s (4.7 in-game days) — entirely derivative of M/D.

## 3. Structural Resistance (S): the damage variable

- **Contract:** neutral = 0.5 (`ParameterSet.sNeutral`). Undisturbed chunk holds 0.5.
  Elevated S (up to 1.0) requires *stability + coherence + mature M/D + 120 s qualification*
  — i.e. S only rises above 0.5 on a well-organised, actively-maintained field.
- **Damage:** any impulse > 0.060 in one step. Mining impulses that qualify: ancient debris
  (0.14), diamond (0.11), emerald (0.09), deepslate ores (0.078), coal (0.056 — no, below),
  i.e. only high-value ore blocks and *escalated stone impulses* (sustained mining drives
  the ×(1+0.12·rate) multiplier past 0.06 easily: sustained stone mining reaches
  ~0.3/step). Loss = 12×excess² per step → sustained mining drives S to 0 within minutes.
- **Burst damage:** burstEwma (τ = 5 s) above 0.04 → quadratic loss.
- **Recovery:** passive recentering only. `sRecenterRate = 1/86400 per step`, so the e-fold
  is 86,400 steps = 21,600 game seconds = **6 hours of game-clock time = 18 in-game days**
  (the source comment "~6h game time" is correct in game-clock terms; in *in-game-day*
  terms this is 18 days, because one in-game day is only 1,200 game seconds).
  Numerically, S from 0 recovers to 90% of the 0.5 gap in **49,745 s = 41.5 in-game days**
  (both excavation scenarios, identical).
- Historical: S remained 0.5 everywhere for the whole campaign (no sustained activity,
  no qualifying impulses) — CONFIRMED, all 266 chunks.

**S is a damage/regime marker with the longest recentering timescale in the system
(~18 in-game days e-fold, ~42 in-game days to 90% recovery), but it carries no
information about *what* happened, only that large impulses or bursts occurred.**

## 4. Save/reload and persistence of D/B/S

All five variables plus the memory/stability timers, burst EWMA, and exposures are
persisted in the world NBT (`ChunkTensionData.writeNbt/fromNbt`) and restored on load,
including old `lastAccessMs` values (age is *not* reset on load). See
`SAVE_RELOAD_TEMPORAL_BEHAVIOUR.md` for the TTL-prune boundary that caps this persistence.

## 5. Summary table

| Variable | Form | Decays | Persistence after saturating excavation | 30-day | 90-day |
|---|---|---|---|---|---|
| A | seconds | yes | seconds | 0 | 0 |
| M | minutes (gated) | yes | below ecological threshold at 3.8 in-game days | 0 | 0 |
| D | days | yes | 90% recovered at 4.5 in-game days; ~0 by ~30 | 0 | 0 |
| B | seconds | yes | derivative of M/D | 0 | 0 |
| S | impulse damage | recenter | 90% recovered at 41.5 in-game days | 0.41→ | 0.50 |
