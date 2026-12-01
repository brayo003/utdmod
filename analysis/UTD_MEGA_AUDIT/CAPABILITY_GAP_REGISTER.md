# Capability Gap Register

| ID | Gap | Evidence | Classification | Importance |
|---|---|---|---|---|
| G-01 | No canonical formal theory source/version located in repository | Current `EQUATIONS.md` says extracted from code; theory references are implementation audits | UNVERIFIED | Blocks rigorous theory-to-code adjudication |
| G-02 | Current equation documentation diverges from `FieldDerivative` for M and B | `MATHEMATICAL_DISCREPANCY_REGISTER.md` MD-02/03 | Documentation/fidelity gap | Update normative equations only after owner adjudication |
| G-03 | No declared physical units/derivation for normalized states and coefficients found | Source/parameter definitions; dimensionless code model | Unverified theoretical claim | Prevents physical interpretation/calibration claims |
| G-04 | Substrate, modal aspects and ecological disturbance “vectors” are distinct data models | `AspectType`, `DisturbanceInterpreter`, `SubstrateState` | Architecture clarity gap | Must document separate meaning and provenance |
| G-05 | Thermal and hydrological channels exist but have no active event contributions | `AspectContributionTable`, `AspectType` Javadocs | Disconnected/reserved | Avoid claiming full six-modality operation |
| G-06 | Several registered actuators lack confirmed live mutation evidence | AWE-5/7 limitations and reference fidelity matrix CLASS D | Runtime evidence gap | Requires later live campaign |
| G-07 | Third-party mod artifacts in repository do not prove loaded profile or compatibility | `assets/`; no profile manifest established | Unverified | Need target instance inventory before selection |
| G-08 | Companion API has no in-repo external consumer | `UTDEnvironmentApi`; only example adapter | API maturity gap | Consumer contract/integration test needed |
| G-09 | Source has auxiliary tick handlers and commented registrations | `UTDMod`, `TensionEvents`, `CompositeTickHandler`, `OptimizedTickHandler` | Connection audit gap | Caller-map before refactor |
| G-10 | AWE-8 scale/performance gate is not run | roadmap and programme status | Deferred by instruction | Must precede live performance claims |
| G-11 | Live runtime and unloaded-world behavior not evidenced by headless harness | AWE-7 limitations; reference matrix CLASS D | NOT EXERCISED | Preserve distinction in future campaigns |
| G-12 | Existing broad tree changes make historical source state and runtime artifact alignment uncertain | Initial dirty state; build output and source tree both modified | Provenance uncertainty | Record source/build/JAR hashes in next controlled run |
