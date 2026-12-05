# Final Design Decisions — Recovery Completion, Crash-Safe Packet Processing, Discrete History Integration

Status: **READ-ONLY DESIGN DECISION RECORD**
Recorded: 2026-12-04
Repository: `/home/lenovo/Git/new_world`
Branch: `defect-correction-baseline`
HEAD: `a63713efcdd286e643ed9a331043da7b9556f75f`
Remote: `git@github.com:brayo003/utdmod.git`

> This document resolves the three remaining technical ambiguities before production implementation:
> (1) recovery completion semantics, (2) crash-safe disturbance-packet application and
> acknowledgement, and (3) exact discrete disturbance-history integration. It creates exactly one
> file. It does **not** modify production source, coefficients, thresholds, configuration, the JAR,
> Minecraft, or Git state. It preserves the 30 modified tracked files and 18 untracked entries
> recorded at the start. All numerical tables are **design derivations** from the stated equations,
> not production evidence: no Java class was executed and no Minecraft run was launched.

**The final gate is stated once, in §8.**

Evidence tags used throughout:

| Tag | Meaning |
|---|---|
| `[SOURCE]` | Read directly from production source, the persisted NBT schema, the decompiled vanilla lifecycle, or the recorded artifact at the cited path/line. |
| `[DERIVATION]` | Mathematical consequence of the cited source equations, parameters, or the corrected design equations. |
| `[DESIGN]` | A decision or proposal in this document. **Not implemented and not production evidence.** |
| `[OBSERVATION]` | Measured from a recorded run, replay artifact, or existing artifact. Not a live validation. |
| `[UNRESOLVED]` | A question this document deliberately leaves to the owner, with options and a recommendation. |

---

## 0. Decision summary and delta against the closure

`[DESIGN]` The three ambiguities are decided as follows.

| # | Ambiguity | Decision in this document | State |
|---|---|---|---|
| 1 | Recovery completion | **D-authoritative completion.** Complete only when `D_next <= D_COMPLETE`. If `R_next >= R_COMPLETE` while `D_next > D_COMPLETE`, saturate `R` and continue repair; never erase material `D`. The proposed `D OR R` rule is rejected. | Resolved |
| 2 | Crash-safe packet application and acknowledgement | **Single-compound atomic commit.** Co-locate the pending queue, `nextSequence`, `regionalAck`, `localAck`, and both consumers' ecology state in the existing `RegionPersistentState` (`utd_region_state.dat`), whose `save(File)` is already atomic. Apply + ack are committed together; replay is idempotent by `sequence <= ack`. | Resolved; durability level is an owner decision |
| 3 | Exact discrete history integration | **B: inject-then-decay.** Apply the step's summed event energy as one impulse at the step boundary, then exact homogeneous decay `a = exp(-dt/tau_H)`. Sum events before injection; order-independent within a step. Replace closure eq. 2.4. | Resolved; C is the owner alternative |

`[DERIVATION]` The decisions change three specific results in `DESIGN_CLOSURE_CORRECTIONS.md`. Every
other corrected fact in that document remains authoritative.

| Item | Closure value | This document | Reason |
|---|---|---|---|
| Completion condition | `D_next <= D_COMPLETE OR R_next >= R_COMPLETE` (§4.5 step 13) | `D_next <= D_COMPLETE` only | The OR rule erases material `D`; see §2 |
| Packet commit substrate | Independent acks; "persist state and ack in the same atomic write" if possible; otherwise an applied-sequence set (§6.2, §6.7) | One `RegionPersistentState` compound; the existing atomic `save` is the sole commit point | Vanilla `PersistentStateManager.save()` is per-file, not group-atomic; two `.dat` files cannot be committed together; see §3 |
| History recurrence | `H*a + (1-H)*b` (eq. 2.4) | `a*(H + (1-H)*b)` | Eq. 2.4 is an inconsistent operator split; B is exact for a boundary impulse; see §4 |
| `H*(9)` at `U=0.1489`, `T=9` | `0.760191` | `0.758214` | B vs D-split |
| `E_gate` at `T=9` | `0.021688` | `0.021885` | B vs D-split |
| `T_gate` at `U=0.1489` | `98.40` steps (integer `99`) | `96.67` steps (integer `97`) | B vs D-split |

`[DESIGN]` The qualitative conclusion of the closure is unchanged: at the observed delivery rate the
discrete equilibrium history is far above the `H_q = 0.30` recovery gate. Under B,
`H*(9) = 0.7582 = 2.53 * H_q`, so recovery remains suppressed under sustained observed delivery.

---

## 1. Source provenance

### 1.1 Design documents read

`[SOURCE]` All seven existing documents in
`analysis/AWE_LIVE_VALIDATION/ECOLOGICAL_REDESIGN_2026-12/` were read in full:

| Document | Role in this record |
|---|---|
| `DESIGN_CLOSURE_CORRECTIONS.md` | **Authoritative corrected baseline.** Canonical equations §2, deterministic ordering §4.2, completion §4.5, packet contract §6, persistence §7, owner decisions §14. Superseded here only on the three items in §0. |
| `ECOLOGICAL_DYNAMICS_DERIVATION.md` | Original H/D/R/S equations, design simulations, and the explicit unresolved pre/post-event H question (§10). |
| `ECOLOGICAL_ARCHITECTURE_REDESIGN.md` | Field reuse, E/B coupling, A–H properties, and the original single-high-water packet proposal. |
| `DISTURBANCE_ACCOUNTING_AUDIT.md` | D-1..D-14, causal map, packet schema, single-high-water proposal, split/merge. |
| `WEATHER_THRESHOLD_ANALYSIS.md` | Weather context; not central to these three decisions. |
| `S3B_REACHABILITY_ANALYSIS.md` | Reduced-model break-even, qualified by the closure. |
| `IMPLEMENTATION_AND_VALIDATION_PLAN.md` | CP-1..CP-8, test families, sequencing. |

### 1.2 Production source and persisted schema read

`[SOURCE]` The following were read directly. Line ranges are from the working tree at HEAD
`a63713efcdd286e643ed9a331043da7b9556f75f`.

| Path | What was verified |
|---|---|
| `src/main/java/com/utdmod/ecology/SuccessionModel.java` | `update` at 314; `degrade` at 391; `recover` at 407; `increment = RECOVERY_RATE * support * regenerationPotential` at 410; `D -= increment * RECOVERY_DEGRADATION_RELIEF` at 413; completion `R >= MAX_PROGRESS || D <= 0` at 427-431; constants `RECOVERY_RATE=0.25`, `RECOVERY_DEGRADATION_RELIEF=0.7`, `MAX_PROGRESS=4.0`, `STABILITY_RESISTANCE=0.6`. |
| `src/main/java/com/utdmod/ecology/SuccessionState.java` | Persisted keys `stage`, `degrade`, `recover`, `ground`, `veg`, `regen`, `stability`, `soil`, `updated`, `lastDisturbance`; `lastDisturbanceTick` is persisted by `SuccessionState`. |
| `src/main/java/com/utdmod/ecology/LocalEcologyState.java` | `copy()` at 193 and `fromNbt()` at 246 **omit `lastDisturbanceTick`**; the succession block copies stage, degradation, recovery, ground, vegetation, regeneration, stability, soil, and update tick but not the last-disturbance tick. |
| `src/main/java/com/utdmod/core/RegionPersistentState.java` | Schema v2; `FILE_ID = "utd_region_state"`; attached to the overworld's persistent-state manager so one file covers every dimension; region records contain `history` and `succession`; `localUnits` contain `LocalEcologyState`; atomic `save(File)` at 383-415 writes `root` under `NbtHelper.DATA_KEY`, writes `file.tmp`, `FileChannel.force(true)`, then `ATOMIC_MOVE`; `setDirty(false)` runs in `finally` even on failure. |
| `src/main/java/com/utdmod/tension/ChunkTensionData.java` | Separate `PersistentState` registered as `chunk_tension_data`; substrate state is **not** co-located with `RegionPersistentState`. |
| `src/main/java/com/utdmod/ecology/RegionEcologyManager.java` | `pendingDisturbances` is a static in-memory `LinkedHashMap<ChunkPos, List<PendingDisturbanceEntry>>` at 193; it is keyed by `ChunkPos` only; no persistence of pending packets or acks. |

### 1.3 Vanilla persistence lifecycle read

`[SOURCE]` The decompiled 1.20.4 sources in the local Loom cache were read (no Minecraft launch):

| Vanilla class | Verified behaviour |
|---|---|
| `net.minecraft.world.PersistentState` | `save(File)` returns immediately if not dirty; otherwise calls `NbtIo.writeCompressed(nbt, file)` **directly on the target file**. The vanilla base write truncates/rewrites in place and is **not** atomic. |
| `net.minecraft.world.PersistentStateManager` | `save()` iterates `loadedStates.forEach((id, state) -> state.save(getFile(id)))`. Each state is saved to its **own** file, sequentially. There is **no group-atomic commit across `.dat` files**. |
| `net.minecraft.server.world.ServerWorld` / `MinecraftServer` | `ServerWorld.saveLevel()` and `MinecraftServer.save(...)` invoke the manager on autosave/shutdown. The durability point is the save; there is no per-mutation fsync. |

`[DERIVATION]` The only way to get an atomic commit across the pending queue, both acknowledgements,
and both consumers' ecology state is to put all of them in **one** `PersistentState` file whose
`save` is atomic. `RegionPersistentState` is that file: it already contains both the regional
`SuccessionState` and the local `LocalEcologyState`, and its `save` override is atomic. Splitting the
bus into `ChunkTensionData` or a new `.dat` would reintroduce a two-file window.

### 1.4 Artifact identities and workspace state

`[SOURCE]` The following identities are distinct and must not be conflated.

| Artifact | Identity |
|---|---|
| Deployed session-01 JAR | SHA-256 `60873519aa1c04c5c63f4baf2dc82c82f1728cb45d4df59ea6235bdeeb80946e`, build `20261130_173305`, recorded commit `6a997755b235f5bd84590bc8d583b8cd8560973e`, `dirty=true` |
| Current `build/libs` artifact | SHA-256 `31dc8d23dfc466b29ddd308fe9d1a419509dfd9ceca19d20a2c62a37e44be24f` |
| Working tree at start | branch `defect-correction-baseline`, HEAD `a63713efcdd286e643ed9a331043da7b9556f75f`, 30 modified tracked files, 18 untracked entries |

