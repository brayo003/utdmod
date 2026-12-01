# OD01_STATUS.md

Programme: `FINAL_AWE9_CLOSURE`
Evidence directory: `analysis/FINAL_AWE9_CLOSURE/`

---

## 1. Status: OD-01 IS NOT APPROVED

No owner-approved MSPT threshold exists. This document does not create one.

The existing proposal is at `analysis/FINAL_PRE_LIVE_CLOSURE/A6_OD01_THRESHOLD_PROPOSAL.md`.
It has not been accepted.

---

## 2. Provisional engineering safety criterion (not owner approval)

For the purpose of this programme's acceptance campaign, the following provisional criterion
is used:

**Provisional criterion:** Integration P99 slice time ≤ 50 ms at the validated scale point.

This is derived from the standard Minecraft 20 TPS nominal tick budget of 50 ms. It is a
headless component time, not live MSPT. Live MSPT includes entity ticking, chunk I/O,
networking, GC and all other server work on top of UTD.

**This criterion is explicitly labelled as provisional and engineering-only. It is not owner
approval. It does not authorise production deployment at any scale.**

---

## 3. Evidence against provisional criterion

`[MEASURED]` Sustained-load campaign (300 steps), P99 integration slice time:

| Regions | Chunks | P99 (µs) | P99 (ms) | ≤ 50 ms? |
|---|---|---|---|---|
| 16 | 144 | 1985 | 2.0 | **PASS** |
| 64 | 576 | 3991 | 4.0 | **PASS** |
| 256 | 2304 | 14393 | 14.4 | **PASS** |
| 1024 | 9216 | 59640 | 59.6 | **MARGINAL** (exceeds 50 ms) |

**Engineering gate:** ≤256 regions / 2304 chunks passes the provisional P99 ≤ 50 ms criterion.
1024 regions / 9216 chunks exceeds it at P99 (59.6 ms headless).

**Implication:** Live server deployment should initially target ≤256 loaded regions.
1024-region capacity requires owner-approved threshold calibrated against live MSPT data.

---

## 4. Prior scale data for context

From `analysis/FINAL_PRE_LIVE_CLOSURE/A6_OD01_THRESHOLD_PROPOSAL.md` (full production
component batch, not integration-only):

| Regions | Full batch median (ms) | Full batch P99 (ms) |
|---|---|---|
| 16 | 16.11 | 79.66 |
| 64 | 20.99 | 58.92 |
| 256 | 66.46 | 260.92 |
| 1024 | 165.91 | 305.19 |

These include actuator dispatch (the dominant cost). The integration-only numbers from this
programme are substantially lower. The full-batch numbers remain the best available proxy for
live MSPT until a live campaign is run.

---

## 5. What OD-01 approval would require from the owner

The owner must specify:
- An acceptable MSPT headroom for UTD at a specific loaded-region count.
- Whether the headroom applies to substrate integration alone or to the full UTD tick budget.
- The reference machine configuration.

Until that decision is made, the AWE-9 gate receives **PARTIAL PASS** (engineering complete,
owner approval required for the 1024-region scale).

The engineering gate at ≤256 regions is considered satisfied by the provisional criterion.
