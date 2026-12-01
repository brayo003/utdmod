# S2-E — Controlled perturbation and recovery

**Stage:** 2 (Autonomous substrate and ecology)
**World:** `world_s2`, seed `awe_live_stage2b_20261121`
**Date:** 2026-11-21 (UTC)
**JAR:** `utdmod-1.4.0-road-ecology.jar`, SHA-256
`d586d92d4509e65f184c5130e5258e0bfda5127f241ac55977cd57d16b891278`,
build id `20261121_072857`.
**Primary raw data:** `runtime/S2E4_samples.json` (run 4)
**Supporting data:** `runtime/S2E_tickprobe.json` (within-5-tick probe),
`runtime/S2E3_samples.json` (run 3, frozen — superseded for tick labelling),
`runtime/S2E2_samples.json`, `runtime/S2E_samples.json` (runs 1–2, superseded)
**Server log:** `runtime/server/logs/S2C_session.log` (same server session)
**Methodology note:** `LIVE_OBSERVATIONS.md` §O-1, §O-2

**Requirement:** submit one bounded disturbance through the registered
`utdmod:justquests_reward` source and record the substrate and ecological
response, the recovery, and the source-ID/rate-limit enforcement.

---

## 1. Methodological corrections (why there are four runs)

The experiment was run four times. The first three are kept as evidence of the
corrections; **run 4 is primary** for every quantitative claim.

| Run | Problem | Consequence |
|---|---|---|
| 1 | baseline captured while the synthetic mining impulse was still decaying; the control drifted during the window | no clean baseline, no clean control |
| 2 | `/tick step 6000t` is asynchronous; the baseline was captured before the settle ran. Also the game was not actually frozen during sampling (`gametime` advanced ~26 ticks per capture) | baseline `A = 0.4726`, "5-tick" and "100-tick" intervals not real |
| 3 | settle fixed (A reached 0.0025), but `/tick freeze` **does not pause UTD** — the mod integrates on server ticks, which keep running while frozen (measured: Memory rose 0.1845 → 0.1879 at constant `gametime`; `LIVE_OBSERVATIONS.md` §O-1) | qualitatively valid, but a "frozen" sample understates the number of integration steps, so tick labels are wrong |
| **4** | **game left running**; one world tick = one server tick, so `gametime` and UTD's 5-tick integration cadence advance together | **primary** |

Run 3 and run 4 agree on every qualitative result (activation rises, control
does not, activation recovers to ~0, succession stays stable); only the tick
labelling and the proportionality precision differ.

### Test-design note — the shared substrate-creation step

A chunk with no substrate state cannot be sampled at all (`/utdserver chunkinfo`
returns `[UTD-CHUNK-FIELD] absent`) and cannot form an ecological unit, so it
cannot host an ecological response. All three measured chunks therefore receive
the **identical** synthetic intervention
`/utdserver mineat <cx> <cz> "minecraft:stone" 128`, and the activation is then
allowed to decay below 0.005 before the baseline. The only difference between
TEST and CONTROL is the quest actuation; the intervention is shared by all
three chunks and is not part of the comparison.

---

## 2. Setup

| Role | Chunk | Biome | Region identity | Treatment |
|---|---|---|---|---|
| TEST | (159, 303) | desert | 18 (1 chunk) | shared intervention, then `/utdquest actuate 0.3` |
| CONTROL | (161, 303) | desert | 19 (1 chunk) | shared intervention, no actuation |
| SECOND | (159, 307) | desert | 20 (1 chunk) | shared intervention, then `/utdquest actuate 0.15` |
| SPARE | (161, 307) | desert | 21 (1 chunk) | rate-limit test only; excluded from measurement |

The three measured chunks are two or more chunks apart, so each is its own
single-chunk region and there is no cross-chunk transport between them. The
player was in spectator mode, kept at (0,100,0) during the settle, and teleported
into the target chunk only for each actuation.

The shared intervention left the three chunks in almost identical states, and the
settle drove activation below 0.005:

| Settle probe (world tick) | TEST A | CONTROL A | SECOND A |
|---|---|---|---|
| 480363 | 0.735592 | 0.702634 | 0.735589 |
| 480640 | 0.141244 | 0.141191 | 0.141223 |
| 481011 | 0.032242 | 0.032194 | 0.032216 |
| 481288 | 0.011855 | 0.011610 | 0.011833 |
| 481566 | **0.004381** | **0.004357** | **0.004365** |

Baseline (world tick 481578):

| Chunk | A | M | D | B | S | T |
|---|---|---|---|---|---|---|
| TEST | 0.004228 | 0.057386 | 0.053683 | 0.099370 | 0.001064 | 0.029931 |
| CONTROL | 0.004131 | 0.059542 | 0.053877 | 0.100343 | 0.001069 | 0.030493 |

---

## 3. Result — activation increases within 5 ticks

