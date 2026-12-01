# Phase 9 — Phase 8 Evidence Reconciliation

**Status:** Complete
**Date:** 2026-11-16
**Purpose:** Correct Phase 8 interpretation without rewriting Phase 8 history.

Phase 8 remains the historical record. This report records where its summary is arithmetically
wrong, where its narrative and configuration evidence disagree, where its path statements
conflict, and which Phase 8 conclusions require qualification.

---

## 1. Gate arithmetic [measured from Phase 8 gate table]

Phase 8 recorded:

- G1–G9: 9 PASS
- G10: 1 FAIL (regional durability)
- G11–G14: 4 PASS
- G15: 1 NOT ATTEMPTED (graphical client)

Correct arithmetic: **13 PASS, 1 FAIL, 1 NOT ATTEMPTED** (15 gates).

The Phase 8 headline of "12 PASS" is arithmetically incorrect. The correct count is carried
into Phase 9. No Phase 8 file was edited.

## 2. Server configuration discrepancy [measured from files, interpreted from runtime]

| Source | Value |
|---|---|
| Phase 8 `server.properties` (file) | `difficulty=normal`, `spawn-animals=true`, `spawn-monsters=true` |
| Phase 8 narrative | peaceful, mob spawning disabled, no random ticks |
| Runtime gamerules used for controlled runs | `doMobSpawning=false`, `randomTickSpeed=0`, plus day/weather/fire controls |

**Reconciliation:** server properties and gamerules are different configuration layers.
`difficulty` and the `spawn-*` properties are server property defaults; `doMobSpawning` and
`randomTickSpeed` are world gamerules applied at runtime. A peaceful narrative is consistent
with `doMobSpawning=false` only if difficulty was also changed at runtime or the narrative was
loose. The Phase 8 log does not preserve a per-experiment gamerule dump for every run.

**Qualification:** the exact difficulty/gamerule state of each Phase 8 experiment cannot be
reconstructed with certainty from the retained evidence. Environmental-control claims that
depend on `difficulty=peaceful` are therefore marked **uncertain**, not asserted.

Phase 9 avoided ambiguity by recording the disposable server's properties and applying the
gamerules explicitly before every scenario. Phase 9's own server used `difficulty=normal`
in properties with `doMobSpawning=false`, `randomTickSpeed=0`, `doDaylightCycle=false`,
`doWeatherCycle=false`, `doFireTick=false` and `keepInventory=true` at runtime.

## 3. Mining-versus-movement dirt-path provenance [measured + interpretation]

Phase 8 reports contain both "movement produced path eligibility" and "movement did not produce
a path". The actuator/telemetry evidence resolves the conflict:

- Maximum movement corridor strength: `6.67e-7` against `1e-6` threshold → **FAIL**.
- Maximum road tendency: `0.002994` against `0.45` threshold → **FAIL**.
- Maximum movement activation: `0.01995`.
- 2,109 movement perturbations recorded.
- Mining-related influence reached path eligibility and mutated a block.
- The verified dirt path at `(184,91,200)` is attributable to mining-induced influence, not to
  movement. Movement did not cross either eligibility gate.

**Qualification:** the presence of a dirt path is not evidence of movement trails. Phase 8's
movement mechanism did not work. The mining path is valid evidence for the mining actuator.

## 4. Evidence gaps carried forward

| Gap | Disposition |
|---|---|
| Graphical-client validation (G15) | NOT ATTEMPTED in Phase 8; Phase 9 status reported separately |
| Regional durability (G10) | FAIL in Phase 8; remediated and re-tested in Phase 9 |
| Per-experiment gamerule/difficulty evidence | Not reconstructable; qualified as uncertain |
| Path provenance wording | Corrected here: mining, not movement |
| Phase 8 resource-regeneration distribution | Historical measurement only; Phase 9 profiled the cause and measured integration-step cost |
| Unexplained 17:10:51 termination | Unresolved historical incident; see `PHASE9_SERVER_TERMINATION_INVESTIGATION.md` |

## 5. What Phase 9 did not do

- It did not edit Phase 8 reports, logs or JSON.
- It did not reinterpret the Phase 8 FAIL as a pass.
- It did not reuse Phase 8 movement evidence as proof that Phase 9 movement works.
- It did not claim graphical validation from a server-side or headless observation.

## 6. Measured evidence vs interpretation

**Measured:** the Phase 8 gate table, configuration file contents, Phase 8 telemetry values and
the actuator outcome that produced the mining path.

**Interpretation:** which configuration layer explains the narrative, and the causal attribution
of the `(184,91,200)` path. The attribution follows the failing/failing/passing gates rather than
the prose in the Phase 8 narrative.
