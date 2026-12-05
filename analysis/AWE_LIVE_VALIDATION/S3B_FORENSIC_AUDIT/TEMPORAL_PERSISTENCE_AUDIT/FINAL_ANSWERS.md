# FINAL ANSWERS — S3-B TEMPORAL PERSISTENCE AUDIT

Each answer is tagged CONFIRMED (source/telemetry), RECONSTRUCTED (production-faithful
simulation), or UNRESOLVED.

**1. Actual memory half-life under historical campaign settings?**
RECONSTRUCTED (campaign parameters effective: memoryDecayRate 2.0E-4/step, tuning disabled):
**435–980 game seconds (7–16 minutes of game time = 0.36–0.8 in-game days)** depending on
co-existing depth (D slows M's decay up to 2.6×). Never observed: the campaign formed no
memory anywhere (M = 0 for all 266 chunks, 88 in-game days). The decay is nonlinear
(activity factor, M-shape, D-retention), so this is an equivalent measure, not a pure
exponential half-life.

**2. How long does memory remain above the ecological establishment threshold?**
RECONSTRUCTED: from a 100-block burst, M ≥ 0.0417 for **985 s (0.82 in-game days)**; from a
saturating near-total excavation, **4,585 s (3.8 in-game days)**. CONFIRMED that the
threshold is M/(1+M) ≥ 0.04 (`VegetationEstablishment.MIN_MEMORY`).

**3. How quickly does activation dissipate?**
CONFIRMED (source) + observed: A decays to half-peak in ~5–16 s of game time, to ~0 within
~60 s. A single stone block's impulse (0.042) never even reaches the 0.02
memory-formation threshold; historical max A = 0.0194.

**4. How long does depth-related structural disturbance persist?**
RECONSTRUCTED: D recovers 90% within **5,375 s (4.5 in-game days)** of a saturating
excavation, with a tail to ≈0 by **~30 in-game days**. Effective decay 1.2E-4/step
(v3FieldDepthDecay 2.0E-5 + depthSelfDamping 1.0E-4 — the source's "~5 min half-life"
comment is wrong by ~1,000×). CONFIRMED observed: historical D max 0.025, ~0 by run end.

**5. Temporal behaviour of B and S?**
CONFIRMED (equations): B is a fast tracker (e-fold ≈ 16 s + 0.002 regional pull) of M/D —
no independent persistence. S is impulse-damaged to 0 by sustained mining and recenters to
0.5 with a 6-hour game-clock e-fold (18 in-game days); 90% recovery at 41.5 in-game days.
Historical: B ≤ 0.005, S = 0.5 constant everywhere.

**6. Does extensive mining produce greater memory than partial mining?**
RECONSTRUCTED: **No.** 20% excavation already saturates M at 1.986/2.0; 50% and 90%
produce 1.987. The memory system encodes intensity (blocks per 5-tick step), not volume.

**7. Does near-total excavation leave a substantially longer-lasting substrate record?**
RECONSTRUCTED: **No.** D grows +9% (1.885→2.058) and M is identical; all scenarios are
indistinguishable after ~1 in-game day and all reach zero by 30. The extent→record
relation is **saturating**.

**8. Does repeated disturbance accumulate or get forgotten between events?**
RECONSTRUCTED: accumulates for inter-event intervals up to ~6 in-game hours (peak M 0.45–1.05);
treated as isolated events at ≥ 1 in-game day (each burst leaves M ≈ 0.10 that decays
below the ecological threshold in ~16 min). The forgetting interval is ~30 min–1 day (M),
~1 day (D).

**9. Can memory disappear while severe structural damage remains?**
RECONSTRUCTED + CONFIRMED (equations): **Yes, routinely.** M falls below 0.0417 at
~3.8 in-game days while D stays above 0.10 for ~5.5 days; and by ~30 days the substrate
forgets a still-physically-devastated chunk entirely. Ecological recovery is memory-gated,
so the system "remembers damage" only while M survives — the inverted ordering is the
model's central ecological inconsistency.

**10. Does memory decay while chunks are unloaded?**
CONFIRMED (source): **No.** Unloaded chunks are not integrated at all — their state freezes.
But see #11: the TTL deletion then applies.

**11. Does state persist across world saves and server restarts?**
CONFIRMED: **Yes** — full NBT persistence including timers and exposures. **BUT** the
45-minute wall-clock TTL prune (`pruneInactive(45L*60L*1000L)`, guards to 4–6 h for
T ≥ 0.35 or contaminated chunks) deletes the state of untouched chunks, and loading
preserves the stored lastAccessMs, so a restart after > 45 min of downtime erases the
substrate history of every unvisited chunk. Persistence is bounded by wall-clock, not
world time.

**12. Can ecological recovery become blocked because memory decays faster than structural damage?**
CONFIRMED (source) + RECONSTRUCTED: **Yes — structurally so.** The vegetation gate requires
M ≥ 0.0417 AND D ≥ 0.10; M is always the first to expire. After it does, no passive
process regenerates M (the AWE-3 endogenous path is disabled/absent), so recovery is
impossible until *new* disturbance re-forms memory. Historical confirmation: 1.9 M
vegetation evaluations, **zero establishments**.

**13. Does the current model support environmental consequences lasting 1, 7, 30 and 90 in-game days?**
RECONSTRUCTED: 1 day — **yes** (M 0.76–1.29, D 1.13–1.22, S damaged); 7 days — **marginally**
(M ≈ 0.0002, D ≈ 0.05, T ≈ 0.01); 30 days — **no** (M = 0, D = 0, only S at 0.41);
90 days — **no** (all variables at rest; S back to 0.497). The longest intrinsic
substrate timescale is S's 6-h game-clock recenter; no variable supports month-scale
persistence.
In the live system the 45-min wall-clock TTL prunes untouched chunks long before even the
1-day horizon when the player moves on.

**14. Evidence classification of the findings**
- CONFIRMED (directly observed/source): all equations and parameters; per-step coefficient
  semantics; M never formed in the campaign (A max 0.0194); D max 0.025; save/reload
  persistence; 45-min TTL; ecological thresholds; config-not-applied provenance; A decay
  (half-peak 325 ticks observed); mining impulse escalation 0.008→0.052; zero vegetation
  establishments; S = 0.5 throughout.
- RECONSTRUCTED (mathematical, production-faithful): all memory/depth formation and decay
  timescales, half-lives, threshold-crossing times, scale saturation, interval windows,
  30/90-day zeroing, B/S relaxation curves.
- LIKELY: mid-campaign chunk unload-pause signature; chunk pruning during the run.
- UNRESOLVED: none of the core questions; the bistability question (from earlier reports)
  remains outside this audit's scope.

---

# WHAT THE TEMPORAL MODEL ACTUALLY REMEMBERS

UTD's substrate does **not** retain the historical and structural consequences of
environmental disturbances for durations proportionate to their magnitude — neither in
principle (the equations cap every variable's horizon) nor in practice (the campaign
demonstrated that the memory subsystem can fail to engage at all).

What it actually remembers, and for how long (game-clock; 1 in-game day = 20 min):

- **Intensity, not extent.** The field responds to the *rate* of impulse delivery
  (blocks per 5-tick step, escalated by the unbounded mining-rate multiplier). A 20%
  excavation at machine rate and a 90% excavation leave the same saturated memory (M ≈ 2.0)
  and near-identical depth; slow, sparse mining — the human-historical pattern — leaves
  nothing, not even activation above the 0.02 memory-formation threshold. The model cannot
  distinguish a small excavation from near-total excavation over long timescales because
  both saturate the same ceilings within a day and both decay to zero within a month.

- **Minutes of memory, days of structure, weeks of nothing.** A saturating disturbance
  yields: activation for seconds; memory above the ecological threshold for ~76 minutes
  (3.8 in-game days); depth above 0.10 for ~5.5 in-game days, ~0 by 30; baseline for hours
  (derivative); S's damage scar for ~6 hours per e-fold (its 90% repair at 41.5 in-game
  days is the longest tail, and it records only that *some* large impulse happened). After
  30 in-game days every variable is at rest, while the physical terrain remains as
  altered as the day it was mined.

- **Forgetting is the fast variable; recovery is gated on it.** Memory — the only
  variable the ecological layer will accept as "history" — always expires before the
  structural and physical consequences do. Vegetation establishment is therefore possible
  only in the brief window while disturbance is fresh, and is permanently memory-starved
  afterwards. A devastated chunk whose memory has decayed is indistinguishable, to the
  actuator layer, from a pristine one.

- **The clocks disagree with each other.** Dynamics run on loaded-chunk integration steps
  (unloaded chunks freeze perfectly), deletion runs on a 45-minute wall-clock TTL, and
  world time passes with no effect at all. A chunk the player leaves behind is usually
  erased by the TTL within an hour of real time — the shortest "memory" of all — and a
  server restart after downtime consumes the same budget.

**In its current form, UTD has a coherent short-term field (hours of game time at most,
plus an S-scar tail) but no coherent long-term history.** Its memory, structural
persistence, and ecological-recovery mechanisms are not temporally consistent: memory is
the briefest of the disturbance records yet is the mandatory key to every recovery gate,
and the physical environment — the one thing that genuinely persists — is the one thing
the substrate model does not carry forward once its activation, memory, and depth have
decayed, or its chunk has crossed the 45-minute wall-clock TTL.
