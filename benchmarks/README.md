# Offline retrieval baseline v1

Reproduce with `memory-vault evaluate --output /tmp/memory-eval-new` (fresh output directory). Fixed reference date: 2026-12-01. Corpus: 40 synthetic records, 24 queries, 20 repetitions per query (480 runs). Development and held-out query labels are fixed before tuning; no ranking tuning is part of this baseline.

Committed artifacts contain the manifest/labels, all raw runs, summary/environment/configuration and a separate synthetic hook/capture demo. `revision` and tracked-diff hash identify the pre-commit run environment; the evaluator/corpus are versioned with this report. Latency varies by host/cache and is not a CI pass threshold. Corpus and raw records contain no personal memories.

## Actual findings

- No scope/lifecycle violations occurred in the baseline.
- On relevant queries, ranked precision@1 = 1.0; recall@1 = 0.5. Precision@3 = 0.667; recall@3 = 1.0, on both splits.
- All 80 empty/no-relevant query repetitions returned irrelevant project context. This is a real failure: the current project ranking bonus can admit records without a lexical match. No abstention or relevance advantage is claimed.
- Actual prompt-context selection re-sorts candidates by priority/date; inspect `selected` separately from `ranked` in raw runs. Ranked recall does not imply equally relevant emitted context.
- Local median full-context retrieval latency was approximately 30.4 ms; p95 approximately 32.1 ms. Ranking/context timings include rebuilding the index. These numbers are descriptive for this run only.

`estimate_tokens` uses characters/4. Counts include the emitted prompt-context envelope/manifest, not actual provider tokenization. SessionStart/handoff payloads are separately recorded in demo.json. No paid model requests, task-effectiveness evaluation, MCP startup test, or actual inference-cost measurement occurred.

## Next evaluation-backed improvement

A separate follow-up should require relevance evidence before admitting project records and preserve intended ranking through final selection. Re-run unchanged held-out labels and all scope/lifecycle tests. Do not silently replace this baseline with improved numbers.

## Correctness follow-up — relevance-fixed-2026-12-01

The original baseline above remains unchanged. `relevance-fixed-2026-12-01/` contains a second 480-run evaluation on the identical corpus hash, labels, reference date and repeat count. Empty/no-match false positives fell from 80/80 to 0/80. Scope/lifecycle violations remain zero. Relevant final selected-context precision is 1.0 on this synthetic set; ranked recall@3 remains 1.0. Selection follows the relevance-ranked prefix rather than sorting again by priority. All measured emitted prompt payloads fit the configured 450 estimated-token budget.

These are targeted correctness fixes, not general semantic-retrieval or coding-productivity claims. No labels or baseline files were replaced. Reproduce with the documented evaluate command at this code revision; compare corpus hashes before comparing results. Original baseline prose describing failures is historical; the latest implementation fixes them.

Unicode query regression coverage additionally checks accented and decomposed Portuguese against unaccented record text without matching unrelated ASCII fragments. Source hashes in the corrected summary identify the exact retrieval, selector and evaluator code measured.