`[OBSERVATION]` The deployed JAR and the current build are different artifacts. No claim in this
document is a live validation of either. The design numbers in §2 and §4 are `[DERIVATION]` only.

### 1.5 Method and non-claims

`[DESIGN]` The numerical comparisons in §2 and §4 were computed in a scratch Python script from the
equations and constants quoted in the cited documents. The script is not a production harness and is
not part of the repository. It did not read or write production state.

`[DESIGN]` This document does not claim:

- that any production code implements the decisions;
- that the design numbers equal deployed behaviour;
- that S3-B, S3-F, or any acceptance gate has passed;
- that the three decisions remove the need for owner ratification.

---

## 2. Recovery completion — derivation and decision

### 2.1 The proposed rule and why it fails

`[SOURCE]` The deployed recovery loop is additive
(`SuccessionModel.java:391-434`):

```
increment = RECOVERY_RATE * support * regenerationPotential
          = 0.25 * support * P
R += increment
D -= RECOVERY_DEGRADATION_RELIEF * increment
   = 0.7 * increment
if (R >= 4.0 || D <= 0.0):
    R = 0; D = 0; stage = HEALTHY
```

`[SOURCE]` The closure replaced the asymptotic continuous law with explicit thresholds and kept the
same disjunction (`DESIGN_CLOSURE_CORRECTIONS.md` §4.5, step 13):

```
if D_next <= D_COMPLETE or R_next >= R_COMPLETE:
    D_next = 0; R_next = 0; stage = HEALTHY
```

`[DERIVATION]` In the deployed additive model, total `D` relief accumulated by the time `R` reaches
`4.0` is exactly

```
0.7 * 4.0 = 2.8
```

independent of `support` and `P`, because both scale `R` and `D` by the same `increment`. Therefore,
starting from `D0`, the residual scar at `R = 4` is

```
D_residual = max(0, D0 - 2.8)
```

`[DERIVATION]` `D0 = 4.0` is a permitted state (`FRACTURED`, `MAX_PROGRESS = 4.0`). At `D0 = 4.0`,
`R` reaches `4.0` after 16 steps while `D = 1.2` remains. The OR rule then sets `D = 0` and
`stage = HEALTHY`, erasing `1.2` of material degradation. `1.2` is above the `EARLY_DISTURBANCE`
stage floor (`D >= 1.0`), so this is not a tail epsilon; it is a whole severity band.

`[DERIVATION]` Table: deployed additive model, `support = P = 1`, OR rule vs D-authoritative rule.
All values are computed from the source equations; they are design derivations, not a live run.

| `D0` | Steps to OR trigger | `D` at OR trigger | Material `D` erased by OR | D-authoritative steps | D-authoritative final |
|---:|---:|---:|---:|---:|---|
| 4.000 | 16 | 1.20000 | **1.20000** | 23 | `D=0, R=4` |
| 3.000 | 16 | 0.20000 | 0.20000 | 18 | `D=0, R=4` |
| 2.900 | 16 | 0.10000 | 0.10000 | 17 | `D=0, R=4` |
| 2.800 | 16 | 0.00000 | 0.00000 | 17 | `D=0, R=4` |
| 2.000 | 12 | 0.00000 (`D` completes at `R=2.857`) | 0 | 12 | `D=0, R=3.000` |
| 1.000 | 6 | 0.00000 | 0 | 6 | `D=0, R=1.500` |
| 0.500 | 3 | 0.00000 | 0 | 3 | `D=0, R=0.750` |
| 0.001 | 1 | 0.00000 | 0 | 1 | `D=0, R=0.250` |

`[DERIVATION]` The unsafe region is `D0 > 2.8`. Below that, `D` completes first (or simultaneously)
and the two rules agree. The rule is therefore not "mostly safe with a tail exception": it is unsafe
on a reachable band of the state domain, including the maximum `D0 = 4.0`. At the exact boundary
`D0 = 2.8`, decimal arithmetic reaches `D = 0` at step 16; double-precision evaluation leaves
`1.7e-16` and the D-authoritative rule completes at step 17. That one-step difference is a rounding
artifact, not a rule difference.

`[DERIVATION]` Support and regeneration potential do not change the residual; they change only the
number of steps. Table: `D0 = 4.0`, OR rule, varying `support` and `P`.

| `support` | `P` | Steps to `R=4` | `D` at `R=4` (erased) |
|---:|---:|---:|---:|
| 1.00 | 1.00 | 16 | 1.20000 |
| 0.50 | 0.50 | 64 | 1.20000 |
| 0.50 | 1.00 | 32 | 1.20000 |
| 1.00 | 0.05 | 320 | 1.20000 |
| 0.05 | 0.05 | 6401 | 1.19956 |

`[DERIVATION]` The last row differs by `4.4e-4` only because the discrete step overshoots `R=4` and
the clamp truncates the final increment. The residual is still `~1.2`, not a small tail. The
invariance is structural: `increment` scales both ladders, so the `0.7` ratio fixes the residual.

### 2.2 Continuous model

`[DERIVATION]` Under the closure's continuous equations (2.9 and 2.11) with full recovery
(`q = 1`, `P = 1`), the maximum-speed trajectories from `D0` are

```
R(t) = 4 * (1 - exp(-kappa_R * t / 4))
D(t) = D0 * exp(-kappa_D * t)
```

`[DERIVATION]` The time to `R = 4 - eps_R` is

```
t_R = (4 / kappa_R) * ln(4 / eps_R)
```

and the residual scar at that time is

```
D_res = D0 * (eps_R / 4)^(4 * kappa_D / kappa_R)
```

`[DERIVATION]` With the nominal parameters (`kappa_R = 1/20`, `kappa_D = 1/45`,
`eps_R = 1e-3`, `D0 = 4`):

```
t_R   = 663.524 s
D_res = 1.579e-6
```

`[DERIVATION]` `1.579e-6` is below `D_COMPLETE = 1e-3`, so under the nominal parameters the OR rule
and the D-authoritative rule coincide in practice. That coincidence is not a proof of safety: the
residual is a power law in the parameter ratio.

`[DERIVATION]` Table: sensitivity to `k = kappa_D / kappa_R` at `eps_R = 1e-3`, `D0 = 4`. The
nominal ratio is `k = 0.4444`.

| `k = kappa_D/kappa_R` | `D_res` | Above `D_COMPLETE = 1e-3`? |
|---:|---:|---|
| 1.0000 | 1.56e-14 | No |
| 0.4444 (nominal) | 1.58e-06 | No |
| 0.2000 | 5.25e-03 | **Yes** |
| 0.1000 | 1.450e-01 | **Yes** |
| 0.0500 | 7.615e-01 | **Yes** |
| 0.0100 | 2.871e+00 | **Yes** |

`[DERIVATION]` A slower scar repair relative to the recovery ladder (`k <= 0.2`) makes the OR rule
erase a residual above the completion epsilon, and for `k <= 0.05` it erases a residual near or above
the `EARLY_DISTURBANCE` floor. The permitted parameter domain is not restricted to the nominal ratio;
the closure itself lists `kappa_D` and `kappa_R` as calibration parameters (§14).

`[DERIVATION]` Table: sensitivity to a lower `R_COMPLETE` at `k = 0.4444`, `D0 = 4`.

| `R_COMPLETE` | `D_res` | Comment |
|---:|---:|---|
| 3.999 | 1.58e-06 | Nominal |
| 3.900 | 5.68e-03 | Above `D_COMPLETE` |
| 3.500 | 9.92e-02 | Material |
| 3.000 | 3.40e-01 | Material |
| 2.000 | 1.167e+00 | Above `EARLY_DISTURBANCE` floor |

`[DERIVATION]` Lowering `R_COMPLETE` to shorten the tail makes the OR rule strictly worse. The
completion threshold is not a free tuning knob if the disjunction is retained.

### 2.3 Maximum increments and why no fixed ratio saves the OR rule

`[DERIVATION]` Per 0.8 s step, the maximum recovery increment is

```
max_delta_R = 4 * (1 - exp(-kappa_R * dt / 4))
            = 4 * (1 - exp(-(1/20) * 0.8 / 4))
            = 0.039801
```

`[DERIVATION]` Per 0.8 s step, the maximum scar repair at `D = 4` is

```
max_delta_D = 4 * (1 - exp(-kappa_D * dt))
            = 4 * (1 - exp(-(1/45) * 0.8))
            = 0.070483
```

`[DERIVATION]` The two maxima are not tied by a fixed ratio: `max_delta_D` depends on the current
`D`, and both depend on `q` and `P`. The fact that `max_delta_D > max_delta_R` at `D = 4` does not
prove that `D` completes first, because `R` starts at `0` and `D` may start at `4`, and the
trajectories are exponential rather than linear. The residual formula in §2.2 is the correct test,
and it shows failure for plausible ratios.

`[DERIVATION]` The minimum degradation relief associated with a recovery increment is also not
bounded below by a useful positive number. In the deployed additive model, each unit of `R` gives
exactly `0.7` units of `D` relief until `D` clamps at zero; after the clamp, further `R` increments
give zero relief. In the continuous model with `q = P = 1`, the instantaneous ratio is

```
|dD/dR| = 4 * kappa_D * D / (kappa_R * (4 - R))
```

which depends on both `D` and `R`: it tends to `0` as `D -> 0` and grows without bound as
`R -> 4`. There is no positive lower bound on the relief per unit `R`. This is the structural
reason no fixed ratio can guarantee that `D` completes before `R`; the completion rule must test
`D` directly.

### 2.4 Repeated disturbance and clamp overshoot

`[DERIVATION]` An event sets `R_reset = 0` and adds to `D` (closure eq. 2.10 and 2.5). Repeated
disturbance therefore **interrupts** recovery; it cannot create the dangerous "R completes while D
remains" state. The dangerous state is the opposite: a long quiet recovery stretch from a high scar,
where `R` outruns `D`. This is exactly the post-cessation recovery scenario the model is designed to
handle, so it is not an exotic corner.

`[DERIVATION]` Clamp overshoot is the mechanism by which the OR rule fires early. `R` is clamped to
`[0,4]`; once `R` reaches `4 - eps_R`, the OR rule completes regardless of `D`. Holding `R` below
`R_COMPLETE` (or saturating it there) while `D` is material removes the overshoot trigger without
changing the repair law.

### 2.5 Decision: D-authoritative completion

