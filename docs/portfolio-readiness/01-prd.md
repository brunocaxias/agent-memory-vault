# Memory Vault portfolio readiness — PRD

Status: approved for implementation on 2026-12-01. Phase requirements use `PR-FR`, `PR-NFR` and `PR-AC` identifiers to avoid renumbering the parent PRD.

## User journeys

New contributor: read prerequisites, select permitted project roots, install into a disposable user environment, inspect generated configuration, run synthetic hooks and reproduce the demo. Existing owner: preserve explicit paths/configuration and compare proposed changes before any separate live rollout. Reviewer: run tests and evaluation without personal data or provider credentials.

## Functional requirements

- PR-FR-001: Resolve portable defaults and existing config/environment overrides consistently across CLI, hooks and worker. Existing explicit vault/state paths must remain unchanged.
- PR-FR-002: Make allowed capture roots explicit. Proposed default: no project/non-project roots; do not silently opt the home directory into capture.
- PR-FR-003: Preserve unrelated Codex configuration/hooks and existing environment secrets; repeated equivalent installation must not accumulate managed hook duplicates.
- PR-FR-004: Preflight configuration, paths and executable prerequisites before user-config mutation. Define recovery for partial installation, including which newly created artifacts may safely remain.
- PR-FR-005: Generate hooks/services using stable executable/config references; test custom config paths and whitespace in paths. Installation must not activate services automatically.
- PR-FR-006: Run tests, Ruff and isolated installation smoke checks in CI without real providers, vaults or transcripts.
- PR-FR-007: Provide synthetic source-cited recall and mocked capture demonstrations including expiry, supersession, project isolation, opt-out, secret rejection and a recoverable failure.
- PR-FR-008: Evaluate retrieval separately from model task effectiveness; publish versioned inputs, expected relevance, commands, configuration, raw results and failures.
- PR-FR-009: Prepare release documentation/rights checks and link evidence to claims. A release is a separate reviewed action; no visibility changes are needed for the existing public repository.

## Non-functional requirements

- PR-NFR-001: Development and CI must never modify the owner's installed memory service, Codex configuration or canonical vault.
- PR-NFR-002: Preserve Markdown as canonical and keep SQLite/projections rebuildable offline.
- PR-NFR-003: Label character-based token estimates explicitly; provider token/cost measurements are distinct and optional until live runs are approved.
- PR-NFR-004: Do not lower the supported Python version, add dependencies or expand supported operating systems without confirmed technical choices.

## Acceptance criteria and edge cases

- PR-AC-001: Fresh and existing-user install fixtures honor explicit HOME/XDG/config overrides and demonstrate no writes outside the sandbox.
- PR-AC-002: Reinstall preserves unmanaged config, hooks and existing secret-file permissions/content; managed output is idempotent.
- PR-AC-003: Inject a failure after each mutation boundary; prove originals can be restored, no backups are overwritten by a same-second retry, canonical notes are untouched and retry is safe. Recovery need not delete a newly created empty vault automatically.
- PR-AC-004: Generated commands work with the chosen installed environment, whitespace paths and non-default app config; static examples contain no owner paths. Missing executables fail before persistent user-config changes.
- PR-AC-005: Relevant unit/regression/smoke checks pass and the first remote CI run is inspected before calling CI verified.
- PR-AC-006: Synthetic demo gives expected source IDs and lifecycle/scope exclusions; malformed input/provider failure produces no partial canonical write.
- PR-AC-007: Fixed-corpus evaluation records precision/recall at k, actual selected file count, context estimates and retrieval latency with a pinned clock/date and repeated runs. Include empty/no-relevant query, stale/superseded records, other-project matches, Portuguese/accented queries and rebuild cost.
- PR-AC-008: Publish task-effectiveness/token/cost claims only after equal task/model/budget conditions have actually run. No-memory is a task-effectiveness control, not a relevance-ranked retrieval algorithm.

## Out of scope

New semantic retrieval, multi-writer ingestion, live deployment, broad canonical schema changes and clinical/financial data demonstrations.
