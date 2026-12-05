# E DESIGN SPECIFICATION

Campaign: UTD Nonlinear Historical Extent Ledger  
Date: 2026-12-04

---

## 1. Purpose of E

E is a **permanent historical record of cumulative physical disturbance**. It answers
the question: *how much of this chunk has been physically altered over its entire
recorded history?*

E exists because A, M, and D — when driven only by activation-based dynamics — could
not reliably encode the volume of terrain physically removed from a location. A reflects
how rapidly disturbance is happening now. M reflects whether sustained activation has
been present recently. Neither preserves a faithful record of cumulative excavation once
activity stops and they decay.

E was introduced to give the substrate a permanent scar: a chunk where ten players
strip-mined half the terrain over ten sessions should be distinguished from a pristine
chunk, even after all ten sessions ended years of in-game time ago.

## 2. Critical semantic distinctions

E is **not** any of the following, and must not be confused with them:

### 2.1 E ≠ current physical damage

Physical damage is a current-state measure. It implies something is broken *now*.
E does not indicate the current physical condition of the terrain. A restored landscape
— where players have placed blocks back, or new terrain has generated — still retains
its E record. E does not know about block placements, only block removals.

### 2.2 E ≠ current ecological condition

Ecological condition is measured through A, M, succession state, and vegetation
composition. A location with high E may be ecologically healthy if disturbance was
long ago and vegetation has recovered. A location with low E may be ecologically
stressed from recent activity. These are independent dimensions.

### 2.3 E ≠ current environmental stress

Environmental stress — the degree to which the substrate is presently under pressure
from ongoing disturbance — is captured by A (activation). High A means stress is
active now. E can be high while A is zero, which correctly models a historically
disturbed but currently calm location.

### 2.4 What E does represent

**E is the historical disturbance footprint.** It records the accumulated volume of
physical alteration: how many block-equivalents of material have been removed from
this location across all sessions. It is a ledger, not a sensor.

The intended scenario it supports:

> A location was extensively mined two years of in-game time ago. The miner has not
> returned. The activation has long since decayed. The memory has gone to zero. But the
> physical terrain was permanently altered — tunnels were dug, quarries opened. E retains
> that record. When a new player encounters this location, the substrate's D field (which
> is sustained by E) correctly shows structural depth, enabling the interpretation layer
> to distinguish this historically disturbed location from genuinely pristine terrain.

A location can recover ecologically while retaining its historical E record. These
two facts coexist without contradiction: **ecological recovery responds to the scar
rather than erasing it.**

## 3. Mathematical equation

### 3.1 Accumulation function

```
E_new = 1 - (1 - E_old) × exp(-ΔX / K)
```

Where:
- `E_old` is the current ledger value in [0, 1]
- `ΔX` is the block-equivalent disturbance accrued in this integration step
- `K = 10000` is the characteristic accumulation scale (block-equivalents)
- `E_new` is the updated ledger value in [0, 1]

### 3.2 Equivalent cumulative form

For a chunk starting at E = 0 receiving total cumulative disturbance X:

```
E = 1 - exp(-X / K)
```

This form makes the history-independence property explicit: the final E depends only
on the cumulative total X, not on how X was distributed across sessions.

### 3.3 Key properties

1. **Bounded**: E ∈ [0, 1] always
2. **Monotone**: E never decreases when ΔX ≥ 0
3. **Diminishing returns**: each additional block-equivalent contributes less than the last
4. **History-independent**: same total X → same E, regardless of session structure
5. **No decay**: E = 0 input leaves E unchanged (permanent ledger)
6. **Continuous**: small inputs produce small changes; no discontinuities
7. **Numerically stable**: exp() is bounded away from overflow near E = 1

## 4. Parameter definition and justification

### 4.1 K = 10000 block-equivalents

The characteristic scale K was set to 10000 after evaluating the following scale points:

| Cumulative blocks | E | Scenario |
|---|---|---|
| 100 | 0.010 | Small mining session (~10 minutes) |
| 500 | 0.049 | Sustained afternoon session |
| 1,000 | 0.095 | Substantial session at one site |
| 2,500 | 0.221 | Extensive underground work |
| 5,000 | 0.394 | Large excavation, significant fraction of chunk |
| 10,000 | 0.632 | Characteristic scale (1/e complement) |
| 20,000 | 0.865 | Very large excavation |
| 40,000 | 0.982 | Near-total chunk excavation |
| 60,000 | 0.998 | Full strip-mine |

**Why not K=500 (the previous linear model)?**

