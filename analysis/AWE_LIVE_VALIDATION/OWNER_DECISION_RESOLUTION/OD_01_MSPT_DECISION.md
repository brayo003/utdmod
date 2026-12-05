# OD-01 — Live MSPT Acceptance Threshold

**Date**: 2026-12-05  
**Status**: `OWNER_APPROVED` — Option A adopted 2026-12-05  
**Production code changed**: NO  
**Minecraft launched**: NO

---

## 1. What S6-B measures

S6-B (`demo/slim/live_campaign` §S6-B) measures the live server MSPT profile across five load
configurations:

| Load | Chunks | Conditions |
|---|---|---|
| L1 | 20 | No players, UTD active |
| L2 | 50 | No players |
| L3 | 100 | No players |
| L4 | 20 | 1 player moving (Baritone) |
| L5 | 50 | 1 player + all companions active |

Measurements per load: **median MSPT, P95 MSPT, P99 MSPT, maximum MSPT, TPS**, over 500 ticks.
UTD also emits per-subsystem cost via `TickBudgetDiagnostics` (every 600 ticks, `duration_ms` +
per-subsystem work-unit counts).

The campaign requires S6-B to report numbers but **explicitly forbids inventing a pass/fail rule**:

> "NOTE: OD-01 (formal numeric MSPT thresholds) is unresolved. Do NOT invent a pass/fail threshold.
> Report the measured numbers and flag them for owner review. The owner must review these numbers
> and define the acceptance threshold before Stage 6 can receive a PASS verdict."
> — `demo/slim/live_campaign` §S6-B

---

## 2. Available performance instrumentation

**Source: `TickBudget.java`, `TickBudgetDiagnostics.java`**

The UTD tick budget layer records per-tick:

- Wall-clock duration of the scheduler pass (`lastDurationNanos()` → `duration_ms` in log)
- Subsystem work units consumed per tick (SUBSTRATE_INTEGRATION, GLOBAL_METRICS,
  REGION_DISCOVERY, REGION_DIAGNOSTICS, INTERPRETATION, ECOLOGICAL_ACTUATORS,
  WRAITH_SPAWNING, SERPENT_SPAWNING, RETENTION_ARCHIVAL, PUBLICATION)
- Aggregate consumed/cap/remaining
- Budget exhaustion count
- Maximum observed aggregate per tick

`TickBudgetDiagnostics.maybeLog(tick)` emits a log line every 600 server ticks (~30 s at 20 TPS).
This is the in-process UTD cost only — it does **not** include Vanilla entity ticking, chunk I/O,
network, GC, or other server work.

**Live MSPT** is a full-tick wall-clock measurement (Vanilla + all mods) collected from the server
log or via a monitoring tool (e.g., `spark`). The campaign requires this to be collected directly.

Scheduler health indicators available headlessly or live:

- Backlog depth: `TickBudget.deferred(Subsystem)` / `rejected(Subsystem)`
- Epoch commit cadence: `SchedulerTelemetry` via `field_summary` JSONL events
- Interpretation publication staleness: `BoundedInterpretationScheduler` supersession count

---

## 3. Existing headless performance evidence

**Source: `analysis/FINAL_PRE_LIVE_CLOSURE/A6_OD01_THRESHOLD_PROPOSAL.md`,
`analysis/FINAL_AWE9_CLOSURE/OD01_STATUS.md`**

### Full production-component batch (A6_OD01_THRESHOLD_PROPOSAL.md, `[MEASURED]`)

Measured on a loaded host (83 s swap-active). These are **upper-bound headless proxy values**, not
live MSPT. The batch includes environment + succession + endogenous coupling + spatial exchange +
substrate integration + interpretation + actuator dispatch but **excludes** Fabric event dispatch,
real ServerWorld sampling, RegionManager.refresh, the production scheduler cadence, disk I/O, and
real block mutation.

| Loaded regions | Median (ms) | P95 (ms) | P99 (ms) | Max (ms) |
|---:|---:|---:|---:|---:|
| 16 | 16.11 | 58.07 | 79.66 | 79.66 |
| 64 | 20.99 | 44.20 | 58.92 | 58.92 |
| 256 | 66.46 | 215.85 | 260.92 | 260.92 |
| 1,024 | 165.91 | 229.89 | 305.19 | 305.19 |

Note: actuator dispatch is the dominant cost but produced "fake-world actuator exceptions"; those
timings are diagnostic only (`[INFER]`).

### Integration-only P99 slice (OD01_STATUS.md, `[MEASURED]`, sustained-load 300-step campaign)

