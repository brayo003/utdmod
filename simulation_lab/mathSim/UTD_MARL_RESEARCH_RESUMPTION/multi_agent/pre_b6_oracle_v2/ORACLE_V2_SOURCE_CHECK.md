# ORACLE V2 — STAGE 0 SOURCE CHECK (read-only)

**Governing spec:** `ORACLE V2 EXPERIMENT SPEC — Pre-B6 Dwell-Then-Rest Feasibility Diagnostic`
(check.txt, prompt 1).
**Stage:** 0 (source check). **Date:** 2026-12-13.
**Isolation:** all v2 code/artifacts in `multi_agent/pre_b6_oracle_v2/`. No production env, reward,
substrate, B5/B5.1/2b-D artifact or checkpoint modified.
**Companion:** `ORACLE_V2_SOURCE_CHECK.json` (machine-readable; produced by
`oracle_v2_sourcecheck.py`, which also performs the live IC-0 check).

---

## Summary

| item | result | verdict |
|---|---|---|
| §4.1 snapshot-free (blank-M) start | `reset()` → `Grid(State())`; `resource=full(100)` | **CONFIRMED** |
| §4.1 field zero-init | A=M=D=B=0; **S=0.5** (not 0) | **CONFIRMED (with nuance)** |
| §4.2 sender start (B5) | agent 0 at `CENTER=(16,16)` | **CONFIRMED** |
| §4.3 Stage 2b-D patch-location set | `CENTRES` = **5** frozen centres | **PARTIAL → decision required** |
| §4.3 receiver start distance 6–8 | within 2b-A registered `DISTANCES=[4,6,8,10,14]` | **CONFIRMED** |
| protected-source hashes | recorded in the JSON | **DONE** |

---

## §4.1 — Initial condition (blank start)

**To confirm:** that `make_b51_env` supports a snapshot-free start, and that its fields initialise to zero.

**Mechanism.** `faithful_marl_env.FaithfulMARLEnv.reset()`
(`UTD_STAGE_C_CALIBRATION/scripts/faithful_marl_env.py:75-78`):

```python
self.grid = Grid(coords, self.p)                                   # every cell = State()
self.resource = np.full((self.h, self.w), float(self.initial_resource))   # 100.0
```

`Grid.__init__` (`scripts/java_faithful_substrate.py:607-610`) sets `self.states = {c: State() …}`,
and `State` defaults (`java_faithful_substrate.py:507-520`) are:
`activation=0, memory=0, transport=0, fieldDepth=0, baseline=0, externalInput=0,
structuralResistance=0.5`. The frozen B5 snapshot is applied **only** if `restore_episode_two` /
`restore_at` is called explicitly; nothing applies it on `reset()`.

**Live verification** (`oracle_v2_sourcecheck.py`, `make_b51_env("A", seed=1100).reset()`):

| quantity | value |
|---|---|
| max A over grid | **0.0** |
| max M over grid | **0.0** |
| max D / max B | 0.0 / 0.0 |
| structuralResistance S | **0.5** everywhere |
| resource | **= 100.0 everywhere** (`all_equal_initial = true`) |

**Verdict — CONFIRMED.** `make_b51_env` supports a snapshot-free start; a blank-M start is real
(M=0 everywhere), so on IC-0 the sender is the only possible M source — exactly what makes a
stigmergy claim attributable (and removes v1's flaw, where the frozen snapshot already held
M≈0.22–0.28 at the target with no sender).

**Nuance to register.** "All fields zero" is not literally true: **S initialises to 0.5**, the
production default. IC-0 must be registered as
`{A=M=D=B=0, S=0.5, resource=100.0}` — which matches Stage 2b-D-A's own description of the
homogeneous base field ("structuralResistance = 0.5; A, M, D, B ≈ 0 far away").

---

## §4.2 — Sender start position in B5

**To confirm:** the sender's start position in B5 (reuse unchanged).

**Evidence.** `ma_runner.assign_roles` defaults to roles `(0, 1)` (agent 0 = sender). The
registered B5.1 harness restores positions as
`R.restore_episode_two(env, snap, [CENTER, RECEIVER_START], seed, 0)`
(`multi_agent/b5_1_direct_m/b51_fidelity.py:62`) and correspondingly in `b51_eval.py:235`.

**Verdict — CONFIRMED.** Sender = **agent 0**, start = **`CENTER = (16,16)`**; receiver = agent 1,
start = `RECEIVER_START = (16,20)`. Reuse unchanged; the v2 `DwellThenRestSender` start is
`CENTER` (the target), matching `ScriptedSender`'s approach geometry.

---

## §4.3 — Configuration set (target cells + receiver starts)

**To confirm:** target cells reuse the Stage 2b-D registered patch-location set; if unavailable,
register 8 cells before any run. Receiver start at Manhattan distance 6–8 from the target.

**The Stage 2b-D registered patch-location set** (`diagnostics/stage2b_d_gate2_common.py:33-41`):

```python
CENTRES = [(16, 16), (12, 13), (20, 14), (13, 20), (19, 19)]     # Stage 2b-D-A validated set
TRAIN_CENTRES = [(16, 16), (12, 13), (20, 14), (13, 20)]
HOLDOUT_CENTRE = (19, 19)
```

with `patch_cells(centre)` = the 4 von-Neumann neighbours of the centre (e.g. for (16,16):
`{(16,15),(16,17),(15,16),(17,16)}`), and `R_WINDOW = 7`.

**Findings.**
- The Stage 2b-D set is **5 centres**, not 8. **v2 requires 8 configurations** → the §4.3 fallback
  applies: **8 target cells must be registered before any run. (DECISION REQUIRED.)**
- 2b-D starts are at **Manhattan distance 4** (`D4_EVEN`/`D4_ODD`), *not* 6–8.
- The "6–8" start distance matches the **2b-A** opportunity geometry
  (`diagnostics/stage2b_a_opportunity.py:62`: `DISTANCES = [4, 6, 8, 10, 14]`), which includes 6
  and 8. So 6–8 is a legitimate v2 choice drawn from the 2b-A registered range (the spec's phrase
  "matches the 2b-A opportunity geometry" is correct; 2b-D itself is distance-4).

**Verdict — PARTIAL; one registration decision needed:** choose the **8 target cells** (and their
distance-6–8 receiver starts). Options are presented to the operator before Stage 1.

---

## Protected-source hashes (recorded)

`b51_common.protected_hash_manifest()` (faithful_marl_env, java_faithful_substrate,
phase8_stage3_env, accelerated_substrate, stagec_backend, ma_env, ma_runner, ma_sender, b51_*,
stage2b_b_ppo, …) plus `stage2b_d_gate2_common.py` — full SHA-256 list in
`ORACLE_V2_SOURCE_CHECK.json` (`protected_hashes`, `extra_dependency_hashes`). These are recorded
**before** any v2 execution and will be re-checked in the Stage-4 integrity report.

---

## Blockers / open items

1. **8-target-cell registration (blocking Stage 1).** The 2b-D set has 5 centres; v2 needs 8.
   Must be registered before any run.
2. Nothing else blocking. All other §4 items are CONFIRMED from source; no missing dependency.