With K=500 (linear), a ten-stack mining session (640 blocks) would push E to 1.0
immediately. Any further disturbance — over any timescale — would carry no information.
The scale correctly captures a single modest session, but fails to distinguish it from
massive excavations. The 500-block linear threshold was equivalent to saying "any
substantial mining fully saturates the ledger", which defeats the purpose of a
historical record.

**Why K=10000?**

K=10000 satisfies the design requirement that ordinary gameplay mining sessions do not
saturate E, while still reaching meaningful values after extensive excavation:

- A ten-stack session (640 blocks) produces E ≈ 0.062. The substrate correctly records
  that disturbance occurred, but registers it as a minor event.
- 5000 blocks (a large excavation, well beyond a typical session) produces E ≈ 0.394.
  This is clearly distinguishable from the small session.
- Near-complete chunk excavation requires 40,000+ blocks to push E above 0.98.

The D authorization gate (`MIN_DEEP_HISTORY = 0.10`, corresponding to E ≈ 950 blocks
at this K) means a location needs sustained, repeated disturbance across multiple
sessions before its D crosses the ecological recovery gate. This is the intended
behavior.

**Candidates evaluated:**

| K | 500-block E | 5000-block E | 40000-block E | Assessment |
|---|---|---|---|---|
| 500 | 1.000 | 1.000 | 1.000 | Saturates immediately — rejected |
| 2000 | 0.221 | 0.918 | 1.000 | Better but 500 blocks still prominent |
| 5000 | 0.095 | 0.632 | 0.9997 | Good middle ground |
| **10000** | **0.049** | **0.394** | **0.982** | **Selected** |
| 20000 | 0.025 | 0.221 | 0.865 | Signal too weak for modest disturbance |
| 50000 | 0.010 | 0.095 | 0.551 | Meaningful authorization requires implausible volumes |

K=10000 was selected because it:
- Keeps a ten-stack session below E=0.07 (ordinary mining does not saturate E)
- Produces E≈0.39 after a large but realistic excavation campaign
- Crosses the implicit D authorization threshold (~950 blocks) with significant but
  achievable work
- Keeps the full [0,1] range meaningful: different levels represent genuinely
  different amounts of historical disturbance

## 5. Relationship between E and D

The only field coupling E has is into the Depth (D) formation ledger:

```
ledger += depthLedgerExtentGain × E
       =  1.5e-4 × E  (per integration step)
```

D equilibrium (driven by E alone, with zero ongoing activity):

```
D_eq = extentGain × E / (v3FieldDepthDecay + depthSelfDamping)
     = 1.5e-4 × E / (2.0e-5 + 1.0e-4)
     = 1.5e-4 × E / 1.2e-4
     ≈ 1.25 × E × growthFactor
```

After the growthFactor self-limit (D cannot exceed Dmax):

```
D_eq ≈ 1.25 × E / (1 + 0.3125 × E)
```

For E = 1.0 (full saturation), D_eq ≈ 0.769.  
For E = 0.394 (5000 blocks), D_eq ≈ 0.37.  
For E = 0.095 (1000 blocks), D_eq ≈ 0.11.

D does not simply equal E. D is a dynamical variable with its own formation, decay,
diffusion, and erosion terms. E contributes one term to D's ledger; E's permanent
record provides a floor below which D cannot decay once E is elevated. This is the
structural permanence mechanism: D stays elevated as long as E is elevated, even
after A and M have fully decayed.

**D is not forced to equal E.** E=1 drives D toward ~0.769 asymptotically over ~1.7
in-game days; D retains all its existing dynamics.

**E does not couple into A, M, B, or S.** Only the D ledger term.

## 6. Why E has no decay

E is a **permanent ledger**. It records the historical fact that physical disturbance
occurred. This fact does not change with time:

- A chunk where tunnels were dug ten sessions ago is permanently different from a
  pristine chunk. The tunnels do not un-dig.
- Ecological recovery does not undo the physical alteration. Plants growing back over
  disturbed ground does not restore the substrate to its pre-disturbance state.
- Server restarts, chunk unloading, and long periods of inactivity do not change the
  physical history of a location.

If the game ever needs to represent physical restoration (block replacement, terrain
regeneration), that would require a separate positive accounting mechanism. It must
not silently erase E — it would need to explicitly add credits against the existing
ledger. This is a future design decision, not part of this implementation.

**E decay was explicitly rejected** because: any decay rate would mean that a location
becomes indistinguishable from pristine after some time, which defeats the purpose of
having a permanent historical record.
