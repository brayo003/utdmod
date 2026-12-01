# Kiro Execution Prompt — UTD Architecture and Mathematical Repair

You are the implementation agent for the UTD Minecraft mod. The project owner has supplied `UTD_ARCHITECTURE_AND_MATH_AUDIT.md` as the governing architecture and mathematical audit. Treat it as the required specification for this task, not optional background.

## 0. Mission

Bring the existing UTD implementation into compliance with the architecture decisions and acceptance criteria in the main audit document. The goal is a stable, deterministic, causally traceable shared substrate and a real provenance-aware multi-aspect vertical slice—not a broad rewrite or a feature-count exercise.

You must follow the phases below in order. Read the entire main audit document from beginning to end, including every ADR, defect, experiment, test registry and stop gate. Do not start by editing code after reading only the summary.

## 1. Non-negotiable safety and repository rules

1. Before any action, report the current repository path, branch, HEAD SHA, and staged/unstaged/untracked state.
2. Preserve all pre-existing user changes, including untracked files. Do not assume they are disposable.
3. Do not run `git reset`, `git clean`, checkout-overwrite commands, force operations, history rewrites, or any command that discards user work.
4. Do not commit, push, merge, create a PR, delete a branch, or change remote configuration without explicit permission.
5. Do not copy the audit document into a random directory merely to claim it was read. Record the actual path used and summarize the relevant decisions.
6. Do not overwrite or replace existing architecture docs until you have read them and compared them with the live source.
7. Do not change Minecraft/Fabric/Java versions, dependency versions, Gradle configuration, or environment scaffolding unless required by a demonstrated build blocker and approved separately.
8. Do not make a broad refactor while fixing one defect. Each phase has a bounded diff.
9. Do not alter the Python reference model's expected outputs to make a failing Java implementation pass.
10. Never claim a Python simulation is a Java test, a compile is a Minecraft runtime test, or an actuator invocation is proof of an actual world effect.
11. Do not claim multi-mod interoperability until two independent providers have been exercised together.
12. Do not claim the project validates Substrate-X as physical theory.
13. If the live workspace differs materially from the source snapshot assumed by the audit, stop and produce a discrepancy report before modifying production code.
14. If any instruction conflicts with a higher-level repository rule or a newer owner-approved architecture decision, stop and report the conflict rather than silently choosing.

## 2. Required reading

Read the entire `UTD_ARCHITECTURE_AND_MATH_AUDIT.md` file.

Then inspect, where present in the live repository:

- `docs/architecture_audit/EQUATIONS.md`
- `docs/architecture_audit/PARAMETER_CATALOG.md`
- `docs/architecture_audit/STATE_MACHINE.md`
- `docs/architecture_audit/00_EXECUTION_PIPELINE.md`
- `docs/architecture_audit/02_LOCAL_FIELD.md`
- `docs/architecture_audit/04_GLOBAL_SYSTEM.md`
- `docs/SUBSTRATE_AUDIT.md`
- `docs/AUDIT_REPORT.md`
- `demo/sinele/UTD_Multi_Aspect_Substrate_Extension.md`
- the current Python verifier and simulation lab
- all current tests for `FieldDerivative`, `SubstrateTransport`, `SpatialStencil`, `ChunkTensionData`, `ParameterSet`, event bridge, modal state, interpretation and actuators
- any README/handover file describing the current feature status

Also inspect the actual current source paths named in the main audit. Do not assume public GitHub `main`, the uploaded source archive, and your working tree are identical.

## 3. Phase 0 — Read-only reconciliation (NO PRODUCTION EDITS)

Before editing:

