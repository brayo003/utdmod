# Phase 6D telemetry report

`TaskDTelemetry` writes sequenced JSONL synchronously and calls `FileChannel.force(true)`. An exclusive file lock serializes appends. Startup scans the last complete event sequence; an incomplete trailing line is truncated before the next append. A failed write throws, leaves the event pending, retains an inspectable `failedRecords()` entry, and logs the failure. Failure is not reported as successful data collection.

The live coordinator emits trial initialization, entity spawn, contribution, publication, observation, decision, requested/executed action, objective state, outcome, interruption, cleanup, and operator events. Relevant records include experiment/trial/entity identity, server tick, published epoch/tick, 10-D observation, model ID/version, logits/probabilities, action, world position, and block states. Shutdown flushes and surfaces errors.

`TaskDTelemetryTest` passed restart sequence continuation, incomplete tail recovery, and pending-record failure recovery. No live telemetry sample exists because no Minecraft world/server was launched. There is no real server shutdown/restart or cross-process contention integration test.
