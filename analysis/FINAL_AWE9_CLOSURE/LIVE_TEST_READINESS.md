# LIVE_TEST_READINESS.md

Programme: `FINAL_AWE9_CLOSURE`
Evidence directory: `analysis/FINAL_AWE9_CLOSURE/`

---

## Readiness answers

| Question | Answer |
|---|---|
| Is production epoch integration implemented? | **YES.** `ProductionEpochScheduler` wired into `TensionServerTick`. Divisor=1. |
| Is bounded interpretation implemented? | **YES.** `BoundedInterpretationScheduler`, budget=128 pos/tick. |
| Is the stale-state contract established? | **YES.** Documented in `INTERPRETATION_TEMPORAL_CONTRACT.md`. Consumers see last fully committed snapshot only. |
| Is the production cadence validated? | **YES.** 300-step sustained run: 300/300 epochs committed, maxBacklog=1, 0 aborts at all 4 scales. |
| Does sustained backlog remain stable? | **YES.** MaxBacklog=1 at all scales over 300 steps. No growth. |
| Does numerical equivalence pass? | **YES.** 17 scenarios, maxAbs=0.00000, SLICED_FULL + SLICED_4. |
| Does the complete regression suite pass? | **YES.** 1,410 tests, 0 failures. |
| Are historical records preserved? | **YES.** HEAD unchanged. No historical `.md` rewritten. |
| Is the build ready for a controlled Minecraft launch? | **YES** (at ≤256 regions). **CONDITIONAL** (at 1024 regions — OD-01 required). |
| What specific risks remain for live observation? | See §2 below. |

---

## Engineering readiness statement

**ENGINEERING READY FOR CONTROLLED LIVE TESTING.**

This is a readiness determination, not permission to launch. The owner must review this
document and explicitly authorize the live campaign before any Minecraft client or server
is started.

---

## §2. Specific risks for live observation

### R-1. Live MSPT unknown (all scales)

All performance figures are headless component timings. Live MSPT includes entity ticking,
chunk I/O, GC, networking, and all other Fabric/Minecraft overhead on top of UTD.
The first live run should monitor MSPT directly and compare against the nominal 50 ms budget.

**Recommended initial scale:** ≤64 loaded regions, single player, local server.

### R-2. 1024-region scale unvalidated for live use

Headless P99 = 60 ms at 9216 chunks (integration slice alone). Full UTD tick cost would
be higher. OD-01 (approved MSPT threshold) is required before 1024-region live deployment.

### R-3. BoundedInterpretationScheduler supersede frequency unknown

Under rapid substrate epoch commits (high-activity server), interpretation jobs may be
superseded repeatedly, leaving some chunks with stale interpretation until load reduces.
The first live run should log `supersededJobs()` and `committedJobs()` to characterise
actual supersede frequency.

### R-4. `divisor > 1` not enabled

With divisor=1, interpretation and integration both run O(N) per epoch. For large N the
per-tick cost may still be significant even after bounding. If live MSPT is too high,
enabling `divisor > 1` requires calling `runSlice` every tick (not just every 5 ticks).
This is a one-line change, architecturally ready.

### R-5. Actuator dispatch dominates at large scale

Prior headless data (FINAL_PRE_LIVE_CLOSURE) showed actuator dispatch at 606 ms median
for 1024 regions. Actuators are unchanged in this programme. At large scale, actuator
cost will dominate UTD's tick contribution in live use.

### R-6. No persistence or restart under live conditions

NBT save/load, world reload, and server restart have been validated in headless tests but
not under a live Minecraft world. The first live run should include a save/reload cycle.

---

## §3. Authorized live test scope

The engineering evidence supports the following initial live test scope:

- Local single-player Minecraft 1.20.4 server.
- Fabric + UTD mod installed.
- Monitor MSPT and UTD diagnostic logs.
- Initial activity: normal gameplay in a fresh world, 1–4 players.
- Target loaded region count: ≤64.
- Observe: substrate field evolution, region formation, interpretation, actuator behaviour.
- Record: MSPT per tick, UTD `TickBudgetDiagnostics` output, telemetry JSONL.

**Do not deploy to a production or shared server before reviewing live MSPT data.**

---

## §4. Epoch scheduler — what to check in a live run

The live agent must verify that the production epoch scheduler is behaving as designed.
Check the following after the server has been running for several minutes:

**A. Scheduler initialisation**

Confirm `ChunkTensionData.getProductionScheduler()` returns a non-null scheduler for the
overworld on the first tick after world load. If it returns null, `tickSubstrateSynchronous`
(the synchronous fallback) is running instead — this is functional but unbounded.

**B. Epoch commit cadence**

`ProductionEpochScheduler.committedSteps()` should increment by 1 every 5 ticks. Over
100 server ticks, expect ~20 committed steps. A significantly lower count means epochs are
not completing (backlog growing).

**C. Backlog depth**

`ProductionEpochScheduler.backlogDepth()` should be 0 or 1 during normal play. A value
consistently above 1 means the server cannot keep up — reduce loaded region count or
increase the slice budget.

**D. Interpretation scheduler**

`BoundedInterpretationScheduler.committedJobs()` should track close to `committedSteps()`.
A large gap (many substrate epochs committed but few interpretations committed) means
interpretation is being superseded repeatedly — a sign of excessive integration frequency
relative to the interpretation budget. Check `supersededJobs()`.

**E. Published epoch ID staleness**

`ChunkTensionData.getPublishedEpochId()` vs `BoundedInterpretationScheduler.publishedSubstrateEpoch()`:
the difference should be 0 or 1 during normal play. A growing gap means interpretation is
falling behind the substrate.

**F. Abort count**

`ProductionEpochScheduler.abortedEpochs()` should remain 0 during normal play. Any non-zero
value means the server stop listener fired mid-epoch (expected only on shutdown) or something
unexpected triggered `abortForShutdown`.

**G. TickBudget diagnostics**

`TickBudgetDiagnostics` logs subsystem work-unit counts periodically. Confirm:
- `SUBSTRATE_INTEGRATION` work units ≈ loaded substrate chunk count per epoch
- `PUBLICATION` work units ≈ same (staged-only publication)
- `INTERPRETATION` work units ≈ same (positions processed per job)

If these are unexpectedly large (multiples of chunk count), something is re-triggering work.

---

## §5. What this readiness determination does not authorize

- Launching Minecraft without explicit owner authorization.
- Deploying to a server with real users before the initial controlled test.
- Scaling to 1024 regions without OD-01 approval.
- Enabling `divisor > 1` without differential validation at the chosen divisor.
