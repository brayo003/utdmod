# S3-B Instrumentation Compliance Correction — Corrective Requirement A

## Genuinely non-blocking durable telemetry

Scope: `check.txt` §4. Package: `analysis/AWE_LIVE_VALIDATION/S3B_INSTRUMENTATION_COMPLIANCE_CORRECTION/`.
This is an additive correction report; the earlier package
(`S3B_INSTRUMENTATION_IMPLEMENTATION/`) is not modified or overwritten.

---

## 1. Defect being corrected

The previous design document described durable persistence as a "synchronous single-line flush" on
the caller thread and argued that this satisfied the "no blocking disk writes on the server tick
thread" requirement. The review (§2.A of `check.txt`) correctly rejected that argument: the fact
that synchronous writing pre-existed the instrumentation does not exempt the new telemetry from the
requirement. That was a direct specification violation.

## 2. What was changed

Durable persistence in `com.utdmod.replay.SemanticTelemetry` was converted from synchronous
caller-thread writes to a **dedicated daemon writer thread** fed by a **bounded non-blocking queue**.

Exact source file modified: `src/main/java/com/utdmod/replay/SemanticTelemetry.java`.

| Element | Value / behaviour | Source |
|---|---|---|
| Queue type | `ArrayBlockingQueue<PersistEntry>` | `SemanticTelemetry.java` L91-92 |
| Queue capacity (finite, documented) | `PERSIST_QUEUE_CAPACITY = 16_384` | L65 |
| Submit operation | single non-blocking `persistQueue.offer(entry)` | L355 |
| Overflow handling | `persistDropped++`; `firstDroppedSeq`/`lastDroppedSeq` recorded | L357-363 |
| Ordering / gap detection | monotonic `persist_seq` stamped into each written record | L353-354, L397-403 |
| Writer thread | daemon `semantic-telemetry-writer`; the only code that touches the file | L390-394, L410-468 |
| Shutdown bound | `PERSIST_DRAIN_TIMEOUT_MILLIS = 5_000`; `join(bound)` then reconcile | L68, L301-333 |
| Final durable accounting | `EVENT_PERSIST_ACCOUNTING` record (see §4) | L553-583 |
| Writer-failure visibility | `persistIoFailures()` counter + `writer_failed` field | L134, L581 |
| Test seam | `setPersistRootOverride(Path)` (tests only; production never calls it) | L74-82 |

The submission path (`maybePersist`, L345-364) serialises the record (CPU only) and performs one
`offer`. It does not call `Files.*`, does not flush, does not `put`/`take`, and does not join any
thread. Directory creation, file open, the header/provenance records and all flushing happen only on
the writer thread (`persistLoop`, L410-439).

## 3. Requirement-by-requirement compliance (§4 properties 1–10)

| # | §4 property | How it is met | Evidence |
|---|---|---|---|
| 1 | Tick thread never performs disk I/O, flush, wait for writer lock, or block on capacity | `maybePersist` = serialise + `offer`; no `Files.`/`flush`/`put`/`take`/`join` in the path | `S3BNonBlockingPersistTest.submissionDoesNotPerformDiskIoOnTheCallerThread`, `noDiskIoOrBlockingQueueOpIsReachableFromTheSubmissionPath` |
| 2 | Event submission from the server thread is bounded and non-blocking | single `offer` on a fixed-capacity queue | L355; same tests |
| 3 | Queue capacity finite and documented | `PERSIST_QUEUE_CAPACITY = 16_384`, published in the accounting record | L65, L578; overflow test |
| 4 | Overflow observable via counters + durable final accounting | `persistDropped()`, `first/last_dropped_seq`, `accountingLine` | L553-583; `saturationDoesNotBlockProducerAndOverflowIsCounted` |
| 5 | Sequence numbers make ordering/missing records detectable | contiguous monotonic `persist_seq` | L397-403; `acceptedEventOrderingIsPreservedAcrossCleanShutdown` |
| 6 | Writer preserves order for accepted records | single writer drains FIFO in submission order | L471-488; ordering test |
| 7 | Shutdown stops accepting, drains within a documented bound, closes, reports unpersisted | `flushAndClosePersist` + `persistUnpersisted()` | L301-333; ordering test |
| 8 | Writer failure visible, never silent | `persistIoFailures()`, `writer_failed`, `unpersisted` | L581, L465; `writerFailureIsVisibleAndRecordsAreAccountedNotLost` |
| 9 | No unbounded in-memory accumulation | bounded in-memory buffer (`MAX_RECORDS`) + bounded persist queue | L58, L65 |
| 10 | Existing event semantics/ordering unchanged | only the durability sink changed; `record()` semantics identical | full suite unchanged (see test reconciliation) |