`[DESIGN]` Replace the disjunction with the following deterministic rule. It is evaluated after
`D_next` and `R_next` are computed and clamped.

```
D_COMPLETE = 1e-3
R_COMPLETE = 4 - 1e-3

if D_next <= D_COMPLETE:
    D_next = 0
    R_next = 0
    stage  = HEALTHY
else:
    if R_next >= R_COMPLETE:
        R_next = R_COMPLETE          # saturate; do NOT complete
    # D remains material; keep the degradation family and continue repair
    if R_next >= R_COMPLETE:
        stage = degradationStageFor(D_next, previous)
    else:
        stage = the closure's step-13 stage family for this step
```

`[DESIGN]` Justification:

1. `D` is the physical scar; `R` is a progress counter. Completing on `R` asserts `HEALTHY` while
   the scar is still material. The completion event should be owned by the physical variable.
2. The rule **never erases material `D`**: completion requires `D <= 1e-3`, which is three orders of
   magnitude below the `EARLY_DISTURBANCE` floor (`D = 1.0`).
3. It preserves the deployed `D <= 0` completion path, so the common case (`D` completes first) is
   unchanged.
4. It terminates the asymptotic tail without a Zeno loop: `D` is driven below `1e-3` by the repair
   law, then the clamp fires once.
5. It is deterministic and uses only the already-computed `D_next`, `R_next`, and `previous` stage.

`[DESIGN]` The two asymmetric cases are explicit:

- **`D` completes, `R` does not** (`D_next <= D_COMPLETE`, `R_next < R_COMPLETE`): complete.
  Set `D = 0`, `R = 0`, `stage = HEALTHY`. The recovery counter is not a gate; the scar is gone.
- **`R` completes, `D` does not** (`R_next >= R_COMPLETE`, `D_next > D_COMPLETE`): do **not**
  complete. Saturate `R` at `R_COMPLETE`, keep `D` and a degradation-family stage, and continue
  repair while `q > 0`. On the next event, `R_reset = 0`, so the saturated state is transient.
- **Both**: complete.
- **Neither**: continue with the ordinary stage family.

`[DESIGN]` Stage precedence in the second case: because `R` would otherwise display
`MATURE_RECOVERY` while `D = 1.2`, the stage is forced to `degradationStageFor(D_next, previous)`
when `R` is saturated and `D` is material. The recovery ladder is still advanced internally for
telemetry, but it cannot promote the visible stage to `HEALTHY` or to a recovery stage that masks a
material scar. In the normal case (`R < R_COMPLETE`), the closure's recovery-stage logic is retained
unchanged.

`[DESIGN]` Owner alternative: the conservative **AND** rule
(`D_next <= D_COMPLETE && R_next >= R_COMPLETE`) also never erases material `D`. It is rejected as
the default because it delays `HEALTHY` after the scar is already gone: a unit with `D = 0` and
`R = 2.0` would remain in recovery until `R = 4`, which is a long tail with no physical scar. The
owner may select it if the product semantics require both counters to finish.

### 2.6 Numerical boundary tests for Decision 1

`[DESIGN]` These are unit-test specifications, not executed tests. Each case states the input, the
rule under test, and the required assertion.

| # | Input | Assertion |
|---|---|---|
| D1-01 | Deployed additive, `D0=4.0`, `support=P=1`, OR rule | At `R=4`, `D=1.2`; completion must **not** set `D=0`. This is the regression that fails the current OR rule. |
| D1-02 | Same, D-authoritative | Completes only when `D<=1e-3`; at completion `D=0`, `R=0`, `HEALTHY`; no step has `D` jump from `>1e-3` to `0` except the completion clamp. |
| D1-03 | `D0=2.8`, OR and D-authoritative | Both complete at the same step (`D=0`); rules agree at the boundary. |
| D1-04 | `D0=2.8011`, OR and D-authoritative | At `R=4`, `D=0.0011 > D_COMPLETE`; OR erases `0.0011`; D-authoritative continues. The exact boundary is `D0 = 2.8 + D_COMPLETE = 2.801`; this case is one epsilon above it. |
| D1-05 | `D0=3.0`, `support=0.5`, `P=0.5` | Residual at `R=4` is `0.2`; D-authoritative continues; OR erases `0.2`. |
| D1-06 | `D0=4.0`, `support=0.05`, `P=0.05` | Residual `~1.19956`; D-authoritative eventually completes; OR erases `~1.2`. |
| D1-07 | Continuous nominal (`k=0.4444`, `eps_R=1e-3`) | `D_res=1.58e-6 < 1e-3`; both rules agree. |
| D1-08 | Continuous `k=0.2` | `D_res=5.25e-3 > 1e-3`; OR would erase; D-authoritative continues. This is the parameter boundary. |
| D1-09 | Continuous `k=0.1` | `D_res=0.1450`; OR would erase a material scar; D-authoritative continues. |
| D1-10 | Continuous `k=0.01` | `D_res=2.871`; OR would erase a `DEGRADED`-band scar; D-authoritative continues. |
| D1-11 | `R_COMPLETE=3.9`, `k=0.4444`, `D0=4` | `D_res=5.68e-3`; OR would erase; D-authoritative continues. |
| D1-12 | Forced case B: `R=3.9999`, `D=1.2`, `q=1` | No completion; `R` held at `R_COMPLETE`; stage is `EARLY_DISTURBANCE` (or the degradation family for `D`), not `HEALTHY`; `D` decreases next step. |
| D1-13 | Forced case A: `D=5e-4`, `R=1.0`, `q=1` | Completion; `D=0`, `R=0`, `HEALTHY`. |
| D1-14 | Forced both: `D=5e-4`, `R=3.9995` | Completion. |
| D1-15 | `D=3.0`, `R=3.9`, then an event | `R_reset=0`; `D` increases; no completion; the saturated-R state does not persist through the event. |
| D1-16 | `R=3.9999`, `D=2.0`, `q=0` (`H >= H_q`) | No completion and no repair; `R` held; `D` unchanged. |
| D1-17 | `D` exactly `D_COMPLETE`, one ulp below, one ulp above | Exactly-at completes; below completes; above does not. |
| D1-18 | `R` exactly `R_COMPLETE`, one ulp below, one ulp above, with `D=2.0` | All three do not complete; all three hold `R <= R_COMPLETE`. |

`[DESIGN]` The test harness must use the same `dt` and the same `D_COMPLETE`/`R_COMPLETE` as
production. It must not read wall-clock time or iterate hash-map order. It must assert the invariant
`D` is non-increasing across a recovery-only sequence (no event) and that `D` never jumps to zero
from above `D_COMPLETE` except at the completion clamp.

---

## 3. Crash-safe packet application and acknowledgement

### 3.1 Audit of the independent-ack proposal

`[SOURCE]` The closure rejects the single `consumedThroughSequence` high-water mark and proposes
independent per-consumer acknowledgements (`DESIGN_CLOSURE_CORRECTIONS.md` §6.2):

```
Map<ChunkKey, ConsumerAck> acks;                  // persisted
Map<ChunkKey, Deque<DisturbancePacket>> pending;  // persisted, bounded
```

`[SOURCE]` It then requires: "After applying a packet, the consumer persists its state and its ack in
the same atomic write" (§6.2), and "If the persistence layer cannot write state and ack atomically,
the consumer must keep an `appliedSequence` set ... Otherwise a crash between apply and ack
double-counts" (§6.7).

`[DERIVATION]` The independent-ack idea is correct, but the closure leaves the persistence substrate
open. In the current tree:

- the pending queue is a **static in-memory** map in `RegionEcologyManager` (`pendingDisturbances`,
  line 193), keyed by `ChunkPos` only, with no NBT persistence;
- the regional consumer state is `RegionRecord.succession` in `RegionPersistentState`;
- the local consumer state is `LocalUnitRecord.state` (`LocalEcologyState`) in the **same**
  `RegionPersistentState`;
- `ChunkTensionData` is a **different** `PersistentState` (`chunk_tension_data`).

`[DERIVATION]` If the pending queue and acks were persisted in a new `.dat` or in
`ChunkTensionData`, then a crash between the two `PersistentStateManager.save()` calls could persist
one consumer's apply but not the other, or persist an ack without the corresponding state. The
vanilla manager saves each state to its own file sequentially; it has no group commit. The closure's
"same atomic write" is only achievable if the bus and both consumer states are in the **same**
`PersistentState` file.

### 3.2 Persistence substrate facts

`[SOURCE]` `RegionPersistentState`:

- is `FILE_ID = "utd_region_state"`, attached to the overworld's persistent-state manager, so a
  **single file covers regions in every dimension** (class Javadoc, lines 52-53);
- schema v2, with `regions` (each carrying `history` and `succession`) and `localUnits` (each
  carrying a `LocalEcologyState`) in one compound (`writeNbt`, lines 416-441);
- overrides `save(File)` (lines 383-415) to write `root` under `NbtHelper.DATA_KEY` to
  `file + ".tmp"`, `FileChannel.force(true)`, then `Files.move(..., REPLACE_EXISTING,
  ATOMIC_MOVE)`. A crash at any point leaves either the previous complete file or the new complete
  file, never a half-written record set.

`[SOURCE]` `PersistentStateManager.save()` calls each state's `save(getFile(id))` sequentially. The
vanilla `PersistentState.save` writes directly to the target (`NbtIo.writeCompressed`) and is not
atomic. `RegionPersistentState`'s override is the only atomic writer among the three UTD states.

`[SOURCE]` The override catches `AtomicMoveNotSupportedException` and falls back to
`Files.move(tmp, target, REPLACE_EXISTING)`, which is **not** atomic. On a filesystem without atomic
rename, the "old-or-new" guarantee is not provided. The bus design assumes an atomic-move-capable
filesystem (the normal case for the server world directory). If the server runs on a filesystem
without atomic rename, the owner must accept the weaker guarantee or add a journal; this is recorded
in §7 (O-3) and tested by CI-02..CI-05.

`[SOURCE]` `RegionPersistentState.save` sets `setDirty(false)` in a `finally` block, including when
the `IOException` path is taken. A failed save therefore clears the dirty flag and will not be
retried until another mutation marks the state dirty. This is a **durability** defect for the bus,
not a corruption defect: the target file remains a consistent older snapshot, but accepted packets
and applied acks can be lost if the process stops before the next mutation. It must be fixed (clear
dirty only on success; re-mark on failure) as part of the bus work.

