# Phase 5 Live Experiment Protocol (Prospective, Not Executed)

**Protocol status:** `NOT_FROZEN / NOT_ACTIVATED` because the architecture mapping gate
failed before implementation.  
**Execution status:** no live cohort, baseline, mechanism verification, or confirmatory trial
was launched.  
**Decision:** **`BLOCKED`**.

This document is a prospective protocol specification for a future authorized Phase 5 run.
It was not frozen for execution and produced no live data. Any future unblocked run must
freeze a concrete version before confirmatory cohorts, preserve the gates below, and record
all deviations.

## 1. Preconditions for unblocking

A future run may start only after:

1. Explicit owner authorization for each required mechanism listed in
   `PHASE5_ARCHITECTURE_MAPPING.md` §5 (role-targeted actuator/relay path, Task D live
   observation/controller integration, consequential outcome mechanism, deployment/config).
2. A frozen implementation design that preserves the corrected Task D contracts and does not
   alter production UTD equations/coefficients/defaults/semantics without separate approval.
3. Build and deploy an authorized JAR to both server and client mod directories; record
   SHA-256 hashes and verify they match.
4. Backup `server.properties` and mod directories; record Minecraft/Fabric/mod/config
   snapshot and disable/review unrelated mods that could interfere.
5. Choose a fresh world (recommended; required unless a documented clean-world exemption is
   justified). The existing `world_rc_s3g_d1_corrected_20261219_r2` is contaminated by prior
   campaigns and must not be reused silently.
6. Freeze the Phase 5 protocol/config/model/source hashes before the confirmatory cohort.

## 2. Required live Task D instantiation

The live mechanism must validly instantiate all of the following through production
Java/Minecraft pathways, not Python substrate replacement, direct observation injection,
shared secret memory, or a scripted receiver shortcut:

- **Producer A0:** real entity/mob action contributes bounded substrate at source
  `SITE_hidden` (`(-1,0)` or `(1,0)`) with matched count/magnitude/timing.
- **Relay A1:** independent role observes the published substrate at `HUB(0,0)` under the
  corrected 10-D observation contract and decides `{NOOP, RELAY_0, RELAY_1}`.
- **Relay mechanism:** relay contribution is applied at `RELAY_SITE_0(10,0)` or
  `RELAY_SITE_1(12,0)` according to the action (or wrong-location rule in the matched
  control), with matched count/magnitude/timing.
- **Independent receiver A2:** separate entity/mob observes published substrate at
  `RELAY_DECIDER(11,0)` under the same contract and decides
  `{NOOP, CHOOSE_0, CHOOSE_1}`; independence at decision level must be verifiable.
- **Collective outcome:** a measurable joint/collective outcome depends on A0, A1 relay
  placement, substrate publication and A2 decision.

The primary manipulation is `D_RELAY_WRONG`: everything matches `B_SHARED` except the relay
contribution location is mirrored. Original confounded `C_WRONG` must not be reused.

## 3. Staged procedure (prospective)

1. **Environment/baseline stage:** verify clean world identity/seed, loaded chunks, no
   interfering processes/mods, deployed JAR/config hashes, protocol freeze, and clean
   baseline substrate/telemetry state.
2. **Mechanism verification stage:** demonstrate with live entities/chunks that producer and
   relay contributions land at the intended chunks with matched magnitude/timing, published
   substrate reaches the independent receiver only through production
   integration/publication/observation, and decisions change consequentially. Verify no
   hidden state/private memory/scripted shortcut is used. If this fails, stop rather than run
   confirmatory trials.
3. **Controlled causal trials:** run matched pairs/trials differing only in relay location
   (`B_SHARED` vs `D_RELAY_WRONG` at minimum; include isolated source/ablation/cleared/
   delayed/irrelevant controls as authorized and feasible). Record condition/trial IDs,
   seed/order, timestamps, raw telemetry, entity/chunk observations, actions, outcomes, and
   deviations.
4. **Replication/confirmatory cohort:** freeze protocol/config/model/source hashes first, then
   run the pre-registered replication/confirmatory cohort with balanced/randomized order and
   sufficient independent trials; do not adapt analysis thresholds after seeing held-out
   data.
5. **Task E boundary:** keep Task E separate; do not claim Task E geometry/long-range success
   from Task D or vice versa. Prior corrective Task E results remain headless-only.
6. **Separate decision-stage measurements:** record producer action, relay action/placement,
   receiver observation, receiver decision, joint/collective outcome and timing separately,
   so retrieval/presence is not conflated with decision utility.
7. **Analysis:** paired statistical/causal analysis with pre-registered primary contrast,
   effect sizes/CIs, handling of degenerate outcomes, telemetry integrity checks, and honest
   negative/null retention.

## 4. Stop conditions

Stop and report `BLOCKED` or `LIVE_VALIDATION_NEGATIVE`/`PARTIAL` as applicable if:

- architecture/mechanism gate fails or would require unauthorized production changes;
- deployed artifact/config/world identity fails verification;
- mechanism verification fails or requires direct injection/scripted receiver shortcuts;
- receiver/producer independence or relay-location matching cannot be verified;
- server/client exceptions, world contamination, or protocol deviations invalidate causal
  attribution;
- confirmatory evidence is absent or invalid rather than fabricate live claims.

## 5. Current outcome

Because §1 preconditions are not met and the required live mechanisms do not exist, this
protocol was not frozen or executed. No baseline, mechanism verification, controlled trial,
or confirmatory cohort occurred.
