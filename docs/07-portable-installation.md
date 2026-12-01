# Portable installation and recovery

## Supported baseline

Linux, Python 3.14+, uv, Git, and a persistent virtual environment. systemd is needed only for activating the worker/curator. Node.js 20+ and npx are required by normal installation, which configures the existing pinned MCP adapter as enabled (non-required). Missing npx fails preflight; installing files does not execute npx. Routine checks never start services or download the MCP package.

```sh
git clone https://github.com/brunocaxias/agent-memory-vault.git
cd agent-memory-vault
uv sync --locked --extra dev
uv run memory-vault install --dry-run
uv run memory-vault install
```

Keep the checkout and its `.venv` at their installed paths. Generated commands reference that persistent environment. Reinstall deliberately after relocating it. Installation does not start/enable services or contact a provider.

## Configuration

New vault: `$XDG_DATA_HOME/agent-memory-vault/vault`, falling back to `~/.local/share/agent-memory-vault/vault`. State/config use their corresponding XDG directories. Empty XDG values fall back; relative XDG directory values are rejected. Explicit vault/state paths remain respected. Configuration path precedence is `--config`, `AGENT_MEMORY_VAULT_CONFIG`, then the XDG config path. An explicitly selected missing file is an error. Supply an existing TOML config for custom settings.

Both capture allowlists default empty. Set `allowed_project_roots` explicitly, and retain Codex trust and project opt-out checks. Deny roots and project opt-outs win even over a non-project allowlist. No automatic user-home capture or existing-vault relocation occurs.

The generated hooks and services explicitly pass the selected config path. Existing unrelated Codex settings/hooks and environment secret files are preserved. Source-tree hook/service samples are placeholders, not installation-ready files.

## Recovery and dry run

`install --dry-run` preflights and returns planned destinations; it does not create a vault, config, journal or Git repository. On real installation, the private journal is under `~/.local/state/agent-memory-vault-installer/installation.json` (a canonical user-wide location independent of runtime state overrides); private uniquely named backups are beside it. Backups can contain sensitive configuration: do not commit, upload or share this directory.

Only one installation transaction runs per user at a time, including across different runtime state roots. Planning and interrupted recovery happen under the same lock. Supported ownership, permission bits and extended attributes are preserved; unsupported ownership/ACL combinations fail safely rather than silently changing metadata. Failed configuration installation restores original contents/permissions and removes newly created installer configuration files. Interrupted transactions recover on the next install. Recovery refuses changed user files or modified backups rather than overwriting them. Inspect the journal and resolve the indicated conflict privately before retrying.

Newly initialized vault directories/Git history may remain after failure and are never automatically deleted. Existing vault notes, projections and schema customizations are not rewritten by reinstallation. No service activation is rolled back because the installer never activates a service.

## Validation

```sh
uv run pytest
uv run ruff check .
uv build --wheel
uv run python scripts/wheel_smoke.py
memory-vault demo --output /tmp/memory-demo-new
memory-vault evaluate --output /tmp/memory-evaluation-new
```

Output directories must not already exist. Demo/evaluation use synthetic records and no real provider credentials. The wheel smoke uses a temporary HOME/XDG/Codex layout and installs locked runtime dependencies. Remote CI must pass before treating the release candidate as verified.

The systemd command serializer escapes dollars for ExecStart; EnvironmentFile paths preserve literal dollars and escape only systemd specifiers. See [systemd command expansion](https://www.freedesktop.org/software/systemd/man/260/systemd.service.html) and [environment file directives](https://www.freedesktop.org/software/systemd/man/latest/systemd.exec).

## Classifier price assumptions reviewed 2026-12-01

New configurations use conservative peak/cache-miss Flash rates of $0.30 per million input tokens and $1.20 per million output tokens, with the existing $5 estimated monthly cap unchanged. The configured `deepseek-v4-flash` alias remains accepted but is served/billed as the current Flash model. Off-peak/cache discounts can make actual bills lower. Existing explicit rate overrides are preserved and must be reviewed by the operator; this is estimated accounting, not a provider-side hard spending limit. Verify rates before activation as they can change. Source: [DeepSeek official pricing](https://api-docs.deepseek.com/quick_start/pricing/).