`[SOURCE]` `LocalEcologyState.copy()` (line 193) and `fromNbt()` (line 246) copy the succession
fields but **omit `lastDisturbanceTick`**, which `SuccessionState` persists as `lastDisturbance`. If
the recovery-latency patch is retained, local replay after a restart loses the latency clock. This is
a pre-existing D-9/D-10 defect. If the patch is retired (closure CP-8), the field is not part of the
canonical model, but the round-trip defect must still be resolved (fix the field or remove it) before
the local consumer's state is treated as replay-complete.

### 3.3 Selected mechanism: one compound, one atomic commit

`[DESIGN]` Put the entire bus in `RegionPersistentState`, as a top-level sibling of `regions` and
`localUnits`:

```
bus: {
  schemaVersion: int,
  timeBase: long,                     // world time-base marker, not a session tick
  nextSequence: { ChunkKey -> long },
  acks:         { ChunkKey -> { regionalThrough: long, localThrough: long } },
  pending:      { ChunkKey -> [ DisturbancePacket... ] },
  retiredEnergy: { ChunkKey -> { regional: double, local: double } },  // audit only
  lostEnergy:    { regional: double, local: double }                   // telemetry; explicit loss
}
```

`[DESIGN]` The commit point is the existing atomic `RegionPersistentState.save(File)`. A single
save writes, in one atomic file replacement:

1. `nextSequence` (packet creation),
2. `pending` (packet persistence and retirement),
3. `regionalAck` and `localAck` (consumer application records),
4. the regional `RegionRecord.history` and `RegionRecord.succession` (regional apply),
5. the local `LocalUnitRecord.state` (local apply).

`[DESIGN]` There is no second write and no journal. The in-memory apply and ack are not durable until
the next save; the atomic save is the **only** durability boundary. This is the strongest commit that
the vanilla lifecycle permits without a per-event fsync.

`[DESIGN]` Do **not** put the bus in `ChunkTensionData` or a new `.dat`. `ChunkTensionData` is a
different file; a two-file commit is not atomic under `PersistentStateManager.save()`. Do not split
`regionalAck` and `localAck` across files.

`[DESIGN]` The pending queue must be keyed by `(world, chunk)`, not `ChunkPos` alone. The current
in-memory map is `ChunkPos`-only (`RegionEcologyManager.java:193`), so the same `(x,z)` in the
Overworld and the Nether collides. The packet and the ack maps must carry the dimension key.

### 3.4 Stable packet identity and bus schema

`[DESIGN]` Use the following records. They are a design schema, not production code.

```
record ChunkKey(RegistryKey<World> world, ChunkPos chunk) {}

record PacketId(RegistryKey<World> world, ChunkPos chunk, long sequence) {}

record DisturbancePacket(
    PacketId id,
    long worldTick,            // metadata/ordering, not identity
    EventType type,            // nullable at the integration boundary
    double energy,             // weight/REFERENCE, clamped to [0, 2.0]
    boolean regionalCounter    // true if the type maps to a regional counter
) {}

record ConsumerAck(long regionalThrough, long localThrough) {}

record ConsumerEnergy(double regional, double local) {}

record BusState(
    int schemaVersion,
    long timeBase,
    Map<ChunkKey, Long> nextSequence,
    Map<ChunkKey, ConsumerAck> acks,
    Map<ChunkKey, Deque<DisturbancePacket>> pending,
    Map<ChunkKey, ConsumerEnergy> retiredEnergy,
    ConsumerEnergy lostEnergy
) {}
```

`[DESIGN]` **Stable packet ID** is `(world, chunk, sequence)`. `sequence` is monotonic per
`(world, chunk)`, assigned at accept from `nextSequence`, and never reused. It is durable with the
packet in the same compound. `worldTick` is not identity: two packets can share a tick, and a tick
can repeat after a time-base change. `type` is not identity: two events of the same type are
distinct. `energy` is not identity.

`[DESIGN]` **Per-consumer applied sequence** is `regionalThrough` and `localThrough` per
`ChunkKey`. Each is the highest sequence for which that consumer has a durable outcome (applied, or
explicitly discarded on overflow). Acks are monotonic per consumer per chunk. They are never
decremented except by an explicit, recorded chunk reset/migration.

### 3.5 Lifecycle and crash points

`[DESIGN]` The seven stages, with the durable state after each atomic save:

| Stage | In-memory action | Durable at next save | Crash before save |
|---|---|---|---|
| 1. Packet creation | Assign `sequence`; append to `pending`; `nextSequence++`; `markDirty()` | Packet + `nextSequence` | Event lost unless a previous save already contained it; no partial packet. At-most-once at accept. |
| 2. Packet persistence | (no separate action; the next save writes it) | Packet + `nextSequence` + acks + both states | Old complete file; packet absent. |
| 3. Regional apply | Process `seq > regionalThrough` ascending; apply counter/effect; set `regionalThrough = seq` | Regional state + `regionalThrough` | Old regional state + old ack; replay re-applies. No double count because the old state did not include the apply. |
| 4. Regional ack | Same in-memory compound as stage 3 | `regionalThrough` | Same as stage 3. There is no "applied but ack not persisted" state after a crash: both are in one file. |
| 5. Local apply | Process `seq > localThrough` ascending; apply `freshDisturbance`/local state; set `localThrough = seq` | Local state + `localThrough` | Old local state + old ack; replay re-applies. |
| 6. Local ack | Same in-memory compound as stage 5 | `localThrough` | Same as stage 5. |
| 7. Retirement | Remove packet when `regionalThrough >= seq && localThrough >= seq` | Packet absent + both acks advanced | Packet still pending, both acks advanced (if the acks were saved) or both old (if not); replay skips or re-applies consistently. |

`[DERIVATION]` The key invariant is: for each consumer, its ecology state and its ack are in the
same atomic file. Therefore, after any crash, the loaded file is a consistent snapshot in which the
state and the ack agree. There is no window where one is persisted and the other is not. This is
what makes idempotent replay exact per consumer.

`[DERIVATION]` Cross-consumer progress is intentionally not atomic in the same sense: the regional
and local acks can differ, and the packet remains pending until both pass. That is the correct
behaviour for two asynchronous consumers; a stalled consumer is visible in telemetry and does not
block the healthy consumer's own ack.

### 3.6 Idempotency, replay, duplicate suppression, ack ordering

`[DESIGN]` Apply rule for a consumer:

```
if (packet.sequence <= ack) {
    skip;                          // already applied or explicitly discarded
} else {
    apply(packet);                 // mutate the consumer state exactly once
    ack = packet.sequence;         // ascending, contiguous
}
```

`[DESIGN]` Restart replay:

1. Load the atomic `RegionPersistentState`.
2. Validate `bus.schemaVersion` and `bus.timeBase`. If `timeBase` differs from the current base,
   re-anchor; do **not** compare stored `worldTick` to session ticks.
3. For each `ChunkKey`, for each consumer, iterate `pending` in ascending `sequence`.
4. Skip `seq <= ack`; apply `seq > ack`; advance `ack` to `seq`.
5. Retire packets whose `seq <= regionalThrough && seq <= localThrough`.
6. `markDirty()` once after the replay batch; the next atomic save commits the replay and the
   retirement together.

`[DESIGN]` Duplicate suppression:

- The primary mechanism is `seq <= ack`.
- A defensive duplicate check by `PacketId` in `pending` must keep exactly one copy and emit
  `disturbance_duplicate_total{world,chunk,sequence}`. Duplicates should be impossible if
  `nextSequence` is durable and monotonic; the check protects against a merge/split or a manual
  replay.
- Replaying the same packet twice in one batch is a no-op after the first application because the
  first application advances the in-memory ack; the second sees `seq <= ack`.
- A duplicate with `seq > ack` but the same `PacketId` as an already-pending packet is deduplicated
  before application, not after.

`[DESIGN]` Ack ordering:

- Per consumer, per chunk, acks are strictly monotonic with sequence.
- An ack is a contiguous high-water mark. A hard-dropped sequence is recorded as an explicit
  "discarded" outcome and the ack advances past it; there are no silent gaps.
- A consumer may advance its ack while the other is behind; the packet stays pending.
- Acks are committed with the state, so a crash cannot leave an ack ahead of its state.
- On split/merge, the ack is keyed by chunk and moves with the chunk. Do not renumber sequences;
  do not reset acks.

### 3.7 Retirement, split/merge, queue compaction, energy preservation

`[DESIGN]` **Retirement** happens only when both acks pass the packet's sequence. It is an in-memory
removal in the same compound, committed by the next atomic save. A packet can be retired in the same
save that advances the last ack; a crash before that save leaves the packet pending with the old
acks, and replay is idempotent.

`[DESIGN]` **Split/merge**: because acks and pending are chunk-keyed, a split copies the chunk's
ack and pending list with the chunk; a merge keeps each chunk's ack and concatenates the pending
lists (deduplicating by `PacketId`). Counters sum; intensive state is area-weighted;
`lastDisturbanceTick = max`; pending packets move once. Because the move is an in-memory mutation in
the same compound, it is committed atomically with the new region layout.

`[DESIGN]` **Queue capacity** (design defaults, owner may change):

```
MAX_PENDING_CHUNKS          = 4096
MAX_PACKETS_PER_CHUNK       = 64
MAX_CLAIM_DRAIN_PER_REFRESH = 256
```

`[DESIGN]` **Compaction** must preserve total energy and multiplicity:

- Preferred: keep a bounded list of individual `(energy, type, worldTick)` and replay in order. This
  is exact.
- If the list exceeds the cap: store an aggregate `(energySum, count, type, earliestTick,
  latestTick)` and have the consumer replay `count` events of `energySum / count`. This preserves
  total energy (`count * energySum/count = energySum`) and the event count. It is exact only if the
  original energies were equal; otherwise it is a documented approximation because the damage law is
  nonlinear.
- Never coalesce two events into one packet applied as one event of `energySum`. The damage law is
  nonlinear: two events of energy `e` do `2*(1 - exp(-k*e))`, while one event of `2e` does
  `1 - exp(-2k*e)`. The difference is `(1 - exp(-k*e))^2 > 0`; separate events do slightly more
  damage. Coalescing into one event changes the ecological effect even though it preserves energy.
