# Phase 9 — Event Producers and Exploration

**Status:** firesStarted PASS; structuresBuilt PASS as an explicitly bounded placement proxy;
exploration PASS
**Files:** `TensionEvents.java`, `TensionServerTick.java`, `PerturbationType.java`, `AspectContributionTable.java`

---

## 1. Counter status

| Counter | Production producer | Semantic status | Live evidence |
|---|---|---|---|
| `firesStarted` | Use-block with flint-and-steel or fire charge; next-tick confirmation that the target is `FIRE` | Defensible player-caused ignition confirmation | PASS: `fires=1` after ignition; world block verified as `fire` |
| `structuresBuilt` | Use-block with a `BlockItem`; next-tick confirmation that the expected block appeared and replaced a different block | **Intentional-placement proxy, not a multi-block structure detector** | PASS for producer: `structures=1` after placing netherrack; block verified |
| `treesCut` / `blocksMined` / etc. | Existing production pathways, unchanged | Existing | Existing tests + live forestry/mining |

### 1.1 Why `structuresBuilt` is a proxy

The task requires that a structure-building event distinguish intentional construction from
ordinary block placement. The Phase 9 producer confirms that a use-block action intentionally
placed a block and that the world accepted it on the next tick. It does **not** detect a
multi-block structure, a blueprint, a functional build, or the player's intent beyond the use
action.

**Measured:** placing a single netherrack block increments `structuresBuilt`.
**Interpretation:** that is a legitimate "intentional placement" signal, but it is not a
semantic structure detector. The counter is documented with that limitation and is not presented
as arbitrary structure inference. A future release that needs true structure semantics must add a
multi-block/blueprint definition rather than relabel this proxy.

### 1.2 Fire producer

The pending fire is counted only when the next server tick observes `Blocks.FIRE` at the target
position. Environmental spread, unrelated fire ticks and failed ignitions do not increment the
counter. The check is bounded and skips chunks that unloaded between use and verification.

### 1.3 Live counter test

A survival client placed netherrack and ignited it with flint-and-steel on the disposable
server:

- Region report changed from `fires=0, structures=0` to **`fires=1, structures=1`**.
- Independent block verification reported `netherrack` and `fire`.
- No other counter was incremented by the same action.

This confirms a live producer and next-tick confirmation. It does not upgrade the
`structuresBuilt` proxy into a structure detector.

### 1.4 Attribution and double-counting

Each supported event enters the region history through one production path. The placement and
fire queues are independent, so one ignition (place netherrack, then ignite) produces one
structure-proxy increment and one fire increment; the two events are semantically distinct and
both are block-confirmed. Tests cover queue bounds, chunk-unload safety and one-shot clearing.

## 2. Exploration

### 2.1 Definition and mechanism

Exploration is **session-scoped first entry into a chunk**, not every movement tick and not
every chunk load:

- `PerturbationType.EXPLORATION` was added.
- `TensionServerTick.recordExploration` keeps a per-player `Set<Long>` of discovered chunks.
- First entry emits one local perturbation through the same bridge as other gameplay inputs:
  `detail=chunk_discovery`, magnitude `0.0010`, with a zero aspect contribution so it does not
  masquerade as an industrial/biological input.
- Revisits emit nothing.
- Teleport/respawn destinations are marked observed without emitting an impulse; the next
  stationary tick therefore cannot reclassify the destination as a first entry.
- The ledger is cleared on disconnect and is intentionally session-scoped: a reconnect
  re-discovers the immediate area rather than granting permanent immunity.
- Creative/spectator movement does not generate exploration because the movement tracker returns
  before discovery for those modes.

### 2.2 Live evidence

| Action | Result |
|---|---|
| Teleport directly into a fresh chunk (`50,50`) | **No EXPLORATION trace** |
| Walk from that area into adjacent fresh chunk (`51,50`) | **One EXPLORATION trace** |
| Ordinary walk across chunks `49,12 → 48,12 → 47,12` | One trace per newly entered chunk |
| Revisit the same chunk in the same session | No second trace |
| Restart/reconnect | Immediate area can be re-discovered (documented) |

The trace includes `source=EXPLORATION detail=chunk_discovery chunk=<x,z> delta=0.00100`.
The exploration perturbation is visible in the semantic perturbation stream with
`event_type=EXPLORATION`.

### 2.3 Tests

- `TraversalLedgerTest` and `MovementDiscontinuityTest` cover teleport suppression/ledger
  lifecycle.
- `ResearchClassificationTest` covers the new perturbation type and zero aspect vector.
- Full suite: 723 tests / 104 classes / 0 failures.

## 3. Limitations

- Exploration is session-scoped, not permanently durable. This is intentional and documented.
- It is chunk-granular, not a novelty metric over biome/terrain.
- A player who reconnects inside a previously explored area will re-emit a discovery for that
  chunk. This is bounded by the bridge's normal suppression rules but is not a durable
  exploration history.
- The structure counter is a placement proxy; see 1.1.

## 4. Measured evidence vs interpretation

**Measured:** live counter changes, block verification, exploration traces, teleport negative
case, test results.

**Interpretation:** that first-entry is a defensible exploration signal and that intentional
placement is a bounded proxy. Neither is claimed to be a complete model of novelty or
architecture.

## 5. Evidence

- `evidence/logs/placefire.log`
- `evidence/logs/regions_after_placefire.log`
- `evidence/logs/exploration_walk.log`
- `evidence/logs/exploration_traces_after_walk.log`
- `evidence/reports_meta/forestry_exploration_perturbations.jsonl`