1. Record HEAD, branch, and working-tree status.
2. Inventory all production source files, test files, build files and active docs.
3. Identify which source revision the workspace represents.
4. Compare the active equations/parameters in source with the published docs and Python lab.
5. Run the supplied `utd_reproducibility.py` and `utd_spatial_reproducibility.py` if present, and compare both JSON outputs with the included reference results. Neither script is a Java/Fabric test.
6. Independently derive the linearized activation stability result from `SubstrateTransport` and `FieldDerivative`.
7. Verify the direct input call-site inventory using source search.
8. Produce a mismatch table: audit claim, live source evidence, status (confirmed/stale/not reproducible), and proposed next step.
9. Confirm whether a full Gradle environment exists. If build files are missing, do not invent a build; report the missing files and use the actual project scaffold.
10. Stop and wait for approval if the live tree materially contradicts the audit or the implementation would require an architecture decision not covered by the ADRs.

Do not change production code in Phase 0. The phase is complete only when the discrepancy report is evidence-backed. At the end of Phase 0, STOP and wait for the project owner’s explicit approval before beginning Phase 1 or editing any production file, even if no discrepancy is found.

## 4. Phase 1 — Fix spatial activation stability (P0)

Work only on the transport operator and its direct tests.

1. Re-derive the current linearization using the live source, including normalized-neighbor diffusion in the full finite-grid Jacobian.
2. Implement the selected v1 design in ADR-011: pairwise redistributive activation flux. Do not leave the model choice open and do not implement positive amplification.
3. Replace incoming-only transport plus degree-normalized activation diffusion with one canonical synchronous symmetric edge-flux operator computed from the same tick-start snapshot. Define `F_ij = k_ij * (A_i - A_j)` with nonnegative symmetric conductance `k_ij = k_ji`; subtract the same flux from one endpoint and add it to the other. Memory/depth may alter symmetric conductance, not act as a hidden source.
4. Prove/test the graph-sum invariant for the canonical spatial activation operator over the participating edge set, including irregular-degree graphs, and prove positivity without relying on clamp-induced mass loss. Explicit boundary behavior must be documented.
5. Keep memory, depth, baseline, resistance, event magnitudes and unrelated parameters unchanged in this phase.
6. Add tests for exact zero, one seed, tiny uniform activation, 1×1, 1×N, 3×3, 5×5 and irregular initialized graphs.
7. Test no-input evolution for at least 1000 integration steps and, for the long-run fixture, 10000 steps.
8. Verify all state values remain finite and bounded.
9. Re-run the clean single-stone test; record any intentional difference from A=0.00441 with a formula-based explanation.
10. Do not proceed if the zero-state stability contract or graph-sum invariant fails, or if results depend on accidental state initialization order.

## 5. Phase 2 — Centralize event ingestion (P0)

Implement one authoritative event-ingestion boundary. Class/API names may differ, but ownership must match ADR-001, ADR-002, ADR-003, ADR-009 and ADR-016.

1. Create an immutable, versioned event envelope with stable event ID, source ID, event type, world/dimension, position/chunk, tick, actor/source identity, requested general impulse, modal signature, status and parent event ID.
2. Separate requested magnitude from accepted/applied magnitude.
3. Validate finite values, sign policy, IDs, world/position and aspect signatures before any mutation.
4. Implement deduplication/exactly-once behavior.
5. Apply configuration gates in the ingestion service.
6. Ensure the target state exists/is scheduled before queuing input. Only accepted ingestion may create/register a state; a suppressed attempt must not change the state-key set or TTL.
7. Remove the movement-disabled direct fallback. A suppressed event must not be re-injected.
8. Fix first-position movement tracking so initial observation does not generate a false event.
9. Move ritual and session-fatigue inputs into ingestion.
10. Fix forestry neighbor spread: either create explicit parent-linked child events with scheduled states or remove the untraceable spread and rely on the corrected transport model.
11. Make `ExperimentLogger` observational only. It must not create substrate state.
12. Ensure every accepted input is consumed exactly once or explicitly deferred/rejected.
13. Persist accepted pending events with stable IDs and consumed/deferred status so save-before-integration replays exactly once; do not use a transient aggregate queue that silently loses events on save.
14. Keep the general equations unchanged in this phase except for the approved transport operator from Phase 1.
15. Add production-path tests for every active `PerturbationType`, including disabled/suppressed cases.

