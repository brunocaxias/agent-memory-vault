# Memory Vault portfolio readiness — Implementation Plan

Status: approved for implementation on 2026-12-01. Parent product docs remain authoritative except for explicitly approved phase amendments. Existing Issues: [#1 portability/CI](https://github.com/brunocaxias/agent-memory-vault/issues/1), [#2 evaluation](https://github.com/brunocaxias/agent-memory-vault/issues/2).

## Milestones and task breakdown

### M1 — Reviewable portable installation change (Issue #1)

- [x] TASK-001 Establish an isolated baseline at the intended GitHub revision, preserve original checkout/untracked graph, read remote AGENTS.md, record tests/Ruff results and reconcile specification/default differences. Acceptance: canonical source revision and no lost user changes. No fast-forward has occurred during planning.
- [x] TASK-002 Implement approved path/config/eligibility defaults with legacy override preservation. Map PR-FR-001/002 to tests for fresh and existing-user settings. Depends on TASK-001 and path-policy confirmation.
- [x] TASK-003 Preflight installation and preserve recoverable state across partial failures. Review backup naming collisions and all mutation boundaries, including vault initialization. Acceptance: PR-AC-001/002/003. Depends on TASK-002.
- [x] TASK-004 Validate generated hook/systemd commands and custom config propagation; update static templates. Verify wheel assets and stable executable paths without service activation. Acceptance: PR-AC-004 and installed-wheel smoke evidence. Depends on TASK-003.
- [x] TASK-005 Add proposed Linux GitHub Actions checks using locked dependencies, pytest, Ruff and isolated install/recovery smoke tests. Read back a real CI result. Acceptance: PR-AC-005. Depends on TASK-004 and CI confirmation.
- [x] TASK-006 Update README, runbook, parent requirements/decision log and compatibility table to match implemented behavior. Record exact tested host version and distinguish mocked versus real integrations. Prepare focused PR for Issue #1. Depends on TASK-005. Do not close the Issue merely because a PR exists.

### M2 — Synthetic demo and measured baseline (Issue #2)

- [x] TASK-007 Add a fully synthetic offline demo with canonical provenance, hook recall and mocked queued capture. Include scope/lifecycle/secret rejection and recoverable failure cases. Acceptance: PR-AC-006. Depends on TASK-006.
- [x] TASK-008 Define versioned relevance corpus, query labels, fixed reference date, metrics and reproducible commands before tuning. Include Portuguese/accented and no-relevant queries. Depends on TASK-007.
- [x] TASK-009 Run deterministic retrieval/context evaluation and save raw results, environment, repeated latency and full context estimates, including index rebuilding. Acceptance: PR-AC-007. No success-rate or token-saving claims from these measurements alone. Depends on TASK-008.
- [x] TASK-010 Draft optional paid task-effectiveness protocol for no memory/full context/selective retrieval. Leave model, live run count and spend cap pending owner confirmation. Acceptance: PR-AC-008; paid runs are not necessary to complete the offline baseline. Depends on TASK-009.

### M3 — Publication readiness

- [x] TASK-011 Review application history/assets/licenses/dependency notices and only synthetic demo artifacts; resolve root license ownership with the owner. Prepare version/changelog/install guidance, limitations and measured evidence. Existing repository is public; do not imply that archiving or a visibility change removes sensitive history. Depends on TASK-009; live protocol results only if separately approved/run.
- [x] TASK-012 Review release candidate with the owner and update portfolio/Obsidian progress. Publication remains a separate explicit authorization gate. Acceptance: clean-environment install/demo and verified CI, reviewed limitations/rights, versioned evidence; live integrations explicitly marked pending where untested. Depends on TASK-011.

## Validation and risks

For each implementation task, run focused meaningful tests then required full pytest/Ruff checks. Run install/recovery scenarios only with temporary roots; snapshot and compare untouched paths. Never run the installer against the owner's live HOME or activate services. Guard against broad default capture, backup overwrites, broken commands from ephemeral environments and partial config mutation. No blanket coverage threshold substitutes for these cases.

## Plane Tracking

- Plan approval: Approved, 2026-12-01
- Project: Pending; local Plane endpoint did not respond and no token file was available. No service was started and no duplicate project was created.
- Local project: `/mnt/Dump/Coding/Projects/agent-memory-vault`
- Local docs: `docs/portfolio-readiness/`
- Existing GitHub Issues remain the public work references; Plane mapping is pending approval and available connection.

| Plan task | Plane item | Status |
| --- | --- | --- |
| TASK-001 | Pending | Complete; local/GitHub evidence |
| TASK-002 | Pending | Complete; local/GitHub evidence |
| TASK-003 | Pending | Complete; local/GitHub evidence |
| TASK-004 | Pending | Complete; local/GitHub evidence |
| TASK-005 | Pending | Complete; local/GitHub evidence |
| TASK-006 | Pending | Complete; local/GitHub evidence |
| TASK-007 | Pending | Complete; local/GitHub evidence |
| TASK-008 | Pending | Complete; local/GitHub evidence |
| TASK-009 | Pending | Complete; local/GitHub evidence |
| TASK-010 | Pending | Complete; local/GitHub evidence |
| TASK-011 | Pending | Complete; local/GitHub evidence |
| TASK-012 | Pending | Candidate reviewed; publication gated |

## 2026-12-01 implementation checkpoint

Isolated worktree: `/mnt/Dump/Coding/Projects/agent-memory-vault-readiness`, branch `feat/portfolio-readiness`, baseline `7140ba6`. Portable configuration defaults, explicit missing-config errors and regression tests implemented. Current validation: 36 tests pass; Ruff passes. TASK-002 remains open until examples and remaining path edge cases are aligned. Recovery, CI, demo, evaluation, rights review and release remain unimplemented. Plane tracking remains pending.

## 2026-12-01 verified implementation checkpoint

TASK-002/003/004: portable configuration, opt-out precedence, locked private journal, failure/interruption recovery, no-write preview and explicit generated config references implemented. TASK-007/008/009: standalone synthetic demo and dated 40-record/24-query/20-repeat baseline completed. TASK-010: live experiment protocol is documented only. TASK-011: MIT, version 0.2.0 candidate, changelog, history text scan and dependency-license inventory prepared.

Validation: 50 tests pass; Ruff passes; built-wheel install/reinstall/preview/validation/demo passes outside source checkout. No owner configuration, service or vault was modified. Evaluation: zero scope/lifecycle failures; 80/80 empty/no-match runs falsely returned context. Preserve this baseline; ranking improvement remains follow-up.

TASK-005/006 completed: draft PR #3 is open and both push/PR GitHub validation runs passed for implementation commit 41d5ccb. GitGuardian also reported success. TASK-012 awaits candidate review/publication decision; no release, default-branch merge or live upgrade is authorized by these checks.

## Candidate delivered for owner review

- PR: https://github.com/brunocaxias/agent-memory-vault/pull/3 (draft; not merged).
- Successful CI: https://github.com/brunocaxias/agent-memory-vault/actions/runs/46568465046
- Implementation commit: `41d5ccb53d1c97f773c511398a4cc94fe3881de5`.
- TASK-001 through TASK-011: completed for the approved offline readiness scope. TASK-012: implementation candidate delivered; owner review and separately authorized publication remain pending.
- Installed host CLI observed: codex-cli 0.172.0. This is inventory only; no live lifecycle/MCP/provider compatibility claim is made.
- Plane remains unavailable/unconfigured; no tracking objects were invented or duplicated.
- Next: review PR #3; authorize merge/release separately, or request candidate changes. Ranking abstention is a documented follow-up, not a silently applied optimization.

## Owner-authorized merge gate — 2026-12-01

Owner authorized independent toolkit review, correction/validation and merge without another approval prompt. Three initial reviews plus one final premium review completed; all findings corrected. Final local validation: 60 tests, Ruff, diff checks, wheel smoke and actual POSIX ACL preservation/recovery. Exact-head remote CI remains mandatory before merge. Release/live upgrade remain deferred. Review audit: `docs/10-pr-review.md`.

## Retrieval fixes and offline readiness — 2026-12-01

The owner requested completion of the remaining fixes after PR #3 merged. Query relevance is now required; prompt selection retains ranking and budgets the full emitted payload. Five new regression tests plus the strengthened evaluator assertion pass in the 65-test suite. The identical 40-record/24-query/20-repeat comparison shows zero no-match false positives (previously 80), zero scope/lifecycle violations, selection matching rank, and no measured prompt-budget violations. The historical baseline remains byte-for-byte unchanged.

Offline implementation tasks are complete. Remaining gates are release publication and live installation/integration checks, not unfinished code in this readiness scope; neither occurs implicitly. Plane tracking remains unavailable.

Accented/decomposed Portuguese query tokens now use NFC-normalized Unicode words rather than ASCII fragments; regression tests distinguish whole-word relevance from accidental fragment matches. No new runtime dependency or model is introduced.
