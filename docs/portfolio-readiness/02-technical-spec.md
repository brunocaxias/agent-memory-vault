# Memory Vault portfolio readiness — Technical Spec

Status: approved for implementation on 2026-12-01. Parent confirmed architecture remains in force. New choices below are unresolved until the owner confirms them; this file does not silently supersede historical defaults.

## Architecture and existing stack

| Area | Choice | Status |
| --- | --- | --- |
| Runtime/tooling | Python >=3.14, uv/uv.lock, pytest, Ruff | Existing |
| Canonical data | Markdown/YAML, source references, local Git | Existing |
| Retrieval | Python stdlib SQLite FTS5; rebuildable index | Existing |
| Background processing | Filesystem queue; Linux user systemd | Existing |
| Classification | Configurable existing HTTP adapter; mocked in tests | Existing; live model/pricing not revalidated |
| Ad-hoc access | Pinned MCPVault STDIO and read-only tool allowlist | Existing; no package upgrade proposed |
| CI | GitHub Actions, Linux runner, Python 3.14, locked uv environment | Confirmed |
| New-install paths | XDG data vault; explicit project allowlists; preserve configured legacy paths | Confirmed |

## Decision drivers and candidate approaches

| Area | A — compatible portable defaults (recommended) | B — explicit-path-only install |
| --- | --- | --- |
| New vault | `$XDG_DATA_HOME/agent-memory-vault/vault`, fallback under user `.local/share` | Require a vault path before initial install |
| Capture roots | Empty until explicitly configured | Empty until explicitly configured |
| Existing owner | Preserve all explicit existing paths | Preserve all explicit existing paths |
| Tradeoff | Easier first install, a documented default location | Stronger explicit setup, more onboarding steps |

Keep Linux first because systemd is an existing runtime integration. Cross-platform expansion is a separate scope decision. Do not replace Python/Markdown/SQLite to solve installation problems. CI is proposed on GitHub because this is a GitHub portfolio deliverable; a local-only pipeline is the alternative, with weaker remotely visible evidence. Action/runner/tool versions must be verified and pinned during implementation; no particular current release is asserted here.

## Components and mutation boundaries

- `paths.py`/`config.py`: centralize defaults and validate path/override precedence. Test missing, empty and relative environment values deliberately; document precedence. Existing explicit config wins over new fallback defaults.
- `cli.py`/`installer.py`: preflight before vault/config writes; distinguish previewable planned changes, backups, application, verification and recovery. Use the existing CLI surface where feasible; do not promise a new rollback/preview flag without designing it. Record only non-sensitive recovery metadata. Never automatically remove canonical data.
- Hook/service rendering: ensure app config selection survives child processes and service execution. Quote according to each consumer, not a single generic shell escaping rule. Validate executable lifetime under the selected installation method.
- Packaging/assets: inspect the built wheel for required schema/templates currently stored at repository root; a source-checkout test alone does not prove installed-package completeness.
- Tests/CI: temporary HOME/XDG/Codex/vault/state paths; mocked HTTP; no systemd activation. Include wheel-installed smoke coverage and SQLite FTS5 capability check. Node/npx/MCP startup belongs to an explicitly isolated optional integration check, not a hidden dependency of Python unit tests.

## Evaluation design

Keep the evaluator local to this repository initially. Fix synthetic corpus IDs, relevance labels, reference date, config, code revision, query set and repeat count. Score lexical recall precision/recall@k and final selected-context relevance separately. Include global core preferences and handoff context in final payload accounting; never report only the ranked candidate list as the hook output.

`estimate_tokens` currently uses approximately four characters per token; label those estimates. Provider-reported usage is required for actual inference token/cost claims. Current retrieval rebuilds the FTS index on ranking: include that time and report corpus size; separate indexing from query timing rather than assuming cached search performance. Scope/lifecycle exclusion failures block a release regardless of average relevance scores.

For optional task effectiveness: compare no memory, full eligible context and selective context with identical tasks, pinned model/settings, tools and budgets; isolate repetitions and record intervention/rework/failures. Do not tune relevance labels on held-out results or claim a win from mocked model calls. Statistical power and live run count depend on the owner's budget; the deterministic evaluation can ship without them.

## Conflicts and open questions

Parent FR-028 fixes the owner's vault path; proposed new-install defaults would supersede it only after confirmation while preserving legacy explicit configuration. Parent context ceilings (1500/3000 and 12 files) differ from current defaults (400/800, 4 files; handoff 400; prompt 450/3 files). Document the distinction between ceilings and defaults; do not increase current values as part of portability.

Confirm CI approach and installation method: source-checkout plus persistent venv is the minimum compatible baseline; wheel-in-venv validation is required, but choosing a global installer/distribution channel is deferred. No new external service, database, API or authentication mechanism is required.


## Approved decisions — 2026-12-01

Owner confirmed Linux-first XDG new-vault defaults, explicit allowlists, Linux GitHub Actions, offline evaluation and MIT after rights review. Existing configured paths remain unchanged. Persistent source venv is supported; wheel-in-venv is validated. Paid experiments remain protocol-only.
