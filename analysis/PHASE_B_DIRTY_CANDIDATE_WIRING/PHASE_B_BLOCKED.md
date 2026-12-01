# Phase B — Dirty-Candidate Production Wiring: UNBLOCKED

**Date:** 2026-11-21
**Repository:** `/home/lenovo/Git/new_world`
**Branch / HEAD:** `main` / `6a997755b235f5bd84590bc8d583b8cd8560973e`
**Predecessor:** Phase A4 (COMPLETE) — `analysis/PHASE_A4_BOUNDED_SPATIAL_SELECTION/`
**Status:** **UNBLOCKED** — OD-02 and OD-03 resolved by owner 2026-11-21.

---

## 1. Intended scope

Wire the Phase A2 `DirtyIntegrationQueue` into the production substrate integrator so that
`ChunkTensionData.collectLoadedIntegrationCandidates(...)` no longer iterates every retained
substrate key every five ticks. The candidate set would be driven by the boundary's change signal
instead of a full scan of `substrateBoundary.positionSnapshot()`.

Primary change site: `src/main/java/com/utdmod/tension/ChunkTensionData.java`
(`collectLoadedIntegrationCandidates`, `integrateAllSubstrateStates`) and the caller in
`src/main/java/com/utdmod/core/TensionServerTick.java` (`tickSubstrate`).

---

## 2. Owner decisions (recorded 2026-11-21)

### OD-02 — Numerical divergence policy

**Decision: Staged Option C.**

No production replacement until divergence is quantified, explained, and explicitly approved by
the owner.

The agent must first investigate the dependency structure of the substrate integrator:

1. Whether every chunk's update depends on neighbouring chunks.
2. Whether the dependency graph can identify all chunks that must be processed when one chunk
   changes.
3. Whether unchanged chunks can safely retain their previous state.
4. Whether deferred updates alter the effective integration interval.
5. Whether numerical divergence grows, stabilises, or decays over time.

Then compare the full-scan reference against the bounded implementation using identical initial
conditions and perturbations. Measure at minimum:

- Maximum absolute state divergence per substrate variable (A, M, D, B, S).
- RMS state divergence.
- Relative divergence.
- Regional and global aggregate divergence.
- Long-term trajectory divergence.
- Conservation and mathematical invariants.
- Whether qualitative behaviours change: bistability, hysteresis, regional differentiation,
  ecological succession.

**Acceptance rule:** no production replacement until the divergence is quantified, explained, and
the owner has approved the stated tolerances. If exact equivalence is achievable, it must be
preserved. If not, the agent presents the divergence report and waits for explicit approval before
switching production.

### OD-03 — Integration epoch visibility

**Decision: Option A — previous completed epoch only.**

Two state layers:

| Layer | Description |
|-------|-------------|
| **Published state** | Last fully completed epoch. All ordinary readers (interpretation, actuators, API, telemetry, companion integrations) access only this layer. |
| **Working state** | Current in-progress epoch. Invisible to all ordinary readers until the epoch is complete and validated. |

Commit is a single logical transition: working state becomes published state atomically once the
epoch is complete.

Every published snapshot must carry an epoch identifier so telemetry and external integrations
can identify precisely which completed simulation state they are observing.

The publication mechanism must not introduce a large copying or synchronisation spike. The agent
must investigate immutable snapshots, versioned state buffers, or an equivalent efficient
mechanism.

**Rationale:** a partially updated epoch would create apparent spatial gradients caused by the
scheduler rather than the underlying dynamics, corrupting telemetry and external observations.
UTD calculates incrementally but always exposes complete and coherent states.

---

## 3. What already exists (from A2, unchanged)

- `DirtyIntegrationQueue` — coalescing, versioned dirty set on the authoritative A1 boundary.
- `IntegrationEpoch` — freeze / stage / commit vehicle with budgets and backlog accounting.
- Production currently integrates **all** loaded candidates to preserve numerics.

---

## 4. Required implementation sequence

1. **Dependency investigation** — establish the neighbourhood closure and whether dirty-only
   candidates drop any live transport/baseline dependency.
2. **Differential measurement** — run full-scan vs bounded on identical initial conditions;
   produce the divergence report.
3. **Owner approval** — present divergence numbers; wait for explicit tolerance sign-off.
4. **Production wiring** — only after step 3 approval, wire the queue into
   `collectLoadedIntegrationCandidates` and `integrateAllSubstrateStates`.
5. **Epoch publication** — implement two-layer state with epoch identifiers and efficient
   atomic commit.
6. **Evidence package** — `analysis/PHASE_B_DIRTY_CANDIDATE_WIRING/` report, divergence CSV,
   acceptance, manifests.

---

## 5. Interaction with C and D

OD-03 also unblocks **Phase C** (interpretation consumes the previous completed epoch).
OD-04 (now also resolved — see below) unblocks **Phase D** (region rebuild wiring).

Both C and D may proceed once Phase B's production wiring is in place, since they depend on the
two-layer state model B introduces.
