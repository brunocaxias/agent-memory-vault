# Memory Vault portfolio readiness — Project Brief

Date: 2026-11-30. Status: approved for implementation on 2026-12-01. This phase extends the existing product, not a new memory architecture. Read alongside the parent specifications and `04-decision-log.md`. Implementation was explicitly authorized on 2026-12-01.

## Problem and users

The existing Codex-first memory pipeline is implemented but assumes the owner's filesystem layout. A contributor cannot yet rely on clean-machine installation, installation recovery, CI or measured retrieval quality. Primary users: the existing owner, Linux developers evaluating the tool, and reviewers reproducing its claims.

## Goals

1. Preserve the owner's working installation while making new installations portable and explicit about capture eligibility.
2. Demonstrate installation, lifecycle boundaries, recovery and lexical retrieval using synthetic inputs in a disposable environment.
3. Ship automated checks and an honest reproducible evaluation, then prepare a reviewable versioned release.

## Non-goals

No new agents/clients for automatic capture, vector/embedding store, GUI, hosted service, provider replacement, automatic vault relocation, paid benchmark run or live configuration upgrade. Other clients retain existing read-only access. Windows/macOS support and a separate Benchmark Lab are deferred proposals, not promised outputs.

## Constraints and success

Reuse the confirmed Python 3.14/uv, Markdown/YAML, local SQLite FTS5, filesystem queue, Git, systemd and pinned read-only MCP architecture. Keep redaction, provenance, opt-outs, lifecycle filtering and budget boundaries. Never use the owner's real transcripts/vault/credentials in tests. Success means an isolated install can be repeated/recovered, all meaningful checks pass, a synthetic demo is reproducible, and evaluation artifacts explain actual results and limitations.

## Baseline evidence

Local HEAD `8aecfb58d274e7760f7758e0db50597065619bee`. GitHub `main` is one documentation commit ahead (`7140ba6eb46621b3805df7d5356543166bda3009`), adding AGENTS.md and changing README; code has not diverged in that comparison. Local untracked `graphify-out/` must be retained. Earlier in this work, 33 tests passed; no new test run is implied by this plan.

Inspection: `Settings` hard-codes the vault/project roots; static hook/service samples reference the checkout; installer already generates paths and makes some backups, but no complete-install recovery contract is tested. `install` initializes vault/Git before changing user files. `_backup` names have one-second precision. Generated hooks do not explicitly pass the selected custom config. These are review targets, not proven exploit claims.

## Assumptions and open questions

Linux first, no deadline promised, no paid calls during routine tests. Confirm portable vault/allowlist defaults, CI environment and installation distribution before dependent implementation. Provider model/pricing and host lifecycle support require explicit verification before live demonstration. Release license remains an owner decision following authorship/dependency review.