- If neither a list nor an aggregate fits: hard-drop with `lostEnergy[consumer] += droppedEnergy`
  and `disturbance_overflow_total{reason=...}`. Advance the consumer's ack past the dropped sequence
  with an explicit "discarded" outcome so the queue does not stall. A telemetry counter does not make
  the loss non-lossy; the run must be labelled lossy.

`[DESIGN]` **Energy invariant** to assert at every save boundary, per consumer:

```
sum(energy of packets the consumer is responsible for, accepted)
  = sum(pending energies for that consumer)
  + sum(applied energies for that consumer)
  + lostEnergy[consumer]
```

For the local consumer, "responsible for" is every packet. For the regional consumer, it is every
packet with `regionalCounter = true`. `retiredEnergy[chunk][consumer]` is an audit accumulator; for
each consumer it must equal the sum of that consumer's applied energies for retired packets. The
invariant must hold after coalescing, aggregation, split, merge, and replay.

### 3.8 Strongest achievable semantics and proof

`[DESIGN]` The strongest honest claim is:

> **Exactly-once per consumer for durably accepted packets, relative to the last atomic save;
> at-most-once for events accepted but not yet saved; no synchronous per-event fsync.**

`[DERIVATION]` Proof sketch:

1. Let `S` be the compound written by one atomic `save`. `S` contains, for each consumer, both its
   ecology state and its ack, plus `pending` and `nextSequence`.
2. A packet is either durably committed or not. "Durably committed" means it is present in
   `pending` in `S`, or it has already been retired in `S` and is therefore reflected in both
   consumer states and both acks. If it is committed and the consumer applied it before the save,
   the apply is in `S` and the ack is in `S`. If it is committed and the consumer did not apply it,
   neither the apply nor the ack is in `S`.
3. A crash replaces `S` with either the previous complete `S_old` or the new complete `S_new`
   (atomic move). It cannot produce a mixture.
4. On load, for each consumer, `seq <= ack` skips; `seq > ack` re-applies from the saved state.
   Therefore each packet in `S` is applied exactly once per consumer, and no packet in `S` is lost.
5. Packets accepted after the last save are not in `S`; a crash loses them. That is at-most-once,
   not exactly-once.
6. Cross-consumer exactly-once is not a single global transaction: the two consumers can be at
   different acks, and a packet stays pending until both pass. Each consumer's own application is
   exactly-once; the pair is not a distributed exactly-once commit.

`[DERIVATION]` To upgrade the at-most-once window to exactly-once for accepted events, the owner
would need a durable journal with an fsync (or a synchronous `save`) at accept, before the event is
acknowledged to the caller. That is a separate architectural decision with a performance cost; it is
not assumed here. Without it, no design can honestly claim exactly-once delivery for events that
were only in memory when the process died.

`[DESIGN]` The claim does not cover substrate state (`ChunkTensionData`), which is a different file.
The bus is atomic with the ecology consumers, not with substrate. If a packet's ecological effect
depends on a substrate sample that is saved in a different file, the sample is read at apply time
from the in-memory substrate; the bus does not attempt a cross-file transaction. This is acceptable
because the packet carries its own energy and type, and the substrate sample is an input, not part of
the packet identity.

### 3.9 Crash-injection tests for Decision 2

`[DESIGN]` These are test specifications, not executed tests. "Reload" means constructing a fresh
state from the file left by the injected crash. Each test must assert the per-consumer apply count
and the energy invariant.

| # | Injection point | Expected after reload | Assertion |
|---|---|---|---|
| CI-01 | After accept, before any save | Packet absent; old state | No partial packet; `accepted_uncommitted_lost` telemetry increments. At-most-once. |
| CI-02 | During `NbtIo.writeCompressed` to `.tmp` | Old complete target; `.tmp` may be partial | Reload succeeds from old target; no torn gzip. |
| CI-03 | After `.tmp` write, before `force(true)` | Old complete target | Reload old; `.tmp` ignored. |
| CI-04 | After `force(true)`, before `ATOMIC_MOVE` | Old complete target; complete `.tmp` | Reload old; no duplicate application. |
| CI-05 | After `ATOMIC_MOVE`, before `setDirty(false)` | New complete target | Reload new; both state and ack consistent. |
| CI-06 | After regional apply in memory, before save | Old target; old regional ack | Regional replays; local replays; each applies once. |
| CI-07 | After save with `regionalThrough` advanced, before local apply | New target; regional ahead, local behind | Regional skips; local applies; packet still pending. |
| CI-08 | After both apply in memory, before save | Old target; both acks old | Both replay; each applies once; no double count. |
| CI-09 | After both acks advanced and retirement in memory, before save | Old target; packet still pending; acks old | Both replay; packet retires on the next save; no double count. |
| CI-10 | After save with both acks advanced and packet retired | New target; packet absent | No replay; both states include the packet once. |
| CI-11 | Duplicate packet with the same `PacketId` | One copy | Deduplicate; one application; telemetry increments. |
| CI-12 | Replay the same packet twice in one batch | One application | Second is skipped by the advanced ack. |
| CI-13 | Overflow with aggregate `(energySum,count)` | Aggregate present | `count * energySum/count == energySum`; count preserved; effect approximation documented. |
| CI-14 | Hard drop on overflow | Packet absent; `lostEnergy[consumer]` increased; ack advanced | Run labelled lossy; energy invariant includes `lostEnergy[consumer]`. |
| CI-15 | Split/merge with pending packets | Packet moved once; ack copied with chunk | No duplicate; no lost packet; counters sum. |
| CI-16 | `save` throws `IOException` | Old complete target | After the dirty-on-failure fix, state remains dirty and retries; before the fix, reload old and replay, no double count. |
| CI-17 | `timeBase` differs on load | No tick comparison | Re-anchor; no crash; packets ordered by sequence, not `worldTick`. |
| CI-18 | Local state round-trip | `lastDisturbanceTick` preserved | Currently fails (`copy()`/`fromNbt()` omit it); fix before enabling local replay. |
| CI-19 | Regional and local acks far apart | Healthy consumer advances; packet pending | No global stall; telemetry exposes lag. |
| CI-20 | Cross-dimension same `(x,z)` | Two distinct packets | `ChunkKey` includes world; no collision. |

`[DESIGN]` The crash harness must be able to stop at each numbered point without a real Minecraft
launch. It can be a JUnit-style fault-injection wrapper around the `save` path (throw before/after
each step) plus an in-memory file system, or a small standalone harness that exercises the
`RegionPersistentState` serialization and the apply/replay loop. It must not depend on wall-clock
time, hash-map iteration order, or a live server.

---

## 4. Discrete disturbance-history integration

### 4.1 Units and timestep convention

`[SOURCE]` The design constants are `tau_H = 90 s`, `eta_H = 1.5`, `H_q = 0.30`, and the local step
`dt = 0.8 s` (design; observed mean `0.7925 s`). The observed delivery is `U_event = 0.1489`
normalized energy per event at `lambda = 0.14 /s`, so `T = 1/(lambda*dt) = 8.93 ~ 9` steps between
events and `U_dot = lambda*U_event = 0.020846 /s`.

`[DERIVATION]` `U_event` is an energy, not a rate. The closure corrected the earlier factor-7.14
unit error (`DESIGN_CLOSURE_CORRECTIONS.md` §2.3). Every recurrence below uses the same convention:
`U_event` is the total fresh energy delivered in the step, `dt` is the step length in seconds, and
the continuous comparison uses `U_dot = U_event/dt` **only** for recurrence C. The fixed-point
comparison uses `T = 9` steps between events with the event on the last step.

`[DERIVATION]` Define

```
a = exp(-dt / tau_H) = exp(-0.8/90) = 0.991150500
b = 1 - exp(-eta_H * U_event) = 1 - exp(-1.5*0.1489) = 0.200165142
```

### 4.2 The four recurrences

`[DERIVATION]` Let `H0` be the pre-step history and `E = U_event` the step's total energy.

**D-split (closure eq. 2.4):**

```
H1 = H0*a + (1 - H0)*b
```

This is a convex combination of the decayed history and a full injection. It is an operator split:
it decays `H0` and injects with weight `(1-H0)` in the same expression. It is not exact for an
impulse at any fixed point in the step; it is first-order accurate in `dt`.

**A — decay then inject:**

```
H1 = H0*a + (1 - H0*a)*b
```

Decay first, then inject at the end of the step, with injection capacity based on the decayed
history. This is exact for an impulse at the **end** of the step (no decay after the impulse).

**B — inject then decay:**

```
H1 = a * (H0 + (1 - H0)*b)
```

Inject at the start of the step, then apply the exact homogeneous decay over the full step. This is
exact for an impulse at the **start** of the step (full decay after the impulse). It is the
recurrence selected in §4.4.

**C — exact exponential integration of simultaneous constant forcing:**

`[DERIVATION]` Treat the step's energy as a constant flux `U_dot = E/dt` and integrate

```
dH/dt = -H/tau_H + (1-H)*eta_H*U_dot
      = -r*H + eta_H*U_dot
r     = 1/tau_H + eta_H*U_dot
H_inf = eta_H*U_dot / r
H(t)  = H_inf + (H0 - H_inf)*exp(-r*t)
```

Over one step:

```
c1 = exp(-r*dt)
c0 = H_inf*(1 - c1)
H1 = c1*H0 + c0
```

This is exact for a **uniform flux** `E/dt` over the step, not for an impulse. It is the continuous
solution sampled at the step boundary.

`[DERIVATION]` Fixed points for an event on the last of `T` steps (`T-1` quiet steps, then the event):

| Recurrence | Post-event fixed point `H*` |
|---|---|
| D-split | `b / (1 - a^T + a^(T-1)*b)` |
| A | `b / (1 - a^T*(1 - b))` |
| B | `a*b / (1 - a^T*(1 - b))` |
| C | `c0 / (1 - c1*a^(T-1))` |

`[DERIVATION]` `B* = a * A*` at the same `T`, because B's event step is A's event step with the
injection decayed by `a` and the same denominator. This is a useful consistency check.

### 4.3 Numerical comparison

`[DERIVATION]` Table: `dt = 0.8 s`, `U_event = 0.1489`, `T = 9`, `H_q = 0.30`. All values are
computed from the formulas above; they are design derivations, not production measurements.

