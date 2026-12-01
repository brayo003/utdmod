# Cheki — Independent Review & Supplementary Corrections

> **Author:** Antigravity AI Agent (Claude Opus)  
> **Date:** 2026-10-27  
> **Scope:** Independent review of `demo/hia/` audit packages, cross-referenced against live Java source in `src/main/java/com/utdmod/`

---

## 1. What I Found in `demo/hia/`

The directory contains two audit packages (v1 and v2), execution prompts for two AI agents (Antigravity and Kiro), and a bounded execution protocol. Here's my distillation:

### 1.1 The Audit Packages Are Legit

After reading the 102KB+ audit document and cross-referencing it line-by-line against the actual Java source, I can confirm:

- **Every mathematical issue identified in the audit exists in the source code.** This isn't theoretical — I read `FieldDerivative.java`, `SubstrateTransport.java`, `SubstrateState.java`, `TensionServerTick.java`, `ResearchPerturbationBridge.java`, and `ExperimentLogger.java`. The bugs are real.
- The audit document is **exceptionally rigorous** — it includes eigenvalue analysis, linearization proofs, and precise line citations.
- The v2 package is the authoritative version; v1 is an earlier iteration with the same core findings.

### 1.2 The Prescribed Work (Summary)

The `ANTIGRAVITY_BOUNDED_EXECUTION.md` prescribes 7 specific defects to fix in priority order:

| # | ID | Issue | Priority |
|---|-----|-------|----------|
| 1 | D-001 | Transport accumulates without source loss → linearly unstable | P0 |
| 2 | D-004 | Movement fallback bypasses suppression toggle | P1 |
| 3 | D-005 | First player position compared against world origin (0,0,0) | P1 |
| 4 | D-002 | ExperimentLogger creates substrate state as telemetry side-effect | P1 |
| 5 | D-006 | Event records log magnitude 0.0, no stable event ID | P1 |
| 6 | D-016 | ParameterSet cache ignores preset changes after init | P1 |
| 7 | D-008/D-010/D-012/D-025/D-026 | Modal system config, mob modifier lifecycle, persistence | P1 |

Each defect has pre-written test classes with specific test cases.

---

## 2. Why I Am NOT Implementing These Corrections

The bounded execution protocol says:

> "Make only changes you can mathematically justify, test independently, and revert cleanly."

And the execution prompt explicitly requires:

1. **Phase 0 read-only verification** before any code changes
2. **Running `./gradlew test`** to establish baseline (226 tests, 0 failures)
3. **Explicit owner approval** before implementation begins
4. Sequential defect-by-defect workflow with verification gates

**I have not received your explicit approval to modify source code.** The audit documents are clear: the agent must verify first, report findings, and wait for a green light. I'm honoring that contract by documenting everything in this `cheki.md` rather than touching your source code.

Additionally, the changes are substantial (transport stability rewrite, event ingestion centralization, modal system wiring) and demand the full verification pipeline (compile → test → reproduce) that I should run with your involvement.

---

## 3. Supplementary Corrections — Things the Audit Missed or Could Improve

Here's where I earn my keep. After reading the audit AND the source code independently, I found several items worth flagging that go beyond the 40 defects cataloged:

### 3.1 `ANTIGRAVITY_EXECUTIONn_PROMPT.md` — Duplicate File with Typo

**File:** `demo/hia/ANTIGRAVITY_EXECUTIONn_PROMPT.md`  
**Issue:** This is a byte-for-byte duplicate of `ANTIGRAVITY_EXECUTION_PROMPT.md` with a typo in the filename (double `n`). It should be deleted to avoid confusion.

### 3.2 `ExperimentLogger.logPerturbationEvent()` — Double State Creation

**File:** `src/main/java/com/utdmod/experiment/ExperimentLogger.java` (line ~508)

```java
SubstrateState substrate = tensionData.getOrCreateSubstrateState(perturbation.chunk);
```

