# 0.2.0 release-candidate review

## Rights and dependency review

Owner selected MIT. All three pre-existing repository commits identify Bruno Caxias as author. Inspection found no copied-code attribution or vendored implementation in src/tests, no bundled personal documents/databases, and no existing third-party root license to replace. The application MIT notice covers this repository's own code, not separately installed dependencies or MCPVault.

`dependency-license-inventory.json` records installed distribution metadata for locked dependencies (runtime and development). Preserve their own license files in their distributions. Notably certifi declares MPL-2.0; it is not relicensed under MIT. No dependency source is vendored or modified here. MCPVault remains separately downloaded/pinned and must retain its upstream terms; no MCP package is bundled. This is a bounded repository/metadata review, not a legal opinion or supply-chain certification.

## Remaining publication boundary

Candidate version: 0.2.0. No GitHub release, registry publication, default-branch merge or live installation upgrade is performed automatically. Review the PR, recorded CI, synthetic demo and evaluation limitations first. Current baseline may expose irrelevant retrieval; report it honestly and plan a separate ranking improvement if needed.

Live classifier model/prices, actual MCP startup and real Codex lifecycle compatibility remain unverified in this phase. Remote backup remains optional and untested without a configured destination. No claims of inference savings or coding-success gains follow from the offline baseline.

History text scan: five matched blob/path pairs reviewed. Two classifier matches are false positives on an environment lookup expression; remaining matches are intentional synthetic tests. See `history-scan-summary.json`. No credential literal was identified; this does not certify arbitrary binary content or external dependencies.

## Historical first candidate delivery

Draft [PR #3](https://github.com/brunocaxias/agent-memory-vault/pull/3) contains the candidate. Push and pull-request Linux validation passed for implementation commit 41d5ccb; [PR run](https://github.com/brunocaxias/agent-memory-vault/actions/runs/46568465046). GitGuardian reported success independently. Local suite: 50 passed; Ruff passed; 0.2.0 wheel smoke passed. Host CLI inventory: codex-cli 0.172.0, without live hook execution.

## Current readiness follow-up

PR #3 merged after toolkit reviews/corrections; its final suite had 60 passing tests and post-merge main CI passed. The retrieval follow-up now passes 65 tests, fixes no-match abstention and rank preservation, handles Unicode query words, and enforces the entire prompt-context budget. The unchanged-corpus 480-run comparison has zero no-match false positives, zero scope/lifecycle violations and no measured budget violations. Original baseline artifacts are immutable. Publication/live integration and live upgrade remain separate gates.