| Recurrence | `H*(9)` | Single step from `H0=0.5` | `E_gate` at `T=9` | `T_gate` at `U=0.1489` | First integer `T` with `H* < H_q` |
|---|---:|---:|---:|---:|---:|
| D-split | 0.760191 | 0.595658 | 0.021688 | 98.40 | 99 |
| A | 0.764984 | 0.596543 | 0.021613 | 98.65 | 99 |
| B | 0.758214 | 0.594772 | 0.021885 | 96.67 | 97 |
| C | 0.761720 | 0.595689 | 0.021747 | 97.69 | 98 |

`[DERIVATION]` The spread at `T=9` is small in absolute terms (`~0.0068`, about `0.9%` of `H*`), but
the gate is near `H_q`, so the spread shifts the integer gate by up to 2 steps (`1.6 s`). That is the
practical significance of the choice: the qualitative "recovery suppressed" conclusion is unchanged,
but the exact recovery-eligible step changes.

`[DERIVATION]` A 26-event train starting from `H=0` (8 quiet steps + 1 event per cycle, 26 cycles)
gives:

| Recurrence | `H` after 26 events |
|---|---:|
| D-split | 0.759921 |
| A | 0.764696 |
| B | 0.757929 |
| C | 0.761434 |

`[DERIVATION]` As `dt -> 0` with the average flux held at `lambda*U_event = 0.020846 /s`, all four
recurrences converge to the continuous equilibrium

```
H* = eta_H*tau_H*U_dot / (1 + eta_H*tau_H*U_dot)
   = 2.81421 / 3.81421
   = 0.7378225
```

`[DERIVATION]` The single-step difference between C (exact flux) and the D-split at `H0=0.3`,
`U=0.1489` is `-3.226e-4` at `dt=0.8`, `-1.614e-4` at `dt=0.4`, `-4.034e-5` at `dt=0.1`, and
`-4.034e-6` at `dt=0.01`. The error is first-order in `dt`, confirming that D-split is a
first-order approximation and that the three physically motivated recurrences (A, B, C) bracket it.

### 4.4 Selection: B, inject-then-decay

`[DESIGN]` Select **B**:

```
H1 = a * (H0 + (1 - H0) * b)
b  = 1 - exp(-eta_H * U_step)
a  = exp(-dt / tau_H)
```

`[DESIGN]` Reasons:

1. **It separates the two physical processes exactly.** The step's events are an instantaneous
   impulse at the step boundary; the remainder of the step is homogeneous decay with the exact
   closed form `a = exp(-dt/tau_H)`. This matches the bus, which applies packets at the consumption
   step boundary (§4.5).
2. **It is exact for a boundary impulse.** The recurrence is the exact solution of
   `dH/dt = -H/tau_H` over `[0, dt]` with the jump `H(0+) = H0 + (1-H0)*b` at `t=0`.
3. **It is exactly composable for multiple events in one step.** The injection kernel is
   multiplicative:
   `1 - (1-b1)(1-b2) = 1 - exp(-eta_H*(e1+e2)) = b_sum`. Summing energies before injection is
   exact, and the result is independent of the order of events within the step.
4. **It is bounded and monotone for any `dt` and `U`.** `H0 + (1-H0)*b in [0,1]` and `a in (0,1]`,
   so `H1 in [0,1]`. At `U=0`, `b=0` and `H1 = a*H0`.
5. **It does not overstate end-of-step H.** A applies the impulse at the end and does not decay the
   injection, so it overstates the end-of-step history; C assumes the energy is spread uniformly,
   which is not the actual discrete delivery. B is the faithful boundary-impulse model.
6. **It converges to the continuous ODE.** As `dt -> 0`, B converges to the same `H*` as C and the
   continuous equation.

`[DESIGN]` Rejected alternatives:

- **D-split (closure eq. 2.4):** an inconsistent operator split, not exact for any impulse
  placement. It is retained only as a historical comparison. Replacing it changes `H*(9)` from
  `0.7602` to `0.7582`, `E_gate` from `0.021688` to `0.021885`, and `T_gate` from `98.40` to `96.67`
  (integer `99` to `97`).
- **A:** exact for an impulse at the end of the step, but the bus applies at the boundary and the
  gate is evaluated at the end of the step, so A overstates the end-of-step history. It is the
  conservative choice for recovery suppression, but it is not the faithful one.
- **C:** exact for a uniform flux. It is the right choice **if** the owner decides that a step's
  energy should be modelled as spread over the step rather than as a boundary impulse. It is a
  documented alternative, not the default.

`[UNRESOLVED]` The choice between B and C is a modelling decision the owner may ratify. The
recommendation is B. If C is selected, the recurrence is `H1 = c1*H0 + c0` with the parameters in
§4.2, and the gate numbers are the C row in §4.3.

### 4.5 Multi-event aggregation, ordering, and packet distribution

`[DESIGN]` **Multiple events in one step are summed before injection.** Let
`E_step = sum(e_i)` over the events consumed in the step. Compute `b = 1 - exp(-eta_H*E_step)` once,
then apply B once. Do not inject sequentially with intermediate decay inside the same step: that
would decay each injection by a different amount and make the result order-dependent. The
multiplicative kernel makes sum-then-inject exact and order-independent.

`[DERIVATION]` Numerical check: `e1 = 0.05`, `e2 = 0.1489`. Sequential injection gives
`1 - (1-b1)(1-b2) = 0.257958420260`; summed injection gives
`1 - exp(-1.5*(0.05+0.1489)) = 0.257958420260`; the difference is exactly `0` in double precision.

`[DESIGN]` **Saturation and the per-step cap.** The step energy is subject to the existing
`MAX_PER_STEP = 2.0` cap. The recommended handling is:

```
E_step = sum(e_i)
E_applied = min(E_step, 2.0)
carry = E_step - E_applied        // bounded; carried to the next step
```

The carry preserves total energy. The alternative (clamp and drop the excess) is lossy and must be
labelled. The cap is applied to the **sum**, not to each event separately, so two events of `1.5`
do not both pass. The carry is bounded (e.g., at most one extra `MAX_PER_STEP`) to avoid unbounded
accumulation during a burst.

`[DESIGN]` **Event order within a step.** Order is irrelevant for H because the energies are summed.
It is relevant for the regional counter (each event increments its own counter) and for the damage
law only through `H0`, which is the pre-step history and does not depend on within-step order. The
packet list is processed in ascending sequence for the counter, but the H aggregation is
order-independent. Do not make H depend on the packet order.

`[DESIGN]` **A packet spanning multiple steps is applied as one impulse at the consumption step, not
distributed across steps.** The packet's `worldTick` is metadata and ordering, not a back-dating
instruction. A packet that waited in the queue is treated as arriving at the consumption boundary.
This is a deliberate approximation: a true back-dated application would have decayed the injection
for the waiting steps, so the consumption-step application overstates H by up to `a^(waiting steps)`
on the injected term. The overstatement is conservative for recovery suppression (higher H delays
recovery) and does not lose energy. The alternative is a per-event callback that applies at the
event's tick; it is more accurate but couples the bus to the event clock and is an owner decision.

`[DESIGN]` **H update vs damage ordering.** Keep the closure's §4.2 order:

1. Snapshot `H0`, `D0`, `R0`, `P0`, `S0`.
2. Compute `H1` from the step's total energy with B.
3. Compute damage with `H0` (pre-event history).
4. Compute repair and the recovery gate with `H1` (post-event history).
5. Write the state once.

Do not update H after damage in a way that changes the damage input. The damage law's history term is
the state at the moment of impact; the gate is evaluated after the event has loaded history.

`[DESIGN]` **Recovery gate reads post-event `H1`.** `q = clamp(1 - H1/H_q, 0, 1)`. The same step's
event can therefore suppress recovery in that step. This is the closure's choice and is retained.
The alternative (gate on `H0`) would let a unit recover in the same step as a disturbance; it is
rejected.

### 4.6 Limiting cases and numerical examples

`[DERIVATION]` Table: limiting values. `a = 0.991150500`, `b(0.1489) = 0.200165142`,
`b(2.0) = 0.950212932`.

| Case | D-split | A | B | C |
|---|---:|---:|---:|---:|
| `U=0`, `H0=0` | 0 | 0 | 0 | 0 |
| `U=0`, `H0=1` | 0.9911505 | 0.9911505 | 0.9911505 | 0.9911505 |
| `H0=0`, `U=2.0` | 0.9502129 | 0.9502129 | 0.9418040 | 0.9478451 |
| `H0=1`, `U=2.0` | 0.9911505 | 0.9995594 | 0.9911505 | 0.9971916 |

`[DERIVATION]` The `H0=1`, `U=2.0` row is a strong discriminator. At full history, an impulse should
not push H above its already-saturated value; the only correct change is decay. B gives exactly
`a = 0.9911505` (injection has no capacity, only decay). A gives `0.9995594` because it decays first
and then injects into the freed capacity, which is physically wrong for an already-saturated
history. C gives `0.9971916` because the flux partially offsets the decay. D-split gives
`0.9911505` in this corner but fails elsewhere.

`[DERIVATION]` Single-step example, `H0=0.5`, `U=0.1489`, `dt=0.8`:

```
b = 0.200165142
H0 + (1-H0)*b = 0.5 + 0.5*0.200165142 = 0.600082571
H1 = a * 0.600082571 = 0.594772141
```

This matches the B row in §4.3.

`[DERIVATION]` Small-`U` limit: `b ~ eta_H*U`, so `H1 ~ a*(H0 + (1-H0)*eta_H*U)`. Large-`U` limit:
`b -> 1`, so `H1 -> a` (the injection saturates and only decay remains). Both are physically
sensible and bounded.

`[DERIVATION]` Multi-step packet example: a packet with `E=0.1489` waits 5 steps, then is consumed.
B applies it at the consumption step and decays one step: `H1 = a*(H + (1-H)*b)`. A true back-dated
application would have decayed it for 5 steps: the injected term would carry `a^5` instead of `a`.
The difference on the injected term is `a - a^5 = 0.99115 - 0.95653 = 0.03462`, i.e. the
consumption-step application overstates the injected term by about `3.5%`. This is the documented
timing approximation, not an energy loss.

`[DERIVATION]` Gate threshold examples under B: at `T=9`, `E_gate = 0.021885`; at `U=0.1489`,
`T_gate = 96.67` (first integer `T` with `H* < H_q` is `97`, i.e. `77.6 s`). The closure's D-split
gave `E_gate = 0.021688` and `T_gate = 98.40` (integer `99`, `79.2 s`). The B selection moves the
gate earlier by about 2 steps (`1.6 s`) at the observed delivery. The qualitative conclusion is
unchanged: at `T=9`, `H* = 0.7582`, which is `2.53 * H_q`, so recovery is suppressed.