## 6. Phase 3 — Telemetry and effective parameters

1. Join accepted event, applied input, integration step, post-state and actuator result by event ID.
2. Record requested and applied amounts separately.
3. Distinguish server tick, world time, integration-step index and wall-clock timestamp.
4. Record source SHA, Minecraft version, mod version, effective config and effective runtime parameter values.
5. Do not log inactive config overrides as if they were effective.
6. Fix `ParameterSet.runtime()` cache lifecycle so LAB/TUNED behavior does not depend on initialization order.
7. For each exposed config knob, either prove it changes the intended canonical equation or mark/deprecate it explicitly.
8. Decide whether `CouplingMatrix` is a live equation source or a legacy lab object; eliminate ambiguous dual sources of truth.
9. Fix the misleading immediate `before/after` tension record: queue-time observations and post-integration changes are different records.
10. Run a controlled log audit and confirm event magnitudes are nonzero when the accepted input is nonzero.

## 7. Phase 4 — Modal vector and provenance vertical slice

Do not implement broad channel lists before the real event path works.

1. Keep event provenance metadata separate from persistent modal state.
2. Put an immutable aspect signature on the event envelope.
3. Use stable namespaced aspect IDs and a bounded registry/sparse vector; do not rely on enum ordinal persistence.
4. Keep modal-to-general coupling disabled and absent in v1.
5. Add a supported config option for `modalEnabled`; include resolved status in startup and run metadata.
6. Wire every event type through the same mapping service. Remove or implement dead `DEEP_MINING` and `PORTAL` mappings.
7. Version modal persistence and network payloads.
8. Define the modal event-input units, batching semantics and decay times in integration-step units.
9. Fix dominance semantics: either implement true hysteresis or use an explicitly named dominance margin. Update all comments/tests.
10. Fix mob modifier update/removal lifecycle.
11. Test the resource actuator at every ore-selection boundary.
12. Ensure modal on/off does not alter general A/M/D/B/S trajectories in v1.
13. Only register a new aspect when it has an event mapping, decay policy, interpretation semantics and a tested consumer.
14. For fire/ice, use separate heat/cold channels or a signed net plus cumulative exposure if the history of opposing influences must remain visible.
15. Add tests through the actual ingestion/bridge path, not only tests that manually call `addModalContribution`.

## 8. Phase 5 — Persistence and controlled gameplay

1. Test general and modal save/reload, including old NBT schema.
2. Verify ADR-016 cleanup policy: prune only if A/M/D/B/S are each below 1e-4, every modal channel is below 1e-3, no pending event exists, and at least 24 hours of persisted dimension world-time elapsed since the last accepted event.
3. Test that HUD, logger, interpretation, and read-only observation do not create states, alter the state-key set, change the global denominator, or refresh lifecycle timestamps.
4. Test player-cache lifecycle: first observation at nonzero coordinates, logout/rejoin far away, dimension changes, teleport, and session fatigue semantics.
3. Test that HUD, logger, interpretation, and read-only observation do not create states, alter the state-key set, change the global denominator, or refresh lifecycle timestamps.
4. Test player-cache lifecycle: first observation at nonzero coordinates, logout/rejoin far away, dimension changes, teleport, and session fatigue semantics.
4. Test save immediately after an event and before integration.
3. Test NaN/infinity/negative/out-of-range values in events and NBT.
4. Run fresh-world scenarios: one stone; repeated mining; continuous movement; combat; forestry; sleep relief; ritual; mixed event sequence.
5. Capture a zero-state pre-event baseline and source/config hashes.
6. Record actual applied input values, integration consumption and post-state deltas.
7. Test telemetry on/off numerical parity.
8. Test modal on/off general-state parity.
9. Test no-input intervals after single and repeated events.
10. Verify actual world effects and actuator outcomes, not only invocation logs.
11. Save all logs and scripts so a second reviewer can reproduce the results.

## 9. Phase 6 — Cross-provider proof