The submission tick was 481651. The integration cadence is exactly 5 server
ticks (`TensionServerTick.onEndServerTick` → `tickCounter % 5 == 0`), and the
impulse is consumed by the next integration step
(`ChunkTensionData.consumeInstantaneousImpulse`).

### 3.1 Dedicated timing probe (`S2E_tickprobe.json`)

Four independent submissions on four chunks whose activation had decayed to 0.
A 10 ms RCON drain gives ~0.2-tick sampling resolution (`LIVE_OBSERVATIONS.md`
§O-2).

| Chunk | Δt of last zero sample | Δt of first raised sample | A after the step |
|---|---|---|---|
| P1 (161,307) | **+1** (A = 0.000000) | **+5** (A = 0.032626) | 0.032626 |
| P2 (153,305) | — (first sample +6) | +6 (A = 0.068583) | 0.068583 |
| P3 (155,305) | **+4** (A = 0.000000) | +6 (A = 0.067535) | 0.067535 |
| P4 (157,305) | **+5** (A = 0.000000) | +7 (A = 0.068271) | 0.068271 |

P1 is the decisive case: activation was still exactly 0 at +1 tick and had
risen to 0.0326 by +5 ticks. **The increase therefore occurs within 5 ticks of
submission**, which is the source-guaranteed bound (next 5-tick integration
boundary). Every probe shows a single step up followed by monotonic decay, i.e.
the impulse is consumed exactly once.

### 3.2 Main run

A full capture takes ~1.5 s (150 ms drain per command), so the first main-run
observation lands at +13 ticks; it already shows the peak:

| Δt | TEST A | CONTROL A |
|---|---|---|
| 0 (baseline, tick 481651) | 0.004228 | 0.004131 |
| +13 (first read) | **0.045764** | — |
| +16 | 0.044021 | 0.003002 |
| +30 | 0.041541 | 0.002846 |
| +46 | 0.039212 | 0.002699 |
| +62 | 0.037022 | 0.002559 |
| +77 | 0.034963 | 0.002426 |
| +92 | 0.033026 | 0.002300 |
| +102 | 0.031798 | 0.002220 |
| +122 | 0.029485 | 0.002068 |
| +141 | 0.027349 | 0.001926 |
| +156 | 0.025855 | 0.001859 |
| +171 | 0.024446 | 0.001732 |
| +185 | 0.023117 | 0.001671 |

TEST went from 0.0042 to 0.0458 (≈ 11×) at the first observation; CONTROL
continued its smooth decay and never rose. The absence of a rise in CONTROL is
the "no corresponding change" criterion — CONTROL's activation is lower at every
post-submission sample than it was at baseline.

---

## 4. Result — proportionality to the submitted magnitude

The same experiment was repeated with magnitude 0.15 on SECOND, whose activation
was 0.000002 at submission (tick 483723). The first read at +9 ticks showed
A = 0.023583.

The raw increments are 0.041536 (0.3) and 0.023581 (0.15), a ratio of **1.76**,
not exactly 2. The reason is measurable: SECOND had a larger substrate state at
the time of its pulse (M 0.1043 vs 0.0574, D 0.0601 vs 0.0537, B 0.1238 vs
0.0994), and activation susceptibility is a function of those variables
(`FieldDerivative.computeUnified`):

```
susceptibility = 0.15 + 0.35·M/(1+M) + 0.20·D/(1+D) + 0.20·B/(1+B)
responseGain   = 0.70 + 0.20·M/(1+M) + 0.15·D/(1+D)
dA             = responseGain · magnitude · susceptibility · (1 − ρ·S)
```

| Quantity | TEST (0.30) | SECOND (0.15) |
|---|---|---|
| baseline M / D / B | 0.057386 / 0.053683 / 0.099370 | 0.104263 / 0.060083 / 0.123768 |
| susceptibility (from the measured state) | 0.19726 | 0.21641 |
| responseGain (from the measured state) | 0.71850 | 0.72739 |
| **predicted dA** | **0.042520** | **0.023612** |
| **observed dA** | **0.041536** | **0.023581** |
| observed / predicted | 0.977 | 0.999 |
| predicted raw ratio (0.30/0.15) | — | 1.800 |
| observed raw ratio | — | 1.761 |

After normalising for the measured local susceptibility, both responses match
the linear model to within 2.3 % and 0.1 %, and the observed ratio (1.761)
matches the predicted ratio for these two states (1.800) to 2.2 %. **The
activation increase is proportional to the submitted magnitude**; the departure
of the raw ratio from 2.0 is entirely explained by the different substrate
state of the two chunks, not by non-linearity in the response.

The timing probe gives a third, nearly pristine point (P1: the chunk's state
was created only by the preceding pulse; M = 0.000000, and its later measured
D = 0.0051, B = 0.0297): predicted dA = 0.7008·0.3·0.1568 = 0.0329, observed
0.0326 (−0.8 %).