`[DESIGN]` Boundary tests for Decision 3:

| # | Input | Assertion |
|---|---|---|
| H-01 | `U=0`, `H0=0` | `H1=0` for all four recurrences. |
| H-02 | `U=0`, `H0=1` | `H1=a` for all four. |
| H-03 | `H0=0`, `U=2.0` | B gives `0.941804`; A/D give `0.950213`; C gives `0.947845`. |
| H-04 | `H0=1`, `U=2.0` | B gives `a`; A gives `0.999559`; C gives `0.997192`. This is the saturation regression. |
| H-05 | `e1=0.05`, `e2=0.1489` in one step | Sum-then-inject equals sequential injection to machine precision (`0` difference). |
| H-06 | Reverse the order of `e1,e2` | Identical `H1`; order-independent. |
| H-07 | `dt` sweep `0.8, 0.4, 0.2, 0.1, 0.05, 0.01` with fixed `U_dot` | B converges to `0.7378225`; error decreases with `dt`. |
| H-08 | `T` sweep `1..100` at `U=0.1489` | `H*` decreases monotonically; the integer gate is `97` under B. |
| H-09 | `E` sweep `1e-6..2.0` at `T=9` | `H*` increases monotonically and saturates below 1; `E_gate=0.021885` under B. |
| H-10 | Multi-step packet (5-step wait) | Applied at the consumption step; injected term overstates by `a-a^5`; energy preserved. |
| H-11 | `E_step > 2.0` with carry | `E_applied=2.0`, `carry=E_step-2.0`; total energy preserved across the next step. |
| H-12 | `E_step > 2.0` with clamp/drop | `E_applied=2.0`; `lostEnergy[consumer]` records the excess; run labelled lossy. |
| H-13 | Damage vs H ordering | Damage uses `H0`; gate uses `H1`; changing the order changes the first-event damage by `O(eta_H*U)`. |
| H-14 | Gate on `H1` vs `H0` | A same-step event suppresses recovery when the gate uses `H1`; it does not when the gate uses `H0`. The test must assert the `H1` choice. |

---

## 5. Boundary and failure-injection test specifications

### 5.1 Test layers and constraints

`[DESIGN]` The three decisions require four test layers. None of them requires a Minecraft launch or
a production JAR.

| Layer | Scope | Constraint |
|---|---|---|
| L1 — pure dynamics | Completion rule, H recurrence, gate, bounds | Pure functions; no world, no NBT, no clock. |
| L2 — serialization | `RegionPersistentState` round-trip, schema migration, `LocalEcologyState` fields | In-memory NBT or a temp file; no server. |
| L3 — replay | Apply/ack/retire/replay over a simulated queue | Deterministic ordered maps; inject crashes as exceptions. |
| L4 — fault injection | Atomic save at each point; reload; assert old-or-new | Fault wrapper around `save`; no real disk required (in-memory FS or temp dir). |

`[DESIGN]` Every test must be deterministic: fixed seeds, no wall-clock reads, no iteration over
hash-map order, and no dependence on the order of `PersistentStateManager`'s map. Use `LinkedHashMap`
or explicit sorting. The same `(state, U, dt, substrate)` must produce the same next state.

`[DESIGN]` The tests in this section are **specifications**, not executed tests. They are written so
that the implementer can turn each row into a JUnit test without re-deriving the expected values.

### 5.2 Recovery completion tests

`[DESIGN]` The primary matrix is §2.6 (D1-01..D1-18). Add the following cross-cutting tests.

| # | Test | Assertion |
|---|---|---|
| D1-19 | Property: random `D0 in [0,4]`, `q in [0,1]`, `P in [0,1]`, run to completion | Completion occurs only when `D <= D_COMPLETE`; no run completes with `D > D_COMPLETE`; `D` never jumps from `> D_COMPLETE` to `0` except at the clamp. |
| D1-20 | Monotonicity in `support`/`P` | Increasing support or `P` cannot increase the `D` at which completion occurs; it only reduces the number of steps. |
| D1-21 | Event interruption | Any event with `U > 0` sets `R = 0` and increases `D`; no completion on that step if `D > D_COMPLETE`. |
| D1-22 | Stage consistency | If `R >= R_COMPLETE` and `D > D_COMPLETE`, stage is in the degradation family; if `D <= D_COMPLETE`, stage is `HEALTHY`. |
| D1-23 | Idempotent clamp | Applying the completion clamp twice yields the same state as applying it once. |
| D1-24 | No Zeno loop | For any `D0 > D_COMPLETE`, the number of steps to completion is finite and bounded by the analytic `t_R` plus one step. |

### 5.3 History recurrence tests

`[DESIGN]` The primary matrix is §4.6 (H-01..H-14). Add the following.

| # | Test | Assertion |
|---|---|---|
| H-15 | Bounds property: random `H0 in [0,1]`, `E in [0,2]`, `dt in [0.1,1.0]` | `H1 in [0,1]` for B; no NaN/Inf. |
| H-16 | Monotonicity | `H1` is non-decreasing in `E` and in `H0`; `q = clamp(1-H1/H_q,0,1)` is non-increasing in `H1`. |
| H-17 | Same-step composition | Injecting `e1+e2` at once equals injecting `e1` then `e2` with no intermediate decay, to machine precision. |
| H-18 | Convergence | Halving `dt` with fixed `U_dot` reduces the B-vs-C error by approximately 2x. |
| H-19 | Quiet decay | `U=0` for 100 steps equals `a^100 * H0`; B, A, C, D agree exactly. |
| H-20 | Saturation | `H0=1`, `E=2.0` gives `a` under B; `H0=0`, `E=2.0` gives `a*b(2.0)`. |
| H-21 | Order independence | Reversing the event order in a step leaves `H1` unchanged. |
| H-22 | Carry | `E_step=2.5` with carry gives `E_applied=2.0`, `carry=0.5`; the next step's `E` includes the carry; total energy is preserved. |

### 5.4 Packet crash-consistency tests

`[DESIGN]` The primary matrix is §3.9 (CI-01..CI-20). Add the following property and invariant tests.

| # | Test | Assertion |
|---|---|---|
| CI-21 | Random crash-point property | For 10,000 random crash points across accept/apply/ack/retire/save, reload and replay; every durably accepted packet is applied exactly once per consumer. |
| CI-22 | Ack monotonicity | No ack decreases across reload/replay; ack values are always in `[0, nextSequence)`. |
| CI-23 | Retirement condition | A packet is retired iff `regionalThrough >= seq && localThrough >= seq`; never earlier; never later than the next save after both pass. |
| CI-24 | Energy invariant | After 10,000 random events with coalescing, aggregation, split, merge, and replay, the per-consumer energy invariant holds to `1e-9` relative. |
| CI-25 | Dimension isolation | The same `(x,z)` in two dimensions produces two distinct `ChunkKey`s and two independent ack/pending records. |
| CI-26 | `timeBase` change | A changed `timeBase` does not compare stored `worldTick` to session ticks; replay is by sequence only; no crash. |
| CI-27 | Failed-save retry | After an injected `IOException`, the state remains dirty (after the fix) and the next save writes the complete compound; reload equals the retried state. |
| CI-28 | Cross-file guard | A regression test asserts the bus is not written to `chunk_tension_data` or any second `.dat`; all bus keys are under `utd_region_state`. |

### 5.5 Cross-cutting invariants

`[DESIGN]` Every L1-L4 test must also assert:

1. **Bounds:** `H in [0,1]`, `D in [0,4]`, `R in [0,4]`, `P in [0,1]`, `S in [0,1]`.
2. **Determinism:** identical inputs produce bit-identical outputs on repeated runs.
3. **No material erasure:** no completion path sets `D = 0` when `D > D_COMPLETE`.
4. **Gate:** `q = 0` iff `H1 >= H_q` (before clamping); `q in [0,1]`.
5. **Ack/state agreement:** after any reload, for every consumer and chunk, the ack equals the
   highest sequence reflected in the loaded state (or the state is at least as advanced and the ack
   is the contiguous high-water mark).
6. **Energy:** the per-consumer energy invariant in §3.7.
7. **No torn file:** after any crash injection, the target loads successfully and equals either the
   old complete compound or the new complete compound.
8. **Monotone repair:** in a recovery-only sequence (`U=0`, `q>0`), `D` is non-increasing and `R` is
   non-decreasing until completion.

### 5.6 Acceptance criteria

`[DESIGN]` The three decisions are accepted for implementation only when:

- **Decision 1:** the OR rule is removed from the canonical algorithm; D1-01..D1-24 pass; no test
  demonstrates `D > 1e-3` being erased; the stage precedence in case B is implemented.
- **Decision 2:** CI-01..CI-28 pass; the bus is in `utd_region_state`; the energy invariant holds;
  the strongest semantics in §3.8 is documented; the `LocalEcologyState` field and save-dirty
  defects are fixed.
- **Decision 3:** B is implemented; H-01..H-22 pass; the closure's `H*(9)`, `E_gate`, and `T_gate`
  numbers are updated to the B values; no bounds or monotonicity regression.

---

## 6. Updated implementation dependency order

`[DESIGN]` The closure's sequencing principle still holds: provenance and dead code first, bus before
dynamics, dynamics before weather, validation last. The three decisions add the following concrete
order. Each step must keep the existing suite green and must not change the deployed JAR without
owner authorization.

