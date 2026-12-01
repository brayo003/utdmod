# Combined road + ecology runs (C1/C2)

## Site and setup

A new grass lane at `z=1396, x=-1276..-1240` was used (`route c1`). It crosses a natural
5-column stone outcrop at `x=-1246..-1242`, so the same lane exercises both road formation and
terrain protection. A region was bootstrapped by real `#mine stone` at the adjacent outcrop
(`x≈-1244, z≈1401`); no UTD state was seeded.

The first bootstrap attempt at the old road centre (`C1_mine00/01.json`) produced
`regions total=0` because Baritone stalled after 9 blocks at y=65; it is retained as a
negative-control/limitation, not used for C1.

## C1 — road traffic inside an active region (PASS)

Bootstrap (`C1b_mine01.json`): region **identity 1**, chunk `[-78,87]`, 130 blocks mined,
maturity 0.0497, `DORMANT`, history mining-only.

12 real passes, checkpoints at 4/8/12:

| Pass | Worn columns | `dirt_path` | Cells | Region chunks | Region age | State |
|---:|---:|---:|---|---:|---:|---|
| 0 | 0 | 0 | 60 NATURAL | `[-78,87]` | 115 | DORMANT |
| 4 | 0 | 0 | 56 NATURAL, 4 INITIAL | `[-78,87]` | 175 | DORMANT |
| 8 | 2 | 2 | 49 NATURAL, 10 INITIAL, 1 TRAIL | `[-78,87]` | 265 | DORMANT |
| 12 | 22 | 22 | 48 NATURAL, 9 TRAIL, 3 INITIAL | `[-78,87]` | 355 | DORMANT |

The region identity and owned chunk **never changed or disappeared** while 12 real passes
were driven through it, and 3 of the 22 worn columns lie inside the owned chunk. C1 **PASS**.

## C2 — road persistence and recovery interaction

After the passes, all traffic stopped and the world was left idle for 248 s with checkpoints
every ~60 s.

| Checkpoint | `dirt_path` | Region | `lowTensionTicks` | Succession stage | `succession.updated` |
|---|---:|---|---:|---|---:|
| pass12 | 22 | identity 1, 1 chunk | 0 | HEALTHY | 0 |
| +60 s | 25 | identity 1, 1 chunk | 0 | HEALTHY | 0 |
| +123 s | 25 | identity 1, 1 chunk | 0 | HEALTHY | 0 |
| +185 s | 25 | identity 1, 1 chunk | 0 | HEALTHY | 0 |
| +248 s | 25 | identity 1, 1 chunk | 0 | HEALTHY | 0 |

- **Idle persistence: PASS.** The surface gained three late-sampled path columns immediately
  after stopping, then stayed exactly 25 `dirt_path` for the rest of the window; no path
  reverted to grass, and the region did not split/merge.
- **Active ecological recovery: NOT EXERCISED.** `lowTensionTicks` remained 0 and
  `succession.updated` remained 0 for the whole window. This is the same disabled-manager
  cause as E3/E4, not a recovery threshold failure. Therefore the claim "ecological recovery
  cannot erase a road" is **INCONCLUSIVE in this build** — the road persistence half is
  demonstrated, the recovery half cannot run.
- **Coarse-dirt margin survival:** the C1 lane produced no coarse dirt (0 columns), so it
  cannot test margins. The straight and branch roads' 19 `coarse_dirt` columns survived the
  clean server restart byte-for-byte (`70_PERSISTENCE`), which is persistence evidence, not
  recovery evidence.

## Verdict

| Item | Status |
|---|---|
| C1 road forms inside a live region and region survives traffic | **PASS** |
| C2 road survives idle/abandonment window without decay | **PASS** |
| C2 road survives an *active* ecology recovery transition | **INCONCLUSIVE** (recovery manager disabled) |
