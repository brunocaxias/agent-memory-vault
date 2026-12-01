# Memory Vault portfolio readiness — Decision Log

## 2026-11-30 — Plan a compatibility-first readiness phase

### Confirmed context

The owner requested next-step planning, continuing the portfolio work and keeping the Obsidian progress note updated. Existing product technical decisions are documented in the parent specification; preserving them does not reconfirm current provider availability, prices or host compatibility. This turn performs planning only.

### Proposed decisions awaiting owner confirmation

Retain the existing Python/uv/Markdown/SQLite stack; prioritize Linux installation portability and CI, then a synthetic evaluation. For new installs, prefer an XDG data vault and empty capture allowlists while preserving explicitly configured existing paths. Add Linux GitHub Actions checks. No live deployment or paid runs are included in plan approval unless separately requested.

### Alternatives considered

Require an explicit vault path at installation instead of a default. Expand operating-system support immediately. Add embeddings/multi-client capture before evaluating current retrieval. Keep checks local rather than running GitHub CI.

### Consequences

The recommended approach minimizes architecture changes and avoids migrating the owner's vault. Default-path and CI choices remain open until confirmed. Code improvements can be reviewed in a small installation/CI PR, followed by an independent demo/evaluation change. Keep historical parent decisions intact; append explicit amendments after confirmation rather than rewriting prior rationale.


## 2026-12-01 — Owner approved implementation

The proposed defaults, Linux GitHub Actions, existing stack and offline scope were approved. MIT was selected subject to rights review. Existing user paths are preserved. Implementation uses a locked private recovery journal and never deletes a canonical vault. Version 0.2.0 remains an unpublished candidate.

## 2026-12-01 — Complete retrieval correctness follow-up

Require query evidence before applying authority/scope bonuses, preserve ranked order under context limits, budget the full prompt payload and normalize Unicode query words. Retain the original corpus/labels/raw baseline and publish corrected raw measurements separately. No new stack, semantic index, provider or live integration was added.