| Order | Work item | Depends on | Why it is here |
|---:|---|---|---|
| 0 | **Owner ratification** of §7 (completion rule, durability level, recurrence, caps) | — | Behavior-changing choices must be approved before coding. |
| 1 | Fix `LocalEcologyState.copy()`/`fromNbt()` to round-trip `lastDisturbanceTick` (D-9/D-10), or retire the latency patch and remove the field from the canonical model | 0 | If the recovery-latency patch is retained, local replay is incorrect without the field; if it is retired (closure CP-8), the field is not part of the canonical model. The round-trip defect must be resolved either way. |
| 2 | Fix `RegionPersistentState.save` to clear dirty only on success; re-mark on failure | 0 | A failed save must be retried; otherwise accepted packets can be silently lost. |
| 3 | Extend `RegionPersistentState` schema (v3) with the `bus` compound: `nextSequence`, `acks`, `pending`, `timeBase`, `retiredEnergy`, `lostEnergy`; add migration defaults | 1, 2 | One atomic file is the commit point; schema migration must be in place first. |
| 4 | Implement `ChunkKey(world, chunk)`, stable `PacketId`, monotonic `sequence`, bounded queue, energy-preserving compaction | 3 | Packet identity and capacity are prerequisites for apply/replay. |
| 5 | Implement per-consumer idempotent apply, ack advance, retirement, restart replay, duplicate suppression, `timeBase` validation | 3, 4 | The core crash-safe contract. |
| 6 | Replace the completion OR rule with D-authoritative completion; add `R` saturation and case-B stage precedence | 0 | Independent of the bus; can proceed in parallel with 3-5, but must merge before validation. |
| 7 | Replace H eq. 2.4 (D-split) with B inject-then-decay; add sum-before-injection, carry, and the updated gate numbers | 0 | Independent of the bus; must merge before validation. |
| 8 | Implement the L1-L4 test harness: D1, H, CI matrices; energy invariant; fault injection; property tests | 5, 6, 7 | Tests validate the merged behavior, not the pieces. |
| 9 | Update the design documents' numbers and cross-references to the B and D-authoritative values | 6, 7 | Prevent stale citations. |
| 10 | Parameter calibration (`kappa_u`, `kappa_h`, `H_q`, `kappa_L`, `kappa_P`, `kappa_D`, `kappa_R`, `tau_H`, `tau_S`) | 8, 9 | Calibration is meaningless until the bus and dynamics are correct. |
| 11 | Production build / JAR / Minecraft validation | 10 + owner authorization | Out of scope for this task; requires a separate authorization. |

`[DESIGN]` Critical path: `0 -> 1 -> 2 -> 3 -> 4 -> 5 -> 8 -> 10 -> 11`. Items 6 and 7 are parallel
to 3-5 but must land before 8. The closure's CP-8 (retire the inert latency patch and fix stale docs)
can run in parallel with 1-2; if the owner instead retains the latency patch, CP-6 (local persistence)
becomes mandatory and is already covered by item 1.

`[DESIGN]` Do not start the production build (item 11) until the owner has ratified the §7 decisions
and the test harness (item 8) is green. A passing headless test is not a live validation.

---

## 7. Remaining owner decisions

`[UNRESOLVED]` The three technical ambiguities are resolved by this document, but the following
choices remain. They are behavior-changing or architecture-changing and cannot be made by the
implementer. Each has a recommendation and a blocking flag.

| # | Decision | Options | Recommendation | Blocks |
|---:|---|---|---|---|
| O-1 | **Completion rule** | D-authoritative; AND (`D && R`); OR | D-authoritative | Yes (behavior) |
| O-2 | **Completion epsilon** | `1e-3`/`4-1e-3`; other | `1e-3`/`4-1e-3` | No (tuning) |
| O-3 | **Durability level** | Autosave-only; per-event journal/fsync | Autosave-only for now; document the at-most-once window | Yes (architecture) |
| O-4 | **History recurrence** | B inject-then-decay; C exact flux; A decay-then-inject | B | Yes (numbers) |
| O-5 | **Per-step cap handling** | Sum then carry; sum then clamp/drop | Sum then carry, bounded | No (policy) |
| O-6 | **Queue caps and coalescing** | `4096`/`64`/`256`, list -> aggregate -> drop; other | The defaults in §3.7 | No (policy) |
| O-7 | **Multi-step packet timing** | Apply at consumption; per-event callback/back-date | Apply at consumption; document the approximation | No (timing) |
| O-8 | **Case-B stage display** | Degradation-family override; recovery stage | Degradation-family override | No (UI/telemetry) |
| O-9 | **Parameter calibration** | Keep design values behind a flag; fit now | Keep behind a flag, then fit against the fixed bus | Yes (before validation) |
| O-10 | **Local latency persistence** | Fix `lastDisturbanceTick`; retire the latency patch | Fix the field if the patch is retained; otherwise retire the patch (closure CP-8) | Yes (for local replay) |
| O-11 | **Save failure policy** | Clear dirty only on success; keep current `finally` | Clear only on success; re-mark on failure | Yes (durability) |
| O-12 | **Split/merge ack transfer** | Chunk-keyed; region-keyed | Chunk-keyed | Yes (correctness) |

`[UNRESOLVED]` The closure's §14 items that are not superseded here remain open and are incorporated
by reference: parameter calibration (1), persistence schema (2), rollback preservation of `hist` (3),
E coupling fix (4), B role (5), weather release (6), dwell/cooldown (7), two-ladder vegetation
ownership (8), soil maturity input (9), capital-loss map (11), legacy `recoverySupport` (12), S3-B
re-evaluation (15), and the `R` ladder role (16). The closure's items 10 (completion thresholds) and
13 (bus capacity/coalescing) are refined by O-2 and O-6; item 14 (latency patch) is refined by O-10.

`[DESIGN]` If the owner accepts every recommendation above, the implementation can proceed in the
order in §6. If the owner rejects B in favor of C, replace the B recurrence with the C recurrence and
recompute the `H*(9)`, `E_gate`, and `T_gate` values from the C row in §4.3; the rest of the design is
unchanged. If the owner rejects D-authoritative in favor of AND, replace the completion block in
§2.5 with the AND condition; the packet and history decisions are unchanged.

---

## 8. Final readiness verdict

`[DERIVATION]` The three ambiguities are resolved at the design level:

1. **Recovery completion:** the OR rule is unsafe on a reachable band (`D0 > 2.8` in the deployed
   additive model; `k <= 0.2` in the continuous model). D-authoritative completion never erases
   material `D`, terminates the asymptotic tail, and preserves the common `D`-first case. The two
   asymmetric cases and the case-B stage precedence are specified.
2. **Packet crash consistency:** the bus and both consumer states are co-located in the single
   atomic `RegionPersistentState` file. Apply + ack are committed together; replay is idempotent by
   `sequence <= ack`; retirement requires both acks. The strongest achievable semantics is
   exactly-once per consumer for durably accepted packets, at-most-once before the atomic save. The
   energy invariant and the crash matrix are specified.
3. **Discrete history:** B inject-then-decay is selected. It is exact for a boundary impulse,
   exactly composable for multiple events, bounded, and convergent to the continuous ODE. The
   closure's D-split is replaced, and the changed numbers (`H*(9)=0.7582`, `E_gate=0.021885`,
   `T_gate=96.67`/integer `97`) are stated.

`[UNRESOLVED]` Owner ratification is still required for the behavior-changing choices in §7,
especially the durability level (O-3), the recurrence (O-4), the completion rule (O-1), and the
parameter calibration (O-9). These are not technical ambiguities; they are product/architecture
choices with recommended defaults.

**Final gate: `READY WITH UNRESOLVED OWNER DECISIONS`**

`[DESIGN]` No production source, coefficient, threshold, configuration, JAR, Minecraft run, or Git
state was changed in this task. The only new file is this document. The 30 modified tracked files and
18 untracked entries recorded at the start were preserved.

---

## Appendix A — Worked numerical examples

`[DERIVATION]` **A.1 Deployed additive OR failure.** `D0=4.0`, `support=1`, `P=1`,
`increment=0.25`. After 16 steps, `R=4.0`, `D=4.0-16*0.7*0.25=4.0-2.8=1.2`. The OR rule sets
`D=0`, erasing `1.2`. D-authoritative continues to step 23, where `D<=1e-3`, then completes.

`[DERIVATION]` **A.2 Continuous residual.** `D0=4`, `kappa_R=1/20`, `kappa_D=1/45`,
`eps_R=1e-3`. `t_R=(4/(1/20))*ln(4000)=80*8.294=663.5 s`.
`D_res=4*exp(-(1/45)*663.5)=4*exp(-14.744)=1.58e-6`.

`[DERIVATION]` **A.3 B single step.** `H0=0.5`, `U=0.1489`, `dt=0.8`. `a=0.9911505`,
`b=0.2001651`, `H1=0.9911505*(0.5+0.5*0.2001651)=0.5947721`.

`[DERIVATION]` **A.4 B fixed point.** `T=9`, `a=0.9911505`, `b=0.2001651`.
`H*=a*b/(1-a^9*(1-b))=0.9911505*0.2001651/(1-0.9231163*0.7998349)=0.198393/0.261652=0.758214`.

`[DERIVATION]` **A.5 Gate shift.** D-split `T_gate=98.40` (integer 99); B `T_gate=96.67` (integer
97). The shift is `1.73` steps, `1.38 s`; at `0.8 s` per step the integer gate moves by 2 steps,
`1.6 s`.

`[DERIVATION]` **A.6 Energy-preserving aggregate.** A chunk has 100 events of energy `0.01`. The
list cap is 64. Aggregate `(energySum=1.0, count=100)`. Replay as 100 events of `0.01`; total energy
`1.0`; count `100`. If the original energies were not equal, the equal-energy replay is an
approximation, but the total energy and count are preserved.

---

## Appendix B — No-production-change attestation

`[SOURCE]` At the start of this task: branch `defect-correction-baseline`, HEAD
`a63713efcdd286e643ed9a331043da7b9556f75f`, 30 modified tracked files, 18 untracked entries.

`[DESIGN]` This task:

- created exactly one new file,
  `analysis/AWE_LIVE_VALIDATION/ECOLOGICAL_REDESIGN_2026-12/FINAL_DESIGN_DECISIONS.md`;
- did not modify, delete, or rename any existing design document;
- did not modify production source, coefficients, thresholds, or configuration;
- did not build or replace the JAR;
- did not launch Minecraft;
- did not stage, commit, reset, stash, checkout, rebase, or otherwise alter Git state;
- preserved all existing modified and untracked files.

`[OBSERVATION]` The numerical tables in this document were computed in a scratch script from the
cited equations. They are design derivations, not production evidence, and they do not claim that
any production code implements the decisions.

---

## Appendix C — Required-section cross-reference

| Required section | Location |
|---|---|
| 1. Source provenance | §1 |
| 2. Recovery completion derivation and decision | §2 |
| 3. Packet crash-consistency design | §3 |
| 4. Discrete history recurrence and comparison | §4 |
| 5. Boundary and failure-injection test specifications | §5 (with §2.6, §3.9, §4.6) |
| 6. Updated implementation dependency order | §6 |
| 7. Remaining owner decisions | §7 |
| 8. Final readiness verdict | §8 |



