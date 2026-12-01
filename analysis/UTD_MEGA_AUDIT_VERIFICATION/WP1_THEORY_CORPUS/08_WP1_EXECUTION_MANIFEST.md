# WP1 Execution Manifest

## Repository baseline and preservation

- Root: `/home/lenovo/Git/new_world`
- Branch: `main`
- HEAD: `6a997755b235f5bd84590bc8d583b8cd8560973e`
- Initial worktree: extensively dirty, with tracked modifications/deletions/renames and many untracked artifacts. The exact pre-existing state was recorded from `git status --short` before creating WP1 outputs; this package does not attribute those paths to WP1.
- Existing audit output directories: `analysis/UTD_MEGA_AUDIT/`, `analysis/UTD_MEGA_AUDIT_VERIFICATION/`, `analysis/UTD_MOD_AUDIT/`.
- Existing theory/evidence roots inspected: `demo/`, `docs/`, `analysis/`, `validation/`, `simulation_lab/`, `archieve/`, plus root `misc/`, source-tree comments and Git history. Directory map was obtained with read-only `find`/`rg --files`.
- No production, test, historical theory/evidence or prior audit file was edited. New files are only in this `WP1_THEORY_CORPUS` directory. No Minecraft, AWE-8, simulations, tests, installs, or Git mutations were run.

## Search methodology

1. Enumerated repository text/document formats (`md`, `txt`, `tex`, `bib`, `rst`, `py`, `ipynb`, `R`, `jl`, `m`, `json`, `csv`, `tsv`, YAML, Java/Kotlin/Scala, PDF/docx/odt, HTML/XML/org/adoc), excluding build outputs, compiled `bin/`, `.gradle`, and `node_modules` for initial candidate enumeration.
2. Searched repository text for UTD, substrate, information gravity/flow, fields, equations, hypotheses, derivations, memory/depth/baseline/resistance, coupling, quantum/relativistic/gravity and falsifiability terms. First format inventory contained 4,519 paths; content term search returned 1,887 paths (broad hits include source, tests, logs and generated data, not 1,887 theory documents).
3. Built a focused filename/topic candidate inventory of 588 files across `demo`, `docs`, `validation`, `simulation_lab`, and `archieve` using theory/equation/field/substrate/dynamics/coupling/model/research/probe/audit terms. Every one of these 588 files was opened for metadata and a content cue, full-file SHA-256 hashed, sized, timestamped, and marked tracked/untracked in `01_THEORY_CORPUS_INVENTORY.md`. A preliminary role is assigned; a candidate listing is not proof of full semantic review.
4. Separately inventoried 15 loose text/ZIP containers, including the malformed text file named `misc/wew.pdf` and UTD theory/evidence archives. ZIP central directories were listed read-only, not extracted. Embedded files are not each hashed in this package.
5. Reviewed selected primary theory/implementation/evidence documents and source excerpts; assigned authority status from each document’s own stated purpose and content. Examined Git branch/HEAD/log for equation docs and relevant commits; did not inspect or alter stash contents.

## Coverage counts and inspection boundary

- Focused file candidates: **588**; metadata/content cue/hash rows: **588**.
- Additional non-text/container records: **15**.
- Files fully reviewed or section-focused for substantive content in this WP1: **25**. This count does not include metadata-only inventory rows and must not be read as full-document coverage of every candidate.
- Theory primitives catalogued: **19** (including explicit “not found” rows for quantum/relativistic claims and physical gravity).
- Major equations/formulations catalogued: **24**.
- Major propositions mapped in CSV: **22**.
- Gap register entries: **20**.
- Full canonical theory manuscript identified: **0**.

### Substantive content review set and depth

