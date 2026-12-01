# 12 — Final architecture audit verdict

## Verdict: PARTIALLY COMPLETE

The audit establishes a source-backed high-level architecture and a defensible provisional mod strategy, but it does **not** meet the prompt's COMPLETE conditions: 245 of 289 production Java files received metadata-only review, not semantic inspection; API-level inspection of third-party JARs was not exhaustive; full input, visualization and feedback paths remain incomplete; the actual SKLauncher profile is not identifiable from the repository. Claiming COMPLETE would be inaccurate.

## Direct answers

1. **What is UTD?** A server-authoritative Fabric mod combining per-chunk substrate state/evolution, regional environmental/ecological succession, interpretation/intent, actuators, visualization, persistence and research/telemetry systems.
2. **Major subsystems?** Fabric bootstrap; player/event inputs; five-field substrate and transport; endogenous ecology; regional environment/succession; interpretation; actuators; persistence; client visualization; research/diagnostics.
3. **What works by source reachability?** Tick registration, candidate integration, semantics/intent computation and actuator dispatch are connected in source. Source-only reachability is not live correctness.
4. **Implemented capabilities?** Five fields, spatial coupling, ecological M/D source, environment/ecology systems, semantic interpretation, registered actuators, persistence and visualization code exist. Some are gated or partial.
5. **Operational vs disconnected?** Core field/tick/interpretation/actuator paths connect in source. Modal is config-gated; weather's registered actuator is a no-op in generic dispatch and coordinator handles weather; external mods are not connected. Full per-class status remains unverified.
6. **Strong components?** Clear server tick boundary, gather/apply field integration, interpretation-actuator separation, telemetry, persistent regional identity and guarded vegetation logic.
7. **Weaknesses?** Full retained-state map copies on integration/interpretation cadence; static cache lifecycle requires complete review; current mod loader constraints conflict; actual external APIs and live effects are not verified; source breadth limits audit completeness.
8. **Primary AI?** Evaluate MobAwareness first for useful perception signals, but DEFER it: local JAR requires Loader >=0.19.3 versus project 0.15.10 and an integration API is unverified. Do not designate a deployable primary yet.
9. **Primary magic?** Scriptor is the best single gameplay candidate in current assets. Confirm target profile compatibility and adapter API first.
10. **Retain?** Architectury as Scriptor dependency; Fabric API as infrastructure; JustQuests optional only if quest progression contributes to the demonstration. Spell Library is not a Scriptor dependency and is incompatible by declared metadata; Nox has missing MidnightLib and overlap; Mob AI Tweaks is narrow and requires newer Loader.
11. **Redundant/unsuitable?** Do not co-select multiple broad AI overhauls absent distinct integration needs. Reject Spell Library for the declared target runtime; defer/reject Nox for absent required dependency and overlap. No deletion performed.
12. **UTD owns natively?** Substrate, ecological/environmental state, succession, interpretation, UTD visualization and field-actuated changes already present.
13. **External ownership?** Optional specialist spell system, mob perception/AI mechanics, and quest progression.
14. **Communication?** Prefer native Fabric events, then documented mod APIs/events; use minimal mixins only if no supported boundary exists. No adapter currently verified.
15. **Adapters?** Potential adapters for mob awareness input, Scriptor casting/ritual events, quest completion, and expanded vanilla action capture; each depends on API and profile verification.
16. **Extend first?** Trace visualization end-to-end; complete input contracts; quantify retained-state costs; live-validate native vegetation/ecology and persistence.
17. **Missing?** Verified external mod interoperability, comprehensive live observable feedback and complete source reachability evidence. Do not add new substrate dimensions before clarifying current modal mapping.
18. **Order?** Confirm runtime profile → complete source/call-path audit → trace numerical/visual outputs → validate resource/lifecycle behavior → select compatible specialist mods → build adapters → run AWE-8 → live campaign.
19. **Live validation?** UTD load on target profile, actual mod co-load and APIs, field visualization, successful vegetation/world effects, player/environment feedback, persistence across restart, server performance and safety/unloaded-chunk behavior.

## Multivector answer

The six aspect categories are implemented and their state persists; four currently receive event mappings while Thermal and Hydrological are reserved and receive zero. Modal semantics can retain a six-channel signature. However, substrate dynamics do not receive the six independent values: a mean exposure scalar influences Activation, Depth and regional Baseline pathways. The feature is off by default, and its validated third-party write sink has no production caller in the repository. It is therefore a partial multivector/aspect facility, not a complete general multimodal input architecture. Full source details are in `13_MULTIVECTOR_AND_API_TRACE.md`.

## Explicit scope boundaries

- Engineering architecture: partially mapped from source.
- Numerical/software validation: existing AWE evidence noted, not rerun.
- Scientific validation: out of scope and not claimed.
- Live Minecraft validation: NOT EXERCISED; no client/server/world was launched.
- AWE-8: NOT RUN.
- Mod deletion/removal: not authorized by the immediate read-only audit prompt; none performed.

## Repository preservation

Branch/HEAD/stash state were recorded. All pre-existing changes remain protected. Only new audit deliverables were added under this directory. Final status comparison is documented in the evidence manifest after hashes are generated.

## Repository preservation exception

Final comparison found that 109 pre-existing untracked files under `assets/the-spell-library-1.0.8/` disappeared after the initial inventory; the top-level JAR remains. No audit command intentionally removed or restored them. Cause is unknown. The directory was not recreated, and this deviation is recorded in the manifest.