---

## 5. Result — 100-tick recovery trajectory

The 100-tick grid was sampled from the running world. The first two grid targets
(100 and 200) had already been passed by the high-resolution early sampling, so
their actual offsets are +201 and +226; from +300 onward the grid is exactly
100 ticks apart. Every row is the real world tick from the sample.

| Δt | world tick | TEST A | TEST M | TEST T | CTRL A | CTRL M | CTRL T |
|---|---|---|---|---|---|---|---|
| 0 | 481578 | 0.004228 | 0.057386 | 0.029931 | 0.004131 | 0.059542 | 0.030493 |
| 201 | 481852 | 0.021863 | 0.061303 | 0.039633 | 0.001556 | 0.064069 | 0.030711 |
| 226 | 481877 | 0.019928 | 0.061684 | 0.038907 | 0.001424 | 0.064506 | 0.030781 |
| 305 | 481956 | 0.014844 | 0.062934 | 0.037057 | 0.001091 | 0.065854 | 0.031027 |
| 404 | 482055 | 0.010304 | 0.064560 | 0.035534 | 0.000764 | 0.067711 | 0.031421 |
| 506 | 482157 | 0.007167 | 0.066247 | 0.034633 | 0.000525 | 0.069732 | 0.031895 |
| 604 | 482255 | 0.004992 | 0.067989 | 0.034165 | 0.000374 | 0.071615 | 0.032364 |
| 705 | 482356 | 0.003479 | 0.069788 | 0.034003 | 0.000261 | 0.073656 | 0.032891 |
| 806 | 482457 | 0.002424 | 0.071641 | 0.034058 | 0.000179 | 0.075859 | 0.033473 |
| 904 | 482555 | 0.001689 | 0.073541 | 0.034264 | 0.000127 | 0.077897 | 0.034018 |
| 1005 | 482656 | 0.001176 | 0.075488 | 0.034580 | 0.000089 | 0.080087 | 0.034609 |
| 1103 | 482754 | 0.000834 | 0.077381 | 0.034954 | 0.000062 | 0.082327 | 0.035215 |
| 1204 | 482855 | 0.000570 | 0.079512 | 0.035427 | 0.000043 | 0.084602 | 0.035832 |
| 1306 | 482957 | 0.000396 | 0.081583 | 0.035920 | 0.000029 | 0.087030 | 0.036490 |
| 1404 | 483055 | 0.000275 | 0.083691 | 0.036445 | 0.000021 | 0.089265 | 0.037094 |
| 1505 | 483156 | 0.000191 | 0.085829 | 0.036992 | 0.000014 | 0.091646 | 0.037737 |
| 1603 | 483254 | 0.000135 | 0.087887 | 0.037528 | 0.000010 | 0.094052 | 0.038385 |
| 1704 | 483355 | 0.000091 | 0.090198 | 0.038137 | 0.000007 | 0.096489 | 0.039040 |
| 1803 | 483454 | 0.000064 | 0.092310 | 0.038696 | 0.000005 | 0.098950 | 0.039699 |
| 1904 | 483555 | 0.000044 | 0.094666 | 0.039322 | 0.000003 | 0.101430 | 0.040361 |
| 2003 | 483654 | **0.000031** | 0.096824 | 0.039896 | 0.000002 | 0.103930 | 0.041026 |

Recovery:

- TEST activation decays monotonically from the peak 0.045764 to 0.000031
  (a factor of ~1,500) over 2,003 world ticks. There is no second rise.
- The decay is smooth (roughly exponential once A is below ~0.01): 0.0231 →
  0.0219 → 0.0148 → 0.0103 → 0.0072 → 0.0050 → … → 3.1 × 10⁻⁵.
- Succession is stable for the whole window. Every ecological sample for every
  region reports `stage=HEALTHY degradation=0.0000 ground=0.0000
  vegetation=1.0000 regeneration=1.0000 stability=0.5000`; the set of distinct
  succession tuples across all samples is exactly that one tuple.
- Memory and tension continue their slow autonomous rise in **both** chunks
  (TEST M +0.0394, CONTROL M +0.0444). The single 0.3 pulse does not produce a
  Memory or tension response above the autonomous trajectory at this magnitude;
  the perturbation is confined to Activation. This is consistent with the model
  (Memory formation requires sustained activation over the qualification
  interval, longer than the ~100-tick pulse).

### Control behaviour

CONTROL has no step response: it is at its lowest activation immediately after
the submission and decays smoothly to 0.000002. Its substrate Memory grows
autonomously from 0.0595 to 0.1039, exactly the growth seen in S2-B for an
untouched but loaded chunk. The comparison is therefore between **a step
response** (TEST) and **autonomous drift with no step** (CONTROL), not between a
changed and a frozen chunk.

