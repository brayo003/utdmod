# Live Minecraft Telemetry Validation Checklist (Post-Forensic Audit)

Use after enabling opt-in semantic telemetry. This does **not** replace Stage E gates; it adds telemetry-specific checks.

Updated 2026-10-28 after the event/telemetry/replay forensic audit.

## Configuration flags

| Property | Default | Role |
|---|---|---|
| `semantic_telemetry_enabled` | `false` | In-memory semantic buffer + live `recordPerturbation` / field snapshots |
| `semantic_telemetry_persist` | `false` | When enabled **with** telemetry, append JSONL under `utd_logs/semantic_telemetry/<session>/semantic.jsonl` |
| `modal_enabled` | `false` | Aspect contributions + modal integrate; aspect fields appear on semantic events/snapshots only when on |

Shipped defaults remain off. Session-only overrides in `utd-mod-config.properties` (or equivalent runtime props).

## Pre-flight

- [ ] Working tree backed up / branch noted (`git rev-parse HEAD`)
- [ ] `semantic_telemetry_enabled=false` confirmed default in shipped config
- [ ] For session: `semantic_telemetry_enabled=true`
- [ ] Recommended for durable capture: also `semantic_telemetry_persist=true`
- [ ] If testing aspects: `modal_enabled=true`
- [ ] Dedicated test world (no force-load experiments outside documented SOP)
- [ ] Note software revision / dirty-tree hash

## How records are produced

1. **Perturbation events** — `ResearchPerturbationBridge` records exactly one `semantic_perturbation` per successful local/mining/forestry/combat apply (`provenance=live_utd`). Forestry neighbors receive impulses but **not** duplicate semantic events.
2. **Field snapshots** — after each integration batch for scheduled chunks, with `integration_phase=post_substrate_post_modal` (substrate + modal from the same step).
3. **ExperimentLogger** — independent JSONL under `logs/utd_experiments/`; do not treat it as a substitute for semantic records.

## Enable / collect / export / preserve

1. Set flags as above; launch server/client.
2. In-memory: call/inspect is via mod internals / post-session dump if instrumented; primary durable path is persist JSONL.
3. Durable file: `utd_logs/semantic_telemetry/<yyyy-MM-dd'T'HH-mm-ss>/semantic.jsonl`
4. On clean server stop, persist writer is flushed/closed (`UTDMod` SERVER_STOPPING).
5. Copy the session directory off-box before deleting the world.
6. Optionally also archive `logs/utd_experiments/<run>/experiment.jsonl` for cross-checks.

## What to inspect in resulting records

- [ ] `semantic_perturbation` rows exist for gameplay actions (not only `semantic_field_snapshot`)
- [ ] Each perturbation has a unique `event_id` (UUID string)
- [ ] Matching snapshot ticks/chunks after integration cadence (~every 5 server ticks)
- [ ] `integration_phase` is `post_substrate_post_modal`
- [ ] `provenance` is `live_utd` for live events
- [ ] No growth when telemetry disabled mid-session
- [ ] If persist on: file length grows; `droppedCount` not required unless buffer filled (50k)

**Correlation rule:** join by `(tick, chunk_x, chunk_z)` plus `event_id` for events. The `event_id` disambiguates same-tick same-chunk events (e.g., multiple blocks broken, multiple entity kills). Do **not** claim unique causal attribution from time proximity alone when multiple events share a tick/chunk without distinct IDs.

## Session protocol (controlled first session)

- [ ] Idle 2 minutes — confirm A decays; telemetry buffer/file grows only when enabled
- [ ] Single stone break — one mining semantic perturbation; extractive aspect once if modal on; later snapshot shows post-modal extractive if modal on
- [ ] Log break — forestry path; one origin semantic event; neighbor chunks may show field response in snapshots without extra perturbation rows
- [ ] Enchant table use — arcane aspect once (modal on)
- [ ] Ritual block use — impulse + arcane via bridge
- [ ] Sleep tick relief — negative impulse; biological aspect once (modal on)
- [ ] Sustained mining 3+ minutes — Memory qualification timer advances when A held
- [ ] Disable telemetry mid-session — confirm no further semantic buffer/file growth; field still evolves
- [ ] Confirm ExperimentLogger still independent of SemanticTelemetry
- [ ] Stop server cleanly; verify JSONL flushed if persist was on

## Must not claim from one session

- [ ] Coefficient calibration
- [ ] Multiplayer correctness
- [ ] Performance under region load
- [ ] THERMAL/HYDROLOGICAL semantics (inactive)
- [ ] Causal event→snapshot identity beyond tick/chunk correlation

## Capture checklist

- [ ] Preserve `utd_logs/semantic_telemetry/.../semantic.jsonl` and/or in-memory export
- [ ] Preserve ExperimentLogger JSONL if used for cross-check
- [ ] Record tick range, world seed, modal/telemetry/persist flags
- [ ] Attach go/no-go note for coefficient work
