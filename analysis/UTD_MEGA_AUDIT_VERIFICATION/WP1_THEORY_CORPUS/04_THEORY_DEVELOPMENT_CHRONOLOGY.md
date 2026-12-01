# Theory Development Chronology (Repository Evidence)

Dates below are document/commit dates when explicitly available. They do not prove the date a concept was first conceived. Files currently present as untracked may not have Git history; filesystem timestamps are metadata, not reliable authorship chronology.

| Approximate stage | Repository evidence | Development and status |
|---|---|---|
| Initial mod architecture, early history | Git commits `f834d9d`, `1c2eb3e`, `76226ec`; `docs/forensic_audit/10_GIT_HISTORY_AND_ARCHITECTURAL_EVOLUTION.md` | Fabric mod and scalar tension/gameplay integration. Need inspect historical source at each commit before treating detailed claims as exact. |
| Legacy scalar global/local dynamics | `docs/archive/EXTRACTED_EQUATIONS.md`; `docs/archive/PHASE_1_EXTRACTED_EQUATIONS.md`; `docs/archive/DYNAMICS_AND_STABILITY.md`; `docs/archive/SPATIAL_FIELD_ANALYSIS.md` | Scalar local tension L/T, global G, event inflow, decay, nonlinear growth, diffusion, scar, regional/global aggregates, storms. Some docs claim formal stability/boundedness. Later `EQUATIONS.md` explicitly labels this architecture removed. Preserve as historical, not current. |
| Substrate refactor documented | Commit `d35ba41` (2026-07-15 per `git log`); `docs/architecture_audit/EQUATIONS.md`; `docs/SUBSTRATE_AUDIT.md` | State reorganized into A/M/D/B/S; local tension derived from A/M/D; transport separate. Equation docs are source-derived and later become stale in parts. |
| Multi-aspect proposal and Python models | `demo/sinele/UTD_Multi_Aspect_Substrate_Extension.md`; `demo/sinele/ha` files; `demo/hia` probe materials; multi-vector archives | Proposal separates general substrate, modality and provenance; candidate equations and probes; recognizes that semantic aspect labels are not physical units. Proposal and code evolve independently. Multiple zip variants are duplicates/alternate snapshots; not treated as authoritative. |
| HIA field source audit and probe v2 | `demo/hia/UTD_FIELD_SOURCE_AUDIT_AND_HYPOTHESIS.md`; `UTD_FIELD_HISTORY_AND_SPATIAL_PROBE_V2.md`; associated Python/CSV | Calls out candidate defects and changes equations; probe reports what it does and does not establish. Explicitly not production or live evidence. |
| Research contract and v9 | `demo/hia/UTD_FIELD_CONTRACT_AND_COUPLING_V1.md`; V9 probe result/code/CSV bundle | Contract proposes sustained Memory qualification, D ledger, S stable formation, explicit local/regional B, aspect coupling, and preserved spatial richness. Probe has provisional coefficients and simplified grid; “research contract” is its declared authority. |
| Stage A–E production field-contract work | `docs/implementation/FIELD_CONTRACT_GAP_REPORT_STAGE_A.md`, B1/B2/B3, C/D/E reports (dated 2026-10-28) | Reports implement/test portions: memory qualification/S, depth ledger, B local/regional and transport split, modal API/persistence, telemetry/replay, then validation gate. Reports explicitly distinguish live-unvalidated state. B3 says resting baseline recovery removed; Stage E says live sessions, timescale calibration, multiplayer/performance remain unvalidated. |
| Dynamical reconstruction and source audit | `validation/UTD_DYNAMICAL_VALIDATION_01/substrate_reconstruction/` and `independent_audit/`; `validation/UTD_ROAD_ECOLOGY_CLOSURE/theory/` | Reconstructs runtime telemetry and source dependencies. Master report separates directly observed, reconstructed, source-only, not observed, contradicted, unresolved. This is stronger evidence discipline but remains one Minecraft session/model snapshot. |
| Current repository state | HEAD `6a997755` dated 2026-11-09; working tree contains extensive modifications and untracked theory/evidence | Current source may differ from HEAD and from source snapshots in dated audits. Current WP1 inventory therefore records filesystem state and Git tracking separately. |

## Revisions and abandoned formulations visible in corpus

1. **L/G scalar model → A/M/D/B/S substrate:** explicit in current equations preamble and archive designation. This is a structural/model revision, not mere relabeling.
2. **Memory:** older threshold/instantaneous formation descriptions are revised toward sustained exposure qualification and subsequent current-context modulation. HIA v1 proposes a timer; B1 report claims implementation; current source and current equations document differ.
3. **Depth:** earlier organization/activity growth was changed in B2 to filtered-activation/memory/absolute-flow ledger with positive-only capacity attenuation. Report calls values structural defaults.
4. **Transport:** destination incoming term is distinguished from pairwise antisymmetric net flux; B3 says local A-sink/depth modifiers intentionally break conservation. Thus blanket “transport conserves” claims need operator qualifiers.
5. **Baseline:** B3 introduces local B versus regional target and removes resting-org recovery. Current-facing equation text retains a resting term, a clear stale-document conflict.
6. **Resistance:** proposed S contracts specify neutral 0.5, damage/formation/recentering; the source-facing equation describes analogous structure but newer research documents add restrictions around current activation/burst/coherence.
7. **Aspects:** design moves from early two-channel snapshot to six provisional channels and broader open-ended proposal; not one stable, canonical basis.
8. **Stability claims:** archive stability analysis applies to older scalar equation. The 2026 audit identifies positive linearized growth in then-current incoming-only activation transport; later B3 and follow-on work changes transport semantics. Old stability results cannot be transported to newer model without fresh derivation.

## Abandoned or negative results

- `demo/hia/UTD_FIELD_HISTORY_AND_SPATIAL_PROBE_V2.md` documents defects motivating replacement/rework and explicitly limits what its 3-node probe establishes.
- V9 probe result file retains an observed failure mode as a warning and labels coefficients provisional.
- `demo/sinele/he/UTD_ARCHITECTURE_AND_MATH_AUDIT.md` (2026-10-26, §§0, 4, 7–8) reports positive linearized activation growth for a supplied snapshot and a seeded 3×3 run; it also distinguishes numerical reproduction from physical validity. This is a source-snapshot-specific audit claim, not universal theorem.
- Stage E reports some gates pass in unit/headless tests while performance is only single-chunk smoke and live/multiplayer scenarios remain unvalidated.

## Chronology confidence

Git history securely dates tracked commits and identifies a small set of tracked equation introductions. Most detailed proposal, probe, and reconstruction files are untracked in the present tree and include bundled copies/archives. Document-internal dates and version suffixes support a provisional sequence, but no authoritative version-control history for every artifact was found. Reconstructable at broad milestones, not at complete proposition-level provenance.
