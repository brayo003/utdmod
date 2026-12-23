# Turnover Handover State Specification (Protocol B)

**Status:** `DESIGN PROPOSAL` frozen as the implementation specification for Protocol B
(`FOUR_GENERATION_INHERITANCE_PROTOCOL.md`). Not yet executed as a Stage 3/Protocol B
experiment.

**Purpose:** ensure the inheritance arm and the reset arm differ **only** in substrate
persistence across generation handovers, and specify exactly what "reset" means.

---

## 1. Formal state model

Let the production environment state at the end of generation `g` be

```
S_g = (G_g, R_g, P_g, I_g, T_g, N_g, B_g)
```

where:

- `G_g` = substrate grid (all 13 substrate fields per cell; see §2),
- `R_g` = resource field `H × W`,
- `P_g` = agent positions `[(x0,y0), (x1,y1)]`,
- `I_g` = agent-internal policy state (PPO hidden state / RNG if any; none for scripted),
- `T_g` = episode step counter / generation step budget,
- `N_g` = environment RNG state (if any; inert for scripted IC-0 but matched),
- `B_g` = reward-accounting accumulators and `last_records` side channel.

At handover `g → g+1`, a transition `H_arm` is applied:

```
inherit:  S_{g+1} = H_inherit(S_g) = (G_g, R'_g, P'_g, I'_g, 0, N'_g, B'_g)
reset:    S_{g+1} = H_reset(S_g)   = (G_blank, R'_g, P'_g, I'_g, 0, N'_g, B'_g)
```

where:

- `G_blank` is the blank production substrate grid from `env.reset()`: all 13 fields at
  their initial values (`activation=0`, `memory=0`, `transport=0`, `fieldDepth=0`,
  `baseline=0`, `externalInput=0`, `structuralResistance=0.5`, timers/exposures/extent=0).
- `R'_g`, `P'_g`, `I'_g`, `N'_g`, `B'_g` are produced by the **same** handover rule in both
  arms. The only difference is `G_g` vs `G_blank`.

**Invariant:** `H_inherit` and `H_reset` are identical except for the substrate grid
replacement. No resource reset, position change, action availability change, reward
accounting change, step-budget change, or RNG change may be applied in one arm only.

---

## 2. Handover state table

| State component | Inheritance arm | Reset arm |
|---|---|---|
| `A` field (activation) | Preserve | Reset to blank initial (`0.0`) |
| `M` field (memory) | Preserve | Reset to blank initial (`0.0`) |
| `D` field (fieldDepth) | Preserve | Reset to blank initial (`0.0`) |
| `B` field (baseline) | Preserve | Reset to blank initial (`0.0`) |
| `S` field (structuralResistance) | Preserve | Reset to blank initial (`0.5`) |
| Other 8 substrate fields (transport, externalInput, timers, burstEwma, activationExposure, flowExposure, extentE, etc.) | Preserve | Reset to blank initial (all `0.0`) |
| Resource field `R` | **Same treatment in both arms** (Protocol B primary: preserve; see §4) | **Same treatment** |
| Agent position (active + parked) | Matched spawn/park positions | Matched spawn/park positions |
| Agent internal state (scripted controller / policy state) | Same treatment; fresh generation controller initialized identically | Same treatment |
| Spawn position | Matched documented start position | Matched documented start position |
| Episode/generation budget | 400 steps | 400 steps |
| Reward accumulation | Continuous accounting over all generations | Continuous accounting over all generations |
| Random-number state | Matched protocol (env seed inert under IC-0; if stochastic, saved/restored identically) | Matched protocol |
| Environment step counter `t` | Reset to 0 at generation start in both arms | Reset to 0 at generation start in both arms |
| `last_records` | Cleared at generation start in both arms | Cleared at generation start in both arms |
| Coupling permutation cache (`_perm_idx`) | Same treatment (production default kappa=0 makes it numerically inert) | Same treatment |
| Expired agent | Parked ≥10 cells from trace and forced REST (no impulses) | Parked identically and forced REST |

---

## 3. Reset rule (exact)

At each handover `g ∈ {0,1,2}`:

1. Park the expired agent at `(31,31)` (distance 15 from target `(16,16)`) and force REST.
2. Set the new active agent position to the registered spawn position (same in both arms).
3. Set `env.t = 0`; clear `env.last_records`.
4. Apply the **same** resource rule in both arms:
   - Protocol B primary: **preserve** the resource field (no reset in either arm);
   - alternative (must be frozen before execution if chosen): reset resource to
     `initial_resource = 100.0` in **both** arms.
5. In the **reset arm only**, replace `env.grid` with a fresh blank production grid:
   `AccelGrid(list(env.grid.coords), env.grid.p)`.
6. In the inheritance arm, leave `env.grid` untouched.
7. Reward accumulation continues across generations (no reset of the running total).

The wrapper implementation is in `scripts/turnover_handover.py`
(`apply_handover`, `blank_substrate_grid`, `snapshot_handover_state`,
`run_generation`). It never modifies `ma_env.py` or production source.

---

## 4. Resource treatment decision

Stage 2 reconciliation showed:

- Matched resource **reset** in both arms reproduces the supplied reference reset total
  176.0 and inheritance 266.093.
- Matched resource **preserve** in both arms gives reset total 140.927 (resource depletion
  at the single harvest site) and inheritance 266.093.

Both are valid matched treatments. For Protocol B, the primary treatment is **preserve
resource in both arms**, because the experiment is designed to isolate *substrate*
inheritance and must not introduce a second environmental reset difference. The alternative
matched-reset treatment may be run as a pre-registered sensitivity condition, but the same
treatment must be used in both arms in every condition.

---

## 5. Testable implementation specification and validation

The following tests are implemented and passed in
`scripts/validate_stage2_and_design.py` (results in `results/validation_results.json`):

1. **Inheritance preserves substrate exactly:** post-handover substrate state equals
   pre-handover substrate state for every cell.
2. **Reset yields blank production state:** every cell has `A=M=D=B=0`,
   `S=0.5`, and other substrate fields at initial values.
3. **Only substrate differs:** after applying both handovers to identical states,
   `resource` arrays are exactly equal, positions and step counters are identical, and only
   the substrate grid differs.
4. **Reward accounting identical:** with identical actions on cells unaffected by the trace,
   both arms produce identical reward components (within floating-point tolerance `1e-12`;
   inherited far-field substrate tail can produce ~1e-16 numerical differences).
5. **Matched resource reset:** when `reset_resource=True`, both arms receive exactly the
   same resource array (`100.0` everywhere).
6. **Position/budget matching:** both arms have the same active/parked positions, spawn
   position, 400-step budget, and continuous reward accounting.

No handover test has failed.