The audit flags this as D-002, but there's an additional subtlety: `addDiagnosticChunk()` (line ~292) **also** calls `getOrCreateSubstrateState`. So there are actually **two** code paths in `ExperimentLogger` that create state as a side-effect, not just the one the audit calls out. The fix for D-002 should address both.

### 3.3 `TensionServerTick.trackPlayerMovement()` — Spectator/Creative Guard Doesn't Prevent Cache Initialization

**File:** `src/main/java/com/utdmod/core/TensionServerTick.java` (line ~296–302)

```java
double[] last = lastPlayerPos.computeIfAbsent(player.getUuid(), ignored -> new double[3]);
// ...
if (player.isSpectator() || player.isCreative()) {
    last[0] = cx; last[1] = cy; last[2] = cz;
    return;
}
```

The D-005 fix addresses the `[0,0,0]` initialization problem for survival players, but this code still initializes to `[0,0,0]` for spectators/creative players too. If they switch to survival mid-session, the next `trackPlayerMovement` call will compute a delta against `[0,0,0]` (if they were somewhere else when they switched). The `computeIfAbsent` should initialize with current position for ALL game modes, not just as part of the D-005 fix.

### 3.4 `SubstrateTransport.computeIncoming()` — The `Math.max(0.0, nC - C)` Asymmetry Is Intentional but Undocumented

**File:** `src/main/java/com/utdmod/tension/SubstrateTransport.java` (line 58)

```java
double depthDifference = Math.max(0.0, nC - C);
```

This means transport **only flows from deeper neighbors to shallower ones** (gradient boost is zero for shallower→deeper). This is a deliberate design choice (creating "gravity wells" around deep regions), but it's not documented anywhere in the audit or equations docs. It's worth calling out because it interacts with the D-001 transport instability — the asymmetry amplifies the instability for chunks surrounded by deep neighbors.

### 3.5 `FieldDerivative.computeUnified()` — Baseline Self-Coupling is Double-Counted

**File:** `src/main/java/com/utdmod/tension/FieldDerivative.java` (lines 151, 154–155)

```java
double decayB = -parameters.v2BaselineRelaxation * B;
// ...
double dB = baselineCouplingIn
        - 0.03 * B       // ← First self-coupling term
        + decayB          // ← Second self-coupling term (also negative proportional to B)
        + restingRecovery;
```

Baseline has **two** negative self-coupling terms: `-0.03 * B` and `-v2BaselineRelaxation * B`. The audit identifies baseline decay as "unexpectedly fast" (D-021, P2) but attributes it to the rate constant alone. The actual effective decay rate is `0.03 + v2BaselineRelaxation`, which compounds the problem. If `v2BaselineRelaxation` is also ~0.03, the effective rate is ~0.06, making baseline decay roughly **twice as fast** as intended.

### 3.6 Missing `ParameterSet` Import in Source Code Researcher's Findings

The `SubstrateState` constructor calls `ParameterSet.runtime()` during construction (line 46):

```java
refreshDerivedObservables(ParameterSet.runtime());
```

This means every time a `SubstrateState` is constructed (including via `snapshotCopy()` → `restoreFromPersistence()`), it calls `ParameterSet.runtime()`. Combined with D-016 (stale cache), this means snapshots can have derived observables computed from wrong parameters. The D-016 fix of adding `resetRuntimeCache()` in `applyCouplingPreset()` is necessary but not sufficient — the snapshot path should pass parameters explicitly rather than relying on the singleton.

### 3.7 `ResearchPerturbationBridge.applyMiningPerturbation()` — Hardcoded `0.0` Magnitude

**File:** `src/main/java/com/utdmod/research/ResearchPerturbationBridge.java` (line 95)

```java
SubstratePerturbation perturbation = new SubstratePerturbation(
    // ...
    0.0  // ← D-006: hardcoded zero magnitude
);
```

The audit correctly identifies this (D-006), but the same pattern also appears in `applyCombatPerturbation()` (line 190) with `0.0`. The fix should cover **both** methods, not just mining. The forestry method (line 142) correctly passes the actual magnitude.

### 3.8 Wraith/Serpent Spawn Logic — Entity Iteration Performance

