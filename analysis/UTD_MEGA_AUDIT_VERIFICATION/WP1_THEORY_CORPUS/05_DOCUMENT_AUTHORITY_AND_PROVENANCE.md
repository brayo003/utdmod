# Document Authority and Provenance Assessment

## Verdict on canonical authority

**No canonical UTD theory manuscript was found in the searched repository corpus.** This is a bounded finding: no document explicitly establishes itself as the single complete, approved foundational manuscript with axioms/primitives, derivations, units, assumptions, predictions and falsification criteria, and no repository authority map designates one. It does not rule out external or private material.

The repository does contain extensive theoretical-adjacent content. “No canonical manuscript” must not be paraphrased as “no theory documents.”

## Authority categories

### Confirmed authoritative documents

- **For AWE project sequencing only:** `demo/slim/uul` declares itself authoritative roadmap in the user-provided project context. It is not a UTD theory authority.
- **For current implementation behavior only:** current `src/main/java` is the direct authority for code execution in this dirty checkout, not a theory authority. It may be modified relative to HEAD.
- No confirmed authoritative foundational theory document found.

### Potentially authoritative; owner adjudication required

| Document family | Why potentially important | Why authority is unresolved |
|---|---|---|
| `docs/architecture_audit/EQUATIONS.md` | Current-facing five-field equations, explicit source references | Self-identifies equations as code-derived; at least M/B portions conflict with source and B3 report; not a derivation manuscript. |
| `demo/hia/UTD_FIELD_CONTRACT_AND_COUPLING_V1.md` | Explicit contract for state meanings and coupling policies | Declares itself research contract/planning; says not every rule implemented; no owner ratification located. |
| `demo/sinele/he/UTD_ARCHITECTURE_AND_MATH_AUDIT.md` (and package copy/draft) | Extensive equation, architecture and evidence audit | Explicitly an audit/ADR/implementation contract; recommendations are proposed; source snapshot differs from current tree; duplicated drafts vary. |
| `simulation_lab/reference/PRODUCTION_CONTRACT.md` | Pins model-to-source fidelity and experiment contract | Governs reference laboratory, not necessarily foundational theory; snapshot/version scope controls. |
| `demo/sinele/UTD_Multi_Aspect_Substrate_Extension.md` | Broad conceptual multi-aspect design and safeguards | Explicitly an extension proposal with illustrative equations and open design decisions. |

### Supporting research and source-audit documents

- `demo/hia/UTD_FIELD_SOURCE_AUDIT_AND_HYPOTHESIS.md` — source findings and hypothesis, not settled theory.
- `demo/hia/UTD_FIELD_HISTORY_AND_SPATIAL_PROBE_V2.md` and V9 probe materials — candidate simulation, result claims, limitations and decision proposals.
- `demo/hia/UTD_INTERPRETATION_AND_MULTI_ASPECT_API_V1.md` — proposed API semantics.
- `validation/UTD_DYNAMICAL_VALIDATION_01/substrate_reconstruction/*` — source/telemetry reconstruction; separates evidence classes.
- `validation/UTD_ROAD_ECOLOGY_CLOSURE/theory/*` — implementation/source audits and prospective experiment design.
- `docs/implementation/FIELD_CONTRACT_STAGE_*_REPORT.md` — implementation and test claims for staged design contract.
- `simulation_lab/reference/EQUATION_FIDELITY_MATRIX.md`, `PRODUCTION_CONTRACT.md`, phase audits — numerical software fidelity contracts and experiment documentation.

### Historical or superseded

- `docs/archive/EXTRACTED_EQUATIONS.md` and `PHASE_1_EXTRACTED_EQUATIONS.md` explicitly mark the old scalar system pre-refactor/do-not-use as current.
- `docs/archive/DYNAMICS_AND_STABILITY.md`, `SPATIAL_FIELD_ANALYSIS.md` analyze the old scalar model and contain claims that cannot be carried to the five-field system without new proof.
- Tracked Git history through `d35ba41` and earlier commits supports the older implementation chronology; current `EQUATIONS.md` says the scalar ODE was removed.
- Duplicate zipped repository/source snapshots under `demo/sinele/` and HIA bundle need archive-level version reconciliation. They are not considered source-of-truth merely because bundled.

### Unresolved authority conflicts

1. Current-facing source equation document versus current derivative (M, B).
2. HIA contract, HIA probe, multi-aspect extension and production stages differ in D range, rates, gates, aspect semantics and intended couplings.
3. Old scalar analytical stability claims versus later field equations and changed transport operator.
4. Current working-tree code versus HEAD/public-source snapshots; substantial dirty modifications mean neither HEAD nor an untracked audit snapshot alone describes the whole local filesystem.
5. Research/validation documents sometimes use “formal,” “proof,” “complete,” or “established” for software-model results; claims require reading their assumptions and evidence tier.

## Provenance observations

- Git history is short and has one branch (`main`) plus `origin/main` at the same HEAD; commits include initial mod, interpreter, substrate docs/specs, and later threshold/persistence changes.
- Many central `demo/hia`, `demo/sinele/he`, `validation` and WP1 candidate files are untracked. Git log cannot date or establish authorship for untracked content. Filesystem mtime is mutable and only a local clue.
- Duplicate files exist in research bundles and zips. Hashes in `01_THEORY_CORPUS_INVENTORY.md` identify present filesystem bytes but do not establish provenance.
- `misc/wew.pdf` is not a PDF: `file` identifies UTF-8 text. Its contents are an old product/presentation pitch and make unsupported “production-ready” claims; it is not a mathematical manuscript. `misc/Untitled Document 1` is ASCII text and was inspected as a short non-theory note.
- Search found no `.tex`, `.bib`, or notebook-form manuscript in the project-owned corpus. Python probes and CSV/JSON outputs exist. No usable PDF theory manuscript was found. Third-party venv PDFs are excluded as bundled package assets, not UTD corpus material.

## Evidence hierarchy recommended for interpreting existing claims

1. For what a formula says: inspect dated mathematical source and its assumptions.
2. For what current software computes: inspect exact source snapshot and callers.
3. For software behavior: use reproducible tests/reference experiments with version/hash provenance.
4. For runtime behavior: use live observations tied to exact build/config/world.
5. For physical validity: require independently defined physical quantities, measurements, predictions, uncertainty and falsification tests. No checked artifact reaches this tier.

This is an audit recommendation, not a hierarchy already formally adopted by project owners.
