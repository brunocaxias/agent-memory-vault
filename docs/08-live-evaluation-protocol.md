# Deferred live task-effectiveness protocol

Status: protocol only; no live runs authorized or required for the offline baseline.

Use a fixed synthetic repository corpus: two bug fixes, two small features, two refactors, each with hidden acceptance tests. Compare no memory, complete eligible context and selective context. For each condition use five independently reset repetitions, identical task prompts, model/version, tool permissions, output caps and wall-clock limits. Counterbalance condition order and keep held-out tasks outside tuning.

Prespecify model identifier, temperature/seed support, per-run caps and total spend with the owner before execution. Abort the batch at its cap; record unfinished runs. No real transcripts, personal notes or paid API calls are permitted in the offline suite.

Log task/test success, source relevance, provider-reported input/output tokens and cost, classifier cost separately, latency, interventions and rework. Preserve failed and capped runs. Record context-overflow handling; full-context overflow is a failed condition, not silently truncated into the selective condition. Isolate working trees and memory state between repetitions.

Publish anonymized raw runs and uncertainty intervals; distinguish descriptive differences from statistically supported claims. Deterministic retrieval metrics and mocked calls do not establish coding-task gains. Live classifier compatibility, MCP startup and host lifecycle checks are separate integration evidence.