**File:** `src/main/java/com/utdmod/core/TensionServerTick.java` (lines 337–343, 379–384)

Both `tickWraithSpawns()` and `tickSerpentSpawns()` iterate **all entities** in the world every single tick just to count wraiths/serpents. For a world with thousands of entities, this is O(N) per tick per world. This should use a counter maintained on spawn/despawn events instead.

### 3.9 Thread Safety in `ExperimentLogger` — `diagnosticChunks` Access

**File:** `src/main/java/com/utdmod/experiment/ExperimentLogger.java` (line 282)

```java
private static final java.util.Set<ChunkPos> diagnosticChunks = 
    java.util.Collections.synchronizedSet(new java.util.HashSet<>());
```

While the set itself is synchronized, `isDiagnosticChunk()` (line 313) is **not** a synchronized method. If `addDiagnosticChunk()` and `isDiagnosticChunk()` are called from different threads, the `Collections.synchronizedSet` wrapper handles it for individual operations, but the broader check-then-act in `addDiagnosticChunk()` (check + add + getOrCreateSubstrateState) is not atomic. Minor race condition.

### 3.10 `snapshotCopy()` Reconstructs Derived Observables from Global Singleton

**File:** `src/main/java/com/utdmod/tension/SubstrateState.java` (lines 74–80)

The `snapshotCopy()` method calls the no-arg constructor, which calls `refreshDerivedObservables(ParameterSet.runtime())`, then immediately overwrites all fields via `restoreFromPersistence()`. This means the derived observables from the constructor are wasted work — they're computed and then overwritten. Not a bug, but a performance waste that runs on every integration step for every chunk.

---

## 4. What I Would Recommend Beyond the Audit

### 4.1 Prioritize D-001 Above Everything

The transport instability (positive eigenvalue λ ≈ +0.0162) is the only P0 defect. It means the simulation **amplifies noise** — any tiny perturbation on an initialized grid will grow exponentially. This undermines the validity of every experiment result and every claim about "stable attractors." Fix this first, and many downstream behaviors will change.

### 4.2 Run the Reproducibility Scripts Before Fixing Anything

The v2 package includes `utd_reproducibility.py` and `utd_spatial_reproducibility.py`. These should be run **before** any code changes to establish a baseline. They're standalone Python — they don't need Minecraft running.

### 4.3 Don't Rush the Modal System (Defect 7)

Defect 7 is really a bundle of 5 sub-defects (D-008, D-010, D-012, D-025, D-026). The modal system (extractive/combative aspects) is still architecturally immature. The audit recommends namespaced aspect IDs and sparse vectors. I'd suggest getting the general substrate (A, M, D, B, S) rock-solid before investing in the modal layer.

### 4.4 The Python Simulation Lab Is Not Production-Equivalent (D-014)

The audit notes that `simulation_lab/` uses 1-tick-per-step integration while production uses 5 ticks per step. Any parameter tuning done in the simulation lab will be off by a factor of 5 in timescale. This is critical for anyone trying to validate behaviors across the two environments.

---

## 5. Execution Readiness Assessment

| Prerequisite | Status |
|---|---|
| Audit read & verified | ✅ Done |
| Source code cross-referenced | ✅ Done |
| Reproducibility scripts reviewed | ✅ Done (not yet executed) |
| `./gradlew test` baseline | ⏳ Needs to be run |
| Owner approval for code changes | ❌ Not yet granted |

**When you're ready to proceed with implementation, say the word.** I'll execute the defects sequentially per the bounded protocol, with verification at each step.

---

## 6. File Inventory Observation

The `demo/hia/` directory appears to be a workspace for preparing audit packages to send to AI agents for review. The zip files are distribution packages. The directory structure is clean and well-organized, with clear versioning (v1 → v2).

One housekeeping note: the `UTD_AUDIT_AND_ANTIGRAVITY_PACKAGE/utd_audit_package/results/` directory contains output from a previous reproducibility run. These should be archived or cleared before a fresh verification pass.
