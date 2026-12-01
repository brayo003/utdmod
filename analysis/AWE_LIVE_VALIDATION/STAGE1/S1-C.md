# S1-C — State provider live reads (Jade cross-reference)

**Stage:** 1 (Runtime smoke tests)
**World:** `WORLD_A` (`world_a`, seed `awe_live_stage1_20261121`)
**Date:** 2026-11-21 (UTC)
**Client:** SKLauncher `utd` instance, Fabric Loader 0.18.1, Java 17.0.17,
Jade 13.3.1, Baritone 1.10.7, UTD `1da5749a…`
**Server ground truth:** `/utdserver chunkinfo`, `/utdserver regions`,
`/utdserver ecology` over RCON.

The UTD Jade plugin registers an **entity** server-data provider and an entity
client component (`UTDJadePlugin.register/registerClient`, target `Entity.class`).
The tooltip is therefore shown by hovering an entity; it reports the UTD state of
the chunk the entity occupies.

---

## Procedure

1. Connected `AWEAgent` and let the chunk tick well over 100 ticks.
2. **Initialized case:** teleported the player into chunk (17,−3), spawned a
   stationary `NoAI` cow (`JadeTarget`) 2.5 blocks ahead, aimed the crosshair at
   it, and captured the tooltip.
3. Recorded `/utdserver chunkinfo 17 -3` immediately after the capture.
4. **Uninitialized case:** found a loaded chunk with no substrate state
   (19,−4), stood at the boundary in chunk (18,−4), spawned a stationary cow
   (`JadeTarget3`) 2 blocks across the boundary into (19,−4), and captured the
   tooltip.
5. Recorded `/utdserver chunkinfo 19 -4`.

Screenshots:
- `STAGE1/screenshots/S1C_initialized_chunk_17_-3.png`
- `STAGE1/screenshots/S1C_uninitialized_chunk_19_-4.png`

---

## Case 1 — initialized chunk (17,−3)

**Jade tooltip (rendered):**

```
JadeTarget
UTD
  Region: none
  Substrate
    Tension: 0.000
    Activation: 0.000
    Memory: 0.000
    Field depth: 0.000
    Structural resistance: 0.500
  Ecology
    State: uninitialized
Minecraft
```

**Server ground truth** (`/utdserver chunkinfo 17 -3`):

```
[UTD-CHUNK] chunk=17,-3 exposure=0.000 axisX=0.000 axisZ=0.000
  corridor=6.244e-28 road=0.000000 traversalThreshold=31.0 eligible=false
  regionIdentity=none
[UTD-CHUNK-FIELD] A=0.000000 M=0.000000 D=0.000007 B=0.000004 S=0.500000 T=0.000002
[UTD-CHUNK-SPATIAL] absent (no spatial traffic ledger)
```

`/utdserver regions` → `total=0` (no region formed yet);
`/utdserver ecology` → `retained_local_units=0` (no local ecology unit yet).

**Comparison:**

| Tooltip line | Server field | Server value | Rendered | Match |
|---|---|---|---|---|
| Tension | `T` | 0.000002 | 0.000 | ✔ (3 dp) |
| Activation | `A` | 0.000000 | 0.000 | ✔ |
| Memory | `M` | 0.000000 | 0.000 | ✔ |
| Field depth | `D` | 0.000007 | 0.000 | ✔ (3 dp) |
| Structural resistance | `S` | 0.500000 | 0.500 | ✔ |
| Region | `regionIdentity`/state | none | `Region: none` | ✔ |
| Ecology | local unit | absent | `State: uninitialized` | ✔ |

No value is fabricated: substrate is present (initialized) and rendered from the
server snapshot; region and ecology are legitimately absent and are stated as
`none` / `uninitialized`, not as zeros.

---

## Case 2 — uninitialized chunk (19,−4)

**Jade tooltip (rendered):**

```
JadeTarget3
UTD
  Substrate: uninitialized
  Ecology
    State: uninitialized
Minecraft
```

**Server ground truth** (`/utdserver chunkinfo 19 -4`):

```
[UTD-CHUNK] chunk=19,-4 … regionIdentity=none
[UTD-CHUNK-FIELD] absent (no substrate state for this chunk)
[UTD-CHUNK-SPATIAL] absent (no spatial traffic ledger)
```

The chunk is loaded (it is 2 blocks from the player) but has never had substrate
state created. Jade renders `Substrate: uninitialized` and
`Ecology State: uninitialized` — explicitly, rather than `Tension: 0.000` etc.

---

## Field → snapshot mapping (no client-side calculation)

The client component `UTDClientTooltip.appendTooltip` reads only the
server-synchronized `NbtCompound` (`accessor.getServerData()`) and wraps
`JadeTooltipModel.lines(view)` in `Text`. It never queries UTD state and performs
no simulation arithmetic. `JadeSnapshotView` carries exactly the presented
fields:

| `JadeSnapshotView` field | Source |
|---|---|
| `substrateAvailability` | `UTDEnvironmentApi.Availability` (`AVAILABLE` / `NO_REGION` / `CHUNK_UNLOADED` / `UNAVAILABLE`) |
| `localTension` | `EnvironmentSnapshot.localTension` |
| `activation` / `memory` / `fieldDepth` / `structuralResistance` | substrate snapshot A/M/D/S |
| `regionIdentity` / `regionState` / `regionAge` / `regionMaturity` / `regionChunks` | region snapshot |
| `ecologyAvailability` | `SnapshotAvailability` |
| `successionStage` / `ecologicalStability` / `vegetationCondition` / `degradationProgress` / `recoveryProgress` | `EcologySnapshot` |

All values originate server-side and are serialized to the client; the client is
a pure renderer.

---

## Verdict

**PASS.**

- Jade renders a UTD section with values that match server ground truth exactly
  at the tooltip's 3-decimal precision.
- Every displayed field maps to a real snapshot field; none is invented.
- `UNINITIALIZED` is displayed explicitly for a loaded-but-never-initialized
  chunk, not as fabricated zeros.
- No client-side UTD calculation: the client renders server-synchronized NBT
  only.

**Limitation / follow-up:** at Stage 1 no UTD region or local ecology unit has
formed yet (`regions total=0`), so the region and ecology *populated* rendering
is not exercised here. It is exercised in **S5-C** after regions and succession
exist. The Stage 1 requirement — real, non-fabricated values and correct
uninitialized handling — is met.