| Loaded regions | Chunks | P99 integration (ms) | ≤ 50 ms? |
|---:|---:|---:|---|
| 16 | 144 | 2.0 | PASS |
| 64 | 576 | 4.0 | PASS |
| 256 | 2,304 | 14.4 | PASS |
| 1,024 | 9,216 | 59.6 | MARGINAL |

The integration-only slice is substantially less than the full batch. The discrepancy reflects
that actuator dispatch (not substrate integration) is the dominant headless cost.

---

## 4. What the headless evidence cannot establish

- Actual Minecraft server MSPT (Vanilla entity tick, chunk I/O, networking, GC, mod interactions
  are absent)
- Tick spike behaviour under real player movement and mob AI
- Performance under realistic chunk load/unload cycling
- Effect of block state mutations triggered by actuators (placements are absent headlessly)
- P99 and maximum MSPT distribution under live load
- Whether mob conditioning (OD-06) materially raises MSPT when enabled
- Performance on the owner's target hardware (the headless measurements were taken on a loaded
  4-core host with heavy swap usage; results on a fresh dedicated server will differ)

The headless numbers are useful to establish that the substrate integration component alone is
well within budget at ≤256 regions, but they cannot establish final MSPT acceptability.

---

## 5. Instrumentation adequacy

The existing instrumentation can collect all measurements required for a meaningful acceptance
decision, provided:

1. `TickBudgetDiagnostics` logs are captured (enabled by default; runs every 600 ticks)
2. A per-tick MSPT instrument is active (server log, `spark`, or equivalent)
3. Measurements are taken after a warm-up period (the campaign already specifies a vanilla
   BASELINE_MSPT from S1-D)

The measurements are unambiguous — median, P95, P99, and max are well-defined from a fixed sample
window of 500 ticks. The scheduler backlog and epoch-publication latency indicators are available
from UTD diagnostics.

---

## 6. Initial region envelope adequacy

The campaign's initial maximum of **64 loaded regions** is appropriate for defining the operating
envelope of the first run. The integration-only P99 at 64 regions is 4.0 ms (headless), well inside
any plausible MSPT budget. At 64 regions live MSPT will be driven primarily by Vanilla overhead
and actuator effects rather than substrate integration, making 64 regions the right scale to
characterise the full system cost without saturating the tick budget.

The 1,024-region test should not proceed until OD-01 is approved and live 256-region data is
available (consistent with existing campaign restriction).

---

## 7. Treatment of transient spikes

The headless P99/max data shows high variance (P99 at 64 regions is 2× median; P95 at 16 regions
is 3.6× median). Some of this is measurement noise from the loaded host, but it is also consistent
with GC pause effects that will appear in live MSPT. A live threshold must therefore distinguish:

- **Sustained load**: median and P95 over a 500-tick window (the campaign measurement window)
- **Transient spikes**: P99 and max over the same window
- **Stability condition**: no budget exhaustions (zero `TickBudget.budgetExhaustions()`)
- **Backlog condition**: deferred work ≤ 5% of consumed work in any subsystem

---

## 8. Proposed acceptance policy options

### Option A — Conservative: median ≤ 25 ms, P99 ≤ 45 ms at 64 regions

**Rationale**: Leaves 25 ms of the 50 ms Minecraft tick budget for Vanilla overhead, mob AI, and
other mods. P99 ≤ 45 ms leaves a 5 ms margin at the nominal budget ceiling before tick
overrun. These are values an unloaded dedicated server running only UTD should reliably achieve.

| Metric | Threshold | Measurement window | Warm-up |
|---|---|---|---|
| Median MSPT | ≤ 25 ms | 500 ticks | S1-D BASELINE_MSPT established |
| P99 MSPT | ≤ 45 ms | 500 ticks | same |
| TPS | ≥ 19.0 | 500 ticks | same |
| Budget exhaustions | = 0 | per 500-tick window | — |
| Backlog fraction | ≤ 5% | per 500-tick window | — |

