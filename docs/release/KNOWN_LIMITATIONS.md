# Known Limitations

This file is deliberately conservative. A limitation is listed even when it is believed to be
benign, so it is not mistaken for validated behaviour.

## 1. Integration

- **No real third-party mod integration has been demonstrated.** The environment used for this
  release is offline and has no licence-reviewed, compatible third-party Fabric 1.20.4 mod. The
  public API and example adapter are implemented and unit-tested, but G-01 is BLOCKED, not PASS.
- The compile-time Baritone dependency is optional and not loaded by the released jar.

## 2. Validation coverage

- **No human hand-input playtest** was performed. Movement and mining validation used protocol
  bots and server commands. Human feel, keybind ergonomics and framerate perception are NOT
  TESTED.
- **No two-client multiplayer concurrency test** was performed. Region and substrate state are
  server-authoritative by construction, but simultaneous two-player attribution is not
  experimentally demonstrated.
- Nether/End regional persistence was exercised only insofar as the shared code path and the
  evidence report state; a dedicated multi-dimension live restart is reported in the Phase 9.1
  evidence directory and must not be inferred from the overworld result.

## 3. Environmental / tooling limits

- The Phase 8 termination cause remains UNKNOWN. Phase 9.1 did not reproduce it and there is not
  enough evidence to identify it. Absence of recurrence is not proof of cause.
- The Baritone invalid-command tab-completer NPE is third-party (`BlockOptionalMeta.getManager`
  on invalid `#mine oak_log 4`). It is cosmetic and does not affect UTD.
- Resource-pack loading is validated by launching the actual client and reading the log; static
  JSON parsing alone is not accepted as proof.

## 4. Instrumentation limits

- Tick-time percentiles measure the interval between Fabric's `START_SERVER_TICK` and
  `END_SERVER_TICK` hooks. This includes vanilla world/entity work and UTD's tick hook, but not
  launcher/JVM time spent outside the server tick.
- "Overrun" is defined as a tick above 50 ms; "warning" as a tick above 100 ms. These are
  instrumentation definitions, not vanilla's own warning counter.
- The actuator profiler keeps a bounded ring buffer (100,000 samples per operation). If a session
  exceeds that, the distribution covers the most recent window, while count and cumulative mean
  still reflect all recorded samples.
- Process RSS is sampled externally. It includes the JVM heap, metaspace, code cache, direct
  buffers and native allocations, so it is not interchangeable with heap usage.

## 5. Design limits

- Modal channels `THERMAL` and `HYDROLOGICAL` are reserved and have no event sources or
  downstream effect.
- Exploration is session-scoped by design and does not survive restart.
- There is no command that forces region split/merge; topology changes emerge from the active
  chunk set.
- Region records are metadata views. Per-chunk substrate state is not reconstructed from the
  region file; it remains in chunk data.
- Only three keys in `utd-mod-config.properties` are read at runtime. Other keys in that file are
  legacy and inactive.

## 6. Historical documentation

`START_HERE.md` was replaced in Phase 9.1. The original debug-build instructions are preserved at
`docs/archive/START_HERE_DEBUG_BUILD.md` for historical reference and must not be followed for
this build.
