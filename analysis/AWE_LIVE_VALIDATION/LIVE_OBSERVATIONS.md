# LIVE OBSERVATIONS — runtime behaviour recorded during Run 1

These are behaviours observed on the live server that are relevant to the
interpretation of the evidence. None of them is a change to the simulation
equations; none required a source change. They are recorded so that the
methodology of the affected experiments can be audited.

---

## O-1. `/tick freeze` does not pause the UTD simulation

**Observed:** 2026-11-21, `world_s2`, fixed jar `d586d92d…`.

`/tick freeze` in Minecraft 1.20.4 stops **world time** (`/time query gametime`
is constant) but the server tick loop still runs. UTD advances its substrate on
the Fabric `ServerTickEvents.END_SERVER_TICK` hook
(`TensionServerTick.onEndServerTick`, integration every 5 `tickCounter` units),
and that hook has no frozen-state guard. Consequently the UTD simulation keeps
integrating while the game reports "The game is frozen".

Measured directly, with the world frozen and zero players online:

| Read | world tick | TEST (153,305) M | CONTROL (155,305) M |
|---|---|---|---|
| 0 s | 476596 | 0.184481 | 0.177454 |
| 2 s | 476596 | 0.185613 | 0.178575 |
| 4 s | 476596 | 0.186740 | 0.179692 |
| 6 s | 476596 | 0.187863 | 0.180693 |

World time is pinned while Memory advances monotonically in both chunks.

**Implication for measurement.** A "frozen" measurement window is *not* a
paused simulation: the number of integration steps is larger than
`Δgametime / 5`, and the extra steps are invisible to the world-tick label.
A frozen window can therefore neither label samples in true simulation ticks
nor support a "within N ticks" claim.

**Consequence for the campaign.** Stage 2 S2-E was re-run with the server
running normally (run 4, `S2E4_samples.json`). Runs 1–3 used
`/tick freeze` + `/tick step`; their records are kept in
`runtime/S2E_samples.json`, `runtime/S2E2_samples.json` and
`runtime/S2E3_samples.json` and are superseded by run 4 for quantitative
claims. The qualitative result of run 3 and run 4 is the same; only the tick
labelling differs.

**Not fixed.** The campaign forbids non-structural source changes, and the
S2-E procedure does not require frozen ticks. The behaviour is a platform
interaction (the mod hooks server ticks, which vanilla's freeze does not stop),
not a simulation-equation defect. It is recorded here and in
`STAGE2/S2-E.md`.

---

## O-2. RCON observation latency

The campaign RCON client (`runtime/rcon.py`) drains extra response packets for
150 ms after each command so that multi-line feedback is never truncated. That
is correct for evidence capture but adds 150 ms (~3 ticks) to every command.

For the "increase within 5 ticks" probe, a 10 ms drain was used
(`runtime/s2e_tickprobe.py`), which makes a `chunkinfo` round trip ~10 ms
(~0.2 tick). This is the only place where the shorter drain is used; all
evidence captures use the full drain.

---

## O-3. `/tick step Nt` is asynchronous

`/tick step Nt` prints "Stepping N tick(s)" and returns immediately; the ticks
are then executed at the target tick rate and take real time (100 ticks ≈ 4 s).
A script that captures immediately after the command reads the world before the
step has run. `runtime/s2e_run3.py` waits until `gametime` has reached the
requested target and then confirms the frozen state; runs 1–2 did not, which is
why their settle windows were too short.