**Operating envelope**: 64 loaded regions (the campaign's initial maximum).  
**Verdict on L4-equivalent (20 chunks, 1 player)**: expected to pass on a modern dedicated server.  
**What it establishes**: that UTD does not materially degrade Vanilla TPS under the initial campaign
load. Does **not** establish safety at 256 or 1,024 regions.  
**What it does not establish**: suitability for multi-player servers, public deployment, or large
world loads.

**PASS rule**: median MSPT ≤ 25 ms AND P99 ≤ 45 ms AND TPS ≥ 19.0 AND exhaustions = 0.  
**FAIL rule**: median > 25 ms OR P99 > 45 ms OR TPS < 18.5 sustained.  
**INCONCLUSIVE**: TPS between 18.5–19.0 or P99 between 45–50 ms (marginal — owner judgment required).

---

### Option B — Nominal Minecraft budget: median ≤ 40 ms, P99 ≤ 50 ms at 64 regions

**Rationale**: Uses the 50 ms Minecraft nominal tick as the reference but sets the median
threshold at 40 ms to flag when UTD is consuming more than 80% of the tick. The 50 ms P99 ceiling
aligns with the existing provisional engineering criterion (OD01_STATUS.md §2).

| Metric | Threshold | Measurement window | Warm-up |
|---|---|---|---|
| Median MSPT | ≤ 40 ms | 500 ticks | S1-D BASELINE_MSPT established |
| P99 MSPT | ≤ 50 ms | 500 ticks | same |
| TPS | ≥ 18.0 | 500 ticks | same |
| Budget exhaustions | ≤ 10 | per 500-tick window | — |
| Backlog fraction | ≤ 10% | per 500-tick window | — |

**Operating envelope**: 64 loaded regions.  
**What it establishes**: that the server does not miss more than occasional ticks under the initial
campaign load.  
**What it does not establish**: that performance is adequate for smooth gameplay (40 ms median
would be noticeable lag for a human player).  
**Risk**: 40 ms median is a low bar; a server already struggling would pass while producing poor
gameplay.

**PASS rule**: median MSPT ≤ 40 ms AND P99 ≤ 50 ms AND TPS ≥ 18.0.  
**FAIL rule**: median > 40 ms OR P99 > 50 ms sustained OR TPS < 17.0.  
**INCONCLUSIVE**: TPS between 17.0–18.0, or P99 between 50–55 ms.

---

## 9. Nominal 50 ms budget vs UTD-specific threshold

The 50 ms Minecraft tick budget is the **total** server tick time. Using it as a UTD acceptance
threshold would mean UTD is allowed to consume the entire tick, leaving nothing for Vanilla, mobs,
chunk I/O, and other mods.

A UTD-specific threshold must be a fraction of 50 ms. How much depends on:

- Server role (singleplayer vs. dedicated multiplayer)
- Mod count
- Entity density
- Expected player count

For a dedicated research server with only UTD and companion mods and no human players (the campaign
configuration), a reasonable UTD share is **50–70% of the nominal tick** (25–35 ms median), leaving
the rest for Vanilla and companion mod overhead.

For a production server with players, a tighter UTD budget is appropriate, but that is out of
scope for the current campaign.

---

## 10. Recommendation

**Recommended option**: **Option A** (median ≤ 25 ms, P99 ≤ 45 ms at 64 regions).

**Rationale**:
- The headless integration-only P99 at 64 regions is 4.0 ms. Even adding actuator overhead,
  25 ms median leaves substantial headroom and is not an unreachable target.
- Option B's 40 ms median bar is likely too permissive to be a meaningful quality gate.
- The campaign is a controlled research environment; erring toward a tighter threshold produces
  more useful data about the actual performance envelope.
- If the live campaign shows Option A is too tight (median regularly 28–35 ms), the owner can
  relax to Option B on the basis of that evidence.

**Required before the owner approves**:
- Confirm the target hardware specification (CPU, RAM, OS, JVM heap settings).
- Confirm whether the threshold applies to UTD-only MSPT or total server MSPT.
- Confirm whether a separate threshold applies at 256 regions (for future capacity planning).

**The recommendation is not an approval.** The threshold must not be applied to S6-B results until
the owner explicitly approves it.

---

## 11. Owner approval

| Field | Value |
|---|---|
| **Status** | `RECOMMENDATION_READY` |
| **Recommended option** | Option A — median ≤ 25 ms, P99 ≤ 45 ms, TPS ≥ 19.0, at 64 regions |
| **Alternative** | Option B — median ≤ 40 ms, P99 ≤ 50 ms, TPS ≥ 18.0, at 64 regions |
| **Owner decision** | ☐ APPROVE Option A / ☐ APPROVE Option B / ☐ SPECIFY ALTERNATIVE / ☐ DEFER |
| **Owner-specified alternative** | _(specify if neither option is acceptable)_ |
| **Approval date** | _(to be filled by owner)_ |
| **Implementation authorization** | Separate from approval — owner must also authorize applying threshold to S6-B verdict |
| **Blocks** | S6-B PASS verdict; 1,024-region campaign |
| **Does NOT block** | S1–S5, S6-A, S6-C, S6-D |

---
**RATIFICATION NOTE (2026-12-05)**: Owner approved Option A. Criteria are binding for S6-B evaluation.