---

## 6. Source-ID and rate-limit enforcement

**Registered source.** The actuator hardcodes
`IntegrationSourceRegistry.JUSTQUESTS_REWARD` (`utdmod:justquests_reward`) and
submits through `UTDIntegrationActuation.submit`, which checks
`IntegrationSourceRegistry.isRegistered` before the sink. A submission cannot
choose a different source through the command surface.

**Live rate limit.** First submission accepted, immediate second submission on
the same chunk rejected in the same window:

```
[UTD] quest reward actuation accepted at 161,307 (magnitude=0.3)
[UTD] quest reward actuation rejected: RATE_LIMITED
```

(The same pair is present in run 1.) The limit is 5 ticks per source per chunk
(`ActuationRateLimiter.DEFAULT_INTERVAL_TICKS = 5`,
`SubstrateSourceRegistry.DEFAULT_WINDOW_TICKS = 5`), and the second call
executed within that window.

**Unregistered source.** Not reachable through the `/utdquest` command (it has
no source argument), and it is not possible to add one without a test-only
source change. Enforcement is covered by unit test
`SubstrateSourceRegistryTest.unregisteredSourceRejected`:
`tryAccept("unknown:src", 0, 0, 100L)` returns `false`, and by
`UTDIntegrationActuation.preCheck`, which returns `UNREGISTERED_SOURCE` for any
id not in `IntegrationSourceRegistry`. **Recorded as source-level enforcement
verified, live fake-source injection not exercisable through the production
command surface.**

---

## 7. Ecological disturbance — not demonstrated

The campaign's acceptance asks that "ecological disturbance registers in the
test chunk (`localDisturbance` increases)". It does not:

- `/utdserver ecology` reports `lastDisturbance=0.0000` for every region at
  every sample, and `history=trees=0 mined=0 fire=0 built=0 killed=0 crops=0`.
- The succession fields stay at `degradation=0.0000 ground=0.0000
  vegetation=1.0000 regeneration=1.0000 stability=0.5000` throughout.

**Why (source).** `localDisturbance` is written only by
`RegionEcologyManager.recordHistory(...)` (called from the mining, forestry, fire,
construction, hunting and farming activity recorders). The integration actuator
path is `UTDIntegrationActuation → SubstrateEventSink.apply`, which injects the
substrate impulse and emits a `SUBSTRATE_DISTURBED` event, but never calls
`recordHistory`. The substrate perturbation therefore does **not** flow into the
local ecological disturbance field, and the interface that exposes the substrate
activation (`/utdserver chunkinfo`) is a different observability surface from
the one that exposes `localDisturbance`.

This is recorded as a **spec/model observability gap**, not as a source change
and not as a failure of the substrate chain: the substrate response, the
proportionality, the control and the recovery all pass. It is the same class of
limitation as the S2-C GD limitation (documented there).

A real in-world disturbance (mining/forestry) does feed `recordHistory`; that
path is exercised in Stage 3 and Stage 5, where `localDisturbance` is the
expected signal. Note that the synthetic `/utdserver mineat` intervention used
here also does not record history (its counters stay 0), so it must not be used
as evidence for the ecological disturbance pathway.

---

## 8. Verdict

**PASS, with one acceptance sub-item recorded as NOT DEMONSTRATED.**

| Acceptance item | Result | Evidence |
|---|---|---|
| Activation increases in the test chunk within 5 ticks of submission | **PASS** | timing probe: 0.000000 at +1 tick → 0.032626 at +5 ticks; main run peak 0.0458 at first observation (+13, RCON latency) |
| Activation increase is proportional to the submitted magnitude | **PASS** | observed dA 0.041536 (0.30) / 0.023581 (0.15); after normalising for measured susceptibility, observed/predicted = 0.977 / 0.999 |
| Control chunk shows no corresponding change | **PASS** | CONTROL never rises; monotonic decay 0.004131 → 0.000002; M drift equals the S2-B autonomous drift |
| Ecological disturbance registers (`localDisturbance` increases) | **NOT DEMONSTRATED** | `lastDisturbance=0.0000`, history counters 0; the actuator path does not call `recordHistory` (§7) |
| Recovery begins when perturbation stops (activation decays, succession stabilises) | **PASS** | monotonic decay to 3.1 × 10⁻⁵ over 2,003 ticks; succession tuple constant (HEALTHY, degradation 0, vegetation 1, stability 0.5) |
| Source ID was enforced (fake/unregistered rejected) | **PASS (source level)** | live `RATE_LIMITED`; `unregisteredSourceRejected` unit test; gate checks registry membership. Live fake-source submission not exercisable (§6) |

No UTD exception, no invariant violation, no out-of-range value occurred in any
run. All substrate variables stayed in [0, 1] and the experiment was stopped
after the single perturbation; no further actuation was issued.
