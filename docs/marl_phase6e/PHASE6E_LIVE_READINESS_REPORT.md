# Live readiness

**Status: PARTIAL — server-side pathway validated, client-side protocol not tested.**

---

## Summary

The Phase 6E cohort established that the Task D production pathway is reliable for headless
dedicated-server execution. The causal contrast is large and significant. The system is ready
for the server-side component of a live experiment. Client-side steps (player setup, window
focus, screenshots, biome baseline, client-close resume) remain untested.

---

## Restart recovery

**Server restart.** The `TaskDTelemetry` static-init crash was reproduced, diagnosed, and fixed.
The server now boots reliably against an existing telemetry ledger.

**Episode interrupt.** A controlled interruption during an episode produced a durable
`abort_not_resume` record and rejected the same trial ID on re-use. The coordinator does not
attempt to resume interrupted episodes; this is explicit policy.

**Episode identity.** Each trial uses a UUID-prefixed trial ID generated at episode start. The
telemetry ledger is the authority on trial identity. Duplicate starts are rejected.

**Duplicate contribution prevention.** A0 pulses are submitted with operation IDs. The
contribution service checks for duplicate operation IDs within an active episode.

---

## Experimental integrity

- 80 trials produced consistent substrate publication epochs (A1 at 7, A2 at 13 in standard
  conditions; A2 at 9 in C_RELAY_DELAYED).
- No trial was excluded; no trial was silently restarted.
- The pre-repair receiver race condition is documented and fixed. The D_BOTH_WRONG regression
  check (seed 4102) passed with three `pending_spawn_ready` records and a full ledger.
- Frozen model hashes are unchanged (before/after files in evidence directory).

---

## Outstanding items before live campaign

The following must be addressed before authorizing the live experimental campaign:

| Item | Status | Required for live |
|------|--------|:-----------------:|
| Client-side protocol (focus, screenshots, player setup) | Not tested | Yes |
| Fresh-world biome baseline | Not tested | Yes |
| Client-close resume procedure | Not tested | Yes |
| Persistent-world substrate baseline (non-fresh) | Not tested | Recommended |
| Skeleton compatible combat policy | Not present | No (skeleton HOLD is acceptable) |
| Combined Task D + skeleton enabled stress test | Partial | Optional |

No items in the "Required for live" column have blocking implementation defects — they are
protocol steps that require a Minecraft client to verify.

---

## What Phase 6E establishes

- Task D producer→substrate→relay→substrate→receiver causal chain: **verified**
- All eight conditions operational: **verified**
- Primary causal contrast (B_SHARED − D_RELAY_WRONG): t=6.000, d=1.897, **verified**
- Fabric server entity construction, role assignment, scheduling: **verified**
- Durable JSONL telemetry with correct restart behaviour: **verified**
- Skeleton controller HOLD (correct compatibility behaviour): **verified**
- Configuration isolation: **verified**

## What Phase 6E does not establish

- Client-side gameplay experience or player-facing behaviour
- Live campaign causal result (not started; separate authorization required)
- Learned skeleton combat (no compatible policy tested)

---

## Evidence classification

| Level | Status |
|-------|--------|
| Implemented | ✓ |
| Compiled | ✓ |
| Unit-tested | ✓ |
| Fabric-server-tested | ✓ 80 trials |
| Causally validated | ✓ |
| Not tested | Client-side protocol |
