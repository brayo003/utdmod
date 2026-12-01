# L0/L1/L2 Execution Readiness
## Phase 2.2 Gate — Pre-Campaign Check

---

## Readiness status

| Profile | Environment ready | Config ready | Artifact ready | Authorized to run |
|---|---|---|---|---|
| L0 | YES | YES | YES | Phase 2.3 required |
| L1 | YES (MAT staged) | YES | YES | Phase 2.3 required |
| L2a | YES | YES | YES | Phase 2.3 required |
| L2b | YES | YES | YES | Phase 2.3 required |
| L2c | YES | YES | YES | Phase 2.3 required |
| L2d | YES | YES | YES | Phase 2.3 required |
| L2e | NO | RESERVED | NO | Separate auth required |

**Minecraft has not been launched. All readiness is provisioning-level.**

---

## L0 — UTD baseline acceptance criteria (from Phase 2.1)

1. No UTD lifecycle regression — VillageActuator runs independently; conditioning transitions logged.
2. No competing villager conditioning — only UTD VillageActuator active.
3. No uncontrolled navigation-write increase — L0 baseline establishes the reference count.
4. No persistent attribute modifier leakage — verify on entity unload.
5. No unacceptable passive-animal regression — passive mob behaviour matches vanilla expectation.
6. No unexplained AI oscillation — conditioning transitions should be hysteresis-gated, not flickering.
7. No unacceptable server tick cost — total conditioning duration < 2ms/tick at normal entity density.
8. Reproducible results — two identical L0 runs must produce comparable metrics within noise bounds.

## L1 — MAT restricted coexistence acceptance criteria

Compare every L0 metric against L1. Flag if:
- Navigation writes increase by >10% over L0.
- Attribute modifier leakage observed (modifiers not removed on entity unload).
- Conditioning transitions deviate significantly from L0 (AI oscillation indicator).
- Passive animal conditioning rate differs from L0 (MoveControlMixin interference signal).
- Server tick cost increases by >20% over L0.

## L2a — Hostile AI
Compare L1 baseline against L2a (hostile sit + melee jump enabled).
Flag if UTD conditioning transitions for hostile mobs change relative to L1.

## L2b — Targeting
Compare L1 baseline against L2b (line_of_sight_rework enabled).
Flag if interpretation lookup count increases relative to L1 (broader target acquisition).

## L2c — Movement control (MoveControlMixin isolation)
Compare L0 against L1 with ALL configurable features disabled.
Any navigation-write delta is attributable to MoveControlMixin.
If delta > 0: document as confirmed ungated residual risk.
If delta = 0: MoveControlMixin has no measurable navigation-write effect in this configuration.

## L2d — Passive animals
Compare L1 against L2d (chicken/sniffer/approach features enabled).
Flag if UTD passive-animal (cow/sheep/pig) conditioning rate changes relative to L1.

## L2e — Villager (RESERVED)
Not authorized for Phase 2.3. Requires separate analysis of VillageActuator interaction before proceeding.

---

## Measurement instructions (pre-run)

Before each run:
1. Run `/utdmobdiag reset` to zero all counters.
2. Record latch size at session start.
3. Run for a consistent observation period (minimum 10 minutes of server-side time).
4. Run `/utdmobdiag snapshot` and record all values.
5. Run `/utdmobdiag latency` and record timing.
6. Record final latch size.

After each run:
1. Compare snapshot values against L0 baseline.
2. Verify no attribute modifiers leaked on entity unload.
3. Record all anomalies.