| File | Review depth in this WP1 |
|---|---|
| `docs/architecture_audit/EQUATIONS.md` | Full formula-bearing sections and remaining equation headings/sections inspected (lines 31-311 plus primary state preamble). |
| `docs/archive/EXTRACTED_EQUATIONS.md` | Historical designation and scalar/global/local equation sections inspected; not all 507 lines. |
| `docs/archive/PHASE_1_EXTRACTED_EQUATIONS.md` | Historical designation, local and regional formula sections inspected; not all 463 lines. |
| `docs/archive/DYNAMICS_AND_STABILITY.md` | Equilibrium, linear/Fourier, Lyapunov and boundedness claims inspected; later sections heading-scanned, not fully rederived. |
| `docs/archive/SPATIAL_FIELD_ANALYSIS.md` | Spatial operator, state vector, summary PDE and selected claims inspected; not a line-by-line full review. |
| `demo/hia/UTD_FIELD_CONTRACT_AND_COUPLING_V1.md` | State contract, coupling policy, spatial/compatibility and acceptance sections inspected. |
| `demo/hia/UTD_FIELD_SOURCE_AUDIT_AND_HYPOTHESIS.md` | File purpose and key source/hypothesis claims inspected; not all embedded arguments independently reproduced. |
| `demo/hia/UTD_FIELD_HISTORY_AND_SPATIAL_PROBE_V2.md` | History, changed candidate, probe results/limits inspected. |
| `demo/hia/UTD_INTERPRETATION_AND_MULTI_ASPECT_API_V1.md` | Structure and section outline inspected; proposal status and core API distinctions reviewed; not every pseudocode statement verified. |
| `demo/hia/UTD_HYBRID_RICH_FIELD_PROBE_V9_RESULTS.md` | Results, failure warning and claim boundary inspected. |
| `demo/sinele/UTD_Multi_Aspect_Substrate_Extension.md` | Selected sections on scalar/vector distinction, architecture, units, math safeguards and testing inspected; 1,082-line document not read line by line. |
| `demo/sinele/he/UTD_ARCHITECTURE_AND_MATH_AUDIT.md` | Executive findings, evidence hierarchy, vocabulary, equation sections and experiment/defect headings inspected. Packaged copy exists; versions not fully diffed. |
| `docs/implementation/FIELD_CONTRACT_STAGE_B2_REPORT.md` | Full document. |
| `docs/implementation/FIELD_CONTRACT_STAGE_B3_REPORT.md` | Full document. |
| `docs/implementation/FIELD_CONTRACT_STAGE_C_REPORT.md` | Full document. |
| `docs/implementation/FIELD_CONTRACT_STAGE_E_REPORT.md` | Full document. |
| `validation/UTD_DYNAMICAL_VALIDATION_01/substrate_reconstruction/SUBSTRATE_EVOLUTION_MASTER_REPORT.md` | Scientific assessment/evidence tiers and selected limitations, lines 100-230; not all report. |
| `validation/UTD_DYNAMICAL_VALIDATION_01/substrate_reconstruction/COUPLING_ANALYSIS.md` | Section structure and theory-vs-implementation headings inspected; not all 446 lines. |
| `validation/UTD_DYNAMICAL_VALIDATION_01/substrate_reconstruction/FIELD_EVOLUTION_ANALYSIS.md` | Section structure and evidence topics inspected; not full quantitative table review. |
| `validation/UTD_ROAD_ECOLOGY_CLOSURE/theory/MULTIVECTOR_SOURCE_AUDIT.md` | Sections and claims outline inspected; detailed tables not all independently rechecked. |
| `validation/UTD_ROAD_ECOLOGY_CLOSURE/theory/S_AND_BASELINE_SOURCE_AUDIT.md` | Section headings/design claims inspected; full details not independently recomputed. |
| `simulation_lab/reference/EQUATION_FIDELITY_MATRIX.md` | Substantial equation/orchestration matrix inspected; lower sections truncated in tool output and not fully audited. |
| `docs/forensic_audit/10_GIT_HISTORY_AND_ARCHITECTURAL_EVOLUTION.md` | Timeline excerpts inspected and compared with `git log`. |
| `docs/forensic_audit/PROJECT_EVOLUTION_SINCE_GITHUB.md` | Timeline/source status excerpts inspected; current working tree may supersede it. |
| `misc/wew.pdf`, `misc/Untitled Document 1` | Whole short text bodies inspected; first is text mislabeled `.pdf`, neither is a formal theory manuscript. |