### 3.1 Source-inspection demonstration (not merely a description)

`maybePersist` body (L345-364) contains, and only contains: a `UTDConfig` guard, `ensurePersistWriter()`,
an acceptance guard, `++persistSeq`, `withPersistSeq(toJsonLine(frozen), seq)`, and
`persistQueue.offer(entry)` with a dropped-count fallback. There is **no** `Files.`, `.flush(`,
`.take(`, `.put(` or `.join(` in that method. `ensurePersistWriter` (L371-395) does no `Files.`
operation and starts a daemon thread (`new Thread(...)`, `setDaemon(true)`). These facts are asserted
mechanically by `S3BNonBlockingPersistTest.noDiskIoOrBlockingQueueOpIsReachableFromTheSubmissionPath`,
which reads the production source and inspects the two method bodies.

## 4. Durable final accounting record

At clean or forced shutdown the writer emits a `semantic_telemetry_accounting` record (L553-583):

```json
{"event":"semantic_telemetry_accounting","schema_version":1,"session_id":"<id>",
 "accepted":<n>,"written":<w>,"dropped":<d>,"unpersisted":<n-w>,"io_failures":<f>,
 "queue_capacity":16384,"first_dropped_seq":<k|null>,"last_dropped_seq":<m|null>,
 "writer_failed":<bool>}
```

`flushAndClosePersist` additionally always recomputes `persistUnpersisted = persistAccepted -
persistWritten` at the session boundary (L328-331), so a writer that failed to open, or a drain that
exceeded the bound, can never silently lose accepted records.

## 5. Executable tests (direct production-path)

`src/test/java/com/utdmod/replay/S3BNonBlockingPersistTest.java` — 5 tests, all PASS:

| Test | Proves |
|---|---|
| `submissionDoesNotPerformDiskIoOnTheCallerThread` | with a stalled writer, 200 submissions return while `persistWritten` is unchanged and `persistQueueDepth()==200` — the submission thread did not perform the write |
| `saturationDoesNotBlockProducerAndOverflowIsCounted` | filling `capacity + 250` counts exactly 250 drops, keeps the queue bounded, and returns well under 10 s — saturation never blocks |
| `acceptedEventOrderingIsPreservedAcrossCleanShutdown` | 500 accepted records are all durable, `persist_seq` is contiguous, durable order == submission order, and the accounting record is self-consistent |
| `writerFailureIsVisibleAndRecordsAreAccountedNotLost` | a forced open failure increments `persistIoFailures`, writes nothing, and every accepted record is accounted in `persistUnpersisted` |
| `noDiskIoOrBlockingQueueOpIsReachableFromTheSubmissionPath` | source inspection of `maybePersist`/`ensurePersistWriter` (the §3.1 demonstration) |

Supporting: `src/test/java/com/utdmod/replay/S3BInstrumentationQueueOverflowTest.java` — 2 tests,
proving the bounded in-memory buffer drops oldest and increments `droppedCount()`.

## 6. Smoke-fixture confirmation

The headless fixture (`simulation_lab/reference/java/com/utdmod/ecology/S3BTelemetrySmokeFixture.java`)
opens a real durable session. Its run log (`logs/S3B_SMOKE_FIXTURE_RUN.log`) reports
`S3B_SMOKE accepted_records=24`, `durable_lines=27`, `persist_io_failures=0`; the produced
`S3B_TELEMETRY_SMOKE_TEST.jsonl` ends with a `semantic_telemetry_accounting` record showing
`accepted=24, written=24, dropped=0, unpersisted=0, io_failures=0, queue_capacity=16384`.

## 7. Remaining limitations

- The queue capacity is **fixed** (16_384) rather than runtime-configurable. §4 property 3 permits
  "configurable **or** explicitly fixed and documented"; this implementation takes the documented-fixed
  option.
- The writer thread is a single daemon; throughput is one ordered stream. This is intentional
  (ordering guarantee, property 6) and is not a correctness limitation.
- Non-blocking behaviour is demonstrated at unit/fixture scope. No live Minecraft server was launched
  under this task (forbidden), so no live-server timing measurement is claimed.

## 8. Verdict

Requirement A is **satisfied and demonstrated** by source inspection and executable tests: the server
tick thread performs no disk I/O, never blocks on capacity, cannot accumulate without bound, and any
overflow or writer failure is explicitly counted and durably accounted for.