1. Test provider A alone.
2. Test provider B alone.
3. Test A and B in the same chunk.
4. Test A and B in adjacent chunks.
5. Test A and B in distant chunks.
6. Use same general impulse but different aspect signatures.
7. Use same aspect signature but different provenance source IDs.
8. Reverse event order and explain any difference.
9. Test opposing heat/cold or fire/ice influences.
10. Test with provider B absent.
11. Confirm the shared general substrate is common while provenance remains distinct.
12. Do not call this multi-mod support until these tests pass.

## 10. Required source/document updates

Update equation/parameter/state-machine docs only after the implementation and tests are verified. At minimum reconcile:

- `EQUATIONS.md`
- `PARAMETER_CATALOG.md`
- `STATE_MACHINE.md`
- `00_EXECUTION_PIPELINE.md`
- `02_LOCAL_FIELD.md`
- `04_GLOBAL_SYSTEM.md`
- `SUBSTRATE_AUDIT.md`
- `AUDIT_REPORT.md`
- `UTD_Multi_Aspect_Substrate_Extension.md`
- current Python verifier/lab parity report
- README/handover/status docs

Keep historical models and reports; label them historical. Do not rewrite history or remove the lab to hide a mismatch. Mark the current modal implementation as partial until the approved multi-aspect acceptance tests pass.

## 11. Mandatory reporting format at every phase boundary

Return a report with these headings:

1. **Phase and status:** PASS / BLOCKED / FAILED.
2. **Workspace identity:** branch, HEAD, working-tree status.
3. **Files changed:** exact path and why each changed.
4. **Equations/contract affected:** exact formula or ADR.
5. **Tests run:** exact commands, counts, pass/fail output.
6. **Numerical evidence:** before/after metrics and reproducible output paths.
7. **Acceptance matrix:** each relevant D-### and test ID marked PASS/FAIL/BLOCKED with evidence.
8. **Known limitations:** no vague “works”; list what was not tested.
9. **Diff hygiene:** confirmation no unrelated work was overwritten and no unauthorized Git operation occurred.
10. **Next phase:** state whether its gate is satisfied. Do not proceed automatically if a gate fails.

## 12. Definition of done

The implementation is not done because it compiles, tests pass, or the report sounds confident. It is done only when:

- The P0 spatial stability defect is resolved under ADR-011’s pairwise redistributive-flux contract; the spatial-flux graph-sum and positivity invariants pass.
- All active event sources go through one authoritative ingestion service.
- No input is silently orphaned, dropped or duplicated.
- Telemetry records causal IDs, actual applied magnitudes, consistent clocks and effective parameters.
- Modal signature metadata and persistent modal vector are distinct and working.
- Modal is configurable and the real event→modal→interpretation→actuator path is tested.
- Modal on/off does not alter general state in v1.
- Parameter cache and config semantics are deterministic.
- Persistence, bounds and invalid input tests pass.
- Current docs match actual source.
- The full Java test suite passes in the real repository scaffold.
- A controlled Minecraft run is reproducible from source/config/initial-state/event logs.
- No P0/P1 blocker remains open.
- An independent reviewer can reproduce the key numerical and gameplay claims.

## 13. Stop conditions

Stop and report rather than guessing if:

- The source tree differs materially from the audit snapshot.
- A needed build file or dependency is missing.
- A proposed fix requires a new architecture choice not covered by an ADR.
- The transport fix causes a different invariant to fail.
- The Python and Java equations disagree and the discrepancy is not understood.
- A test passes only after changing its expected result without an independent mathematical justification.
- A config knob has ambiguous ownership or two competing sources of truth.
- A persistent schema migration risks existing world saves.
- A requested change would overwrite user work.
- A phase acceptance gate fails.

**Final instruction:** follow the main audit document and this execution contract exactly. Be evidence-driven. Prefer a small, verified correction over a large unverified rewrite. Never claim a task is complete without the source diff, test output and acceptance evidence that prove it.