Selected implementation source excerpts read to establish equation context: `src/main/java/com/utdmod/tension/FieldDerivative.java`, `SubstrateState.java`, `SubstrateTransport.java`, `RegionalBaseline.java`, `ParameterSet.java` (focus/relationship is reported; this package does not constitute full source audit). These are implementation evidence, not theory documents.

## Exclusions and reasons

- Build outputs, compiled classes, dependency caches, `.venv` package documentation/assets, and Minecraft world/save contents were excluded from theory-document classification. These are not treated as theory sources; no world was opened or changed.
- AWE campaign model/performance/validation files are theory-adjacent application evidence. They are discoverable under the full filename candidate list but were not exhaustively catalogued equation-by-equation here.
- Large raw trajectories/CSVs/JSONL and screenshots were hashed and their headers/cues recorded when among the 588 candidates, but their rows were not all statistically reanalyzed. Their evidentiary claims remain bounded to their reports.
- ZIP containers were listed but not extracted to avoid creating files or obscuring archive boundaries. Embedded duplicate/superseded theory versions therefore remain unresolved.
- There are 1,887 broad term-search hits; all were not individually opened. Most include code, tests, runtime logs, and generated files. The focused inventory is not a claim that every theoretically relevant item has been found.
- No `.tex`, `.bib`, or `.ipynb` theory manuscript was found in the project-owned searched corpus. A `.pdf`-named local text note was inspected. This is not a search of external/private storage.

## Inspection failures / limitations

- Tool output truncation prevented complete review of several long reports and audit documents. Exact sections read are stated above.
- Dirty worktree, duplicate ZIP snapshots and untracked docs prevent reliable repository chronology for much of the theory corpus.
- No mathematical equations were executed, fitted, or independently proved in this package. No new simulations were run.
- This is a substantial WP1 reconstruction, but it does not meet every “every relevant file fully inspected” condition; verdict is PARTIALLY COMPLETE.

## Output hashes

Hashes cover the eight substantive deliverables below. This manifest intentionally does not hash itself (avoids recursive self-reference); the final verdict records its resulting hash after generation.

| Deliverable | SHA-256 |
|---|---|
| `01_THEORY_CORPUS_INVENTORY.md` | `39a19fea1ee1bf0535015444de16731c66acad2a458b455cdc92b2d36e697e72` |
| `02_THEORETICAL_PRIMITIVES_REGISTER.md` | `cd43f7fb80d013eccc90100304e3583e13066d8b2ee7dd32ac6ab7053d4fca5e` |
| `03_EQUATION_AND_FORMULATION_CATALOGUE.md` | `af67a0d704dfc63f745f259d0ed1b16bf241582f6282255c65b65f4642d1dc25` |
| `04_THEORY_DEVELOPMENT_CHRONOLOGY.md` | `8d108b4115f9396e64b0dffdb2d5027d1ca8fc4281b620eb1258e7b87ecad810` |
| `05_DOCUMENT_AUTHORITY_AND_PROVENANCE.md` | `eb4f0876fa7bd84186aa55710976a2a238d4f8e34941bc5e48f7cec28475ce92` |
| `06_THEORY_TO_EVIDENCE_MATRIX.csv` | `6fe348cc380621a7eb59c57cdedb77ec8799da328b96fdd995e2972a34b4e09b` |
| `07_THEORY_GAP_REGISTER.md` | `aeb3273ca722afcfb01682c56cf11ec64c4670840d42a52cb99c8ea47eecefd5` |
| `09_WP1_FINAL_VERDICT.md` | `31e296780857c33872446ff9048f756d6369f76226ffb5d7bb3423186ea07500` |
