from __future__ import annotations

import json
import os
import shlex
import shutil
import subprocess
from datetime import UTC, datetime
from pathlib import Path
from uuid import uuid4

from .config import Settings
from .paths import codex_home, xdg_config_home

MCP_SERVER_NAME = "agent_memory_vault"
MCPVAULT_PACKAGE = "@bitbonsai/mcpvault@0.12.4"
MCP_READ_ONLY_TOOLS = (
    "read_note",
    "read_multiple_notes",
    "search_notes",
    "get_frontmatter",
    "get_notes_info",
    "get_vault_stats",
    "list_directory",
    "list_all_tags",
    "wiki_link",
)


def _backup(path: Path) -> Path | None:
    if not path.exists():
        return None
    stamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
    destination = path.with_name(f"{path.name}.bak.{stamp}.{uuid4().hex}")
    shutil.copy2(path, destination)
    return destination


def _set_toml_value(text: str, section: str, key: str, value: str) -> str:
    lines = text.splitlines()
    header = f"[{section}]"
    start = next((index for index, line in enumerate(lines) if line.strip() == header), None)
    if start is None:
        if lines and lines[-1].strip():
            lines.append("")
        lines.extend([header, f"{key} = {value}"])
        return "\n".join(lines) + "\n"

    end = next(
        (index for index in range(start + 1, len(lines)) if lines[index].strip().startswith("[")),
        len(lines),
    )
    for index in range(start + 1, end):
        stripped = lines[index].strip()
        if stripped.startswith(f"{key} ") or stripped.startswith(f"{key}="):
            indentation = lines[index][: len(lines[index]) - len(lines[index].lstrip())]
            lines[index] = f"{indentation}{key} = {value}"
            return "\n".join(lines) + "\n"
    lines.insert(end, f"{key} = {value}")
    return "\n".join(lines) + "\n"


def _disable_native_memories(text: str) -> str:
    updated = _set_toml_value(text, "features", "memories", "false")
    updated = _set_toml_value(updated, "memories", "generate_memories", "false")
    return _set_toml_value(updated, "memories", "use_memories", "false")


def _configure_mcpvault(text: str, vault_root: Path) -> str:
    section = f"mcp_servers.{MCP_SERVER_NAME}"
    values = {
        "command": json.dumps("npx"),
        "args": json.dumps(["-y", MCPVAULT_PACKAGE, str(vault_root)]),
        "enabled": "true",
        "required": "false",
        "startup_timeout_sec": "30",
        "tool_timeout_sec": "60",
        "enabled_tools": json.dumps(list(MCP_READ_ONLY_TOOLS)),
        "default_tools_approval_mode": json.dumps("auto"),
    }
    updated = text
    for key, value in values.items():
        updated = _set_toml_value(updated, section, key, value)
    return updated


def _write_codex_config(config_path: Path, original: str, updated: str) -> Path | None:
    if updated == original:
        return None
    backup = _backup(config_path)
    config_path.parent.mkdir(parents=True, exist_ok=True)
    temporary = config_path.with_suffix(".tmp")
    temporary.write_text(updated, encoding="utf-8")
    os.replace(temporary, config_path)
    return backup


def disable_native_memories(config_path: Path) -> Path | None:
    text = config_path.read_text(encoding="utf-8") if config_path.exists() else ""
    return _write_codex_config(config_path, text, _disable_native_memories(text))


def install_mcpvault(config_path: Path, vault_root: Path) -> Path | None:
    text = config_path.read_text(encoding="utf-8") if config_path.exists() else ""
    return _write_codex_config(config_path, text, _configure_mcpvault(text, vault_root))


def configure_codex(config_path: Path, vault_root: Path) -> Path | None:
    text = config_path.read_text(encoding="utf-8") if config_path.exists() else ""
    updated = _disable_native_memories(text)
    updated = _configure_mcpvault(updated, vault_root)
    return _write_codex_config(config_path, text, updated)


def install_hooks(hooks_path: Path, executable_directory: Path) -> Path | None:
    if hooks_path.exists():
        payload = json.loads(hooks_path.read_text(encoding="utf-8"))
    else:
        payload = {
            "description": "Global user hooks, including persistent Obsidian memory.",
            "hooks": {},
        }
    hooks = payload.setdefault("hooks", {})
    start_command = f"{executable_directory / 'memory-context'} --hook"
    end_command = f"{executable_directory / 'memory-hook'} session-end"
    compact_command = f"{executable_directory / 'memory-hook'} pre-compact"
    prompt_command = f"{executable_directory / 'memory-hook'} user-prompt-submit"
    managed = {
        "SessionStart": {
            "matcher": "startup|resume|clear|compact",
            "hooks": [
                {
                    "type": "command",
                    "command": start_command,
                    "statusMessage": "Loading persistent Obsidian memory",
                    "additionalContextLimit": 1200,
                }
            ],
        },
        "SessionEnd": {
            "hooks": [
                {
                    "type": "command",
                    "command": end_command,
                    "timeout": 3,
                }
            ],
        },
        "PreCompact": {
            "matcher": "manual|auto",
            "hooks": [
                {
                    "type": "command",
                    "command": compact_command,
                    "timeout": 3,
                }
            ],
        },
        "UserPromptSubmit": {
            "hooks": [
                {
                    "type": "command",
                    "command": prompt_command,
                    "statusMessage": "Retrieving relevant persistent memory",
                    "additionalContextLimit": 600,
                }
            ],
        },
    }
    changed = False
    for event, definition in managed.items():
        existing = hooks.setdefault(event, [])
        filtered = [
            group
            for group in existing
            if not any(
                "memory-context" in handler.get("command", "")
                or "memory-hook" in handler.get("command", "")
                for handler in group.get("hooks", [])
            )
        ]
        filtered.append(definition)
        if filtered != existing:
            hooks[event] = filtered
            changed = True
    if not changed and hooks_path.exists():
        return None
    backup = _backup(hooks_path)
    hooks_path.parent.mkdir(parents=True, exist_ok=True)
    temporary = hooks_path.with_suffix(".tmp")
    temporary.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    os.replace(temporary, hooks_path)
    return backup


def render_config(settings: Settings) -> str:
    def quoted(path: Path) -> str:
        return json.dumps(str(path))

    def path_list(paths: list[Path]) -> str:
        return "[" + ", ".join(quoted(path) for path in paths) + "]"

    backup = "[" + ", ".join(json.dumps(part) for part in settings.backup_command) + "]"
    return (
        f"vault_root = {quoted(settings.vault_root)}\n"
        f"state_root = {quoted(settings.state_root)}\n"
        f"allowed_project_roots = {path_list(settings.allowed_project_roots)}\n"
        f"allowed_non_project_roots = {path_list(settings.allowed_non_project_roots)}\n"
        f"denied_roots = {path_list(settings.denied_roots)}\n\n"
        f"global_token_budget = {settings.global_token_budget}\n"
        f"project_token_budget = {settings.project_token_budget}\n"
        f"handoff_token_budget = {settings.handoff_token_budget}\n"
        f"prompt_token_budget = {settings.prompt_token_budget}\n"
        f"max_context_files = {settings.max_context_files}\n\n"
        f"max_prompt_context_files = {settings.max_prompt_context_files}\n"
        f"handoff_ttl_days = {settings.handoff_ttl_days}\n\n"
        f"classifier_model = {json.dumps(settings.classifier_model)}\n"
        f"classifier_base_url = {json.dumps(settings.classifier_base_url)}\n"
        f"classifier_api_key_env = {json.dumps(settings.classifier_api_key_env)}\n"
        f"classifier_max_tokens = {settings.classifier_max_tokens}\n"
        f"monthly_budget_usd = {settings.monthly_budget_usd}\n"
        f"input_cost_per_million = {settings.input_cost_per_million}\n"
        f"output_cost_per_million = {settings.output_cost_per_million}\n\n"
        f"worker_poll_seconds = {settings.worker_poll_seconds}\n"
        f"max_attempts = {settings.max_attempts}\n"
        f"backup_command = {backup}\n"
    )


def install_app_config(config_path: Path, settings: Settings) -> Path | None:
    rendered = render_config(settings)
    if config_path.exists() and config_path.read_text(encoding="utf-8") == rendered:
        return None
    backup = _backup(config_path)
    config_path.parent.mkdir(parents=True, exist_ok=True)
    temporary = config_path.with_suffix(".tmp")
    temporary.write_text(rendered, encoding="utf-8")
    os.replace(temporary, config_path)
    return backup


def _systemd_word(value: str) -> str:
    # systemd has its own quoting, dollar expansion and percent specifiers.
    return json.dumps(value.replace("%", "%%").replace("$", "$$"))


def _prepare_installation(
    settings: Settings,
    executable_directory: Path,
    *,
    config_path: Path | None = None,
) -> dict[str, object]:
    from .gitops import initialize_vault_repository
    from .seed import initialize_vault

    settings = settings.resolved()
    config_dir = xdg_config_home() / "agent-memory-vault"
    app_config = (config_path or config_dir / "config.toml").expanduser().absolute()
    environment = config_dir / "agent-memory-vault.env"
    codex_config = codex_home() / "config.toml"
    hooks_path = codex_home() / "hooks.json"
    unit_dir = xdg_config_home() / "systemd/user"
    unit_path = unit_dir / "agent-memory-vault.service"
    curator_unit_path = unit_dir / "agent-memory-vault-curator.service"
    curator_timer_path = unit_dir / "agent-memory-vault-curator.timer"

    for name in ("memory-worker", "memory-vault", "memory-context", "memory-hook"):
        executable = executable_directory / name
        if not executable.is_file() or not os.access(executable, os.X_OK):
            raise ValueError(f"Missing installed executable: {executable}")
    if not shutil.which("git"):
        raise ValueError("Git is required")
    if not shutil.which("npx"):
        raise ValueError("Node.js/npx is required for the enabled MCP adapter")
    existing = codex_config.read_text() if codex_config.exists() else ""
    import tomllib

    tomllib.loads(existing)
    configured = _configure_mcpvault(_disable_native_memories(existing), settings.vault_root)
    tomllib.loads(configured)
    payload = json.loads(hooks_path.read_text()) if hooks_path.exists() else {"hooks": {}}
    hooks = payload.setdefault("hooks", {})
    for event, command, matcher in (
        ("SessionStart", ["memory-context", "--hook"], "startup|resume|clear|compact"),
        ("SessionEnd", ["memory-hook", "session-end"], None),
        ("PreCompact", ["memory-hook", "pre-compact"], "manual|auto"),
        ("UserPromptSubmit", ["memory-hook", "user-prompt-submit"], None),
    ):
        arguments = [
            str(executable_directory / command[0]),
            *command[1:],
            "--config",
            str(app_config),
        ]
        handler = {"type": "command", "command": shlex.join(arguments)}
        if event in {"SessionEnd", "PreCompact"}:
            handler["timeout"] = 3
        else:
            handler["additionalContextLimit"] = 1200 if event == "SessionStart" else 600
        group = {"hooks": [handler]}
        if matcher:
            group["matcher"] = matcher
        retained = []
        for old in hooks.get(event, []):
            handlers = []
            for entry in old.get("hooks", []):
                parts = shlex.split(entry.get("command", ""))
                if not parts or Path(parts[0]).name not in {"memory-hook", "memory-context"}:
                    handlers.append(entry)
            if handlers:
                retained.append({**old, "hooks": handlers})
        hooks[event] = [*retained, group]

    def unit(executable: str, arguments: list[str], kind: str) -> bytes:
        command = " ".join(
            _systemd_word(arg)
            for arg in [
                str(executable_directory / executable),
                *arguments,
                "--config",
                str(app_config),
            ]
        )
        text = (
            "[Unit]\nDescription=Agent Memory Vault\n\n[Service]\n"
            f"Type={kind}\nExecStart={command}\n"
            f"EnvironmentFile=-{json.dumps(str(environment).replace(chr(37), chr(37) * 2))}\n"
            "NoNewPrivileges=true\nPrivateTmp=true\n"
        )
        if kind == "simple":
            text += "Restart=on-failure\nRestartSec=15\n\n[Install]\nWantedBy=default.target\n"
        return text.encode()

    destinations = [
        app_config,
        codex_config,
        hooks_path,
        unit_path,
        curator_unit_path,
        curator_timer_path,
        environment,
    ]
    if len(set(path.resolve() for path in destinations)) != len(destinations):
        raise ValueError("Installation destinations overlap")
    files = {
        app_config: (render_config(settings).encode(), 0o600),
        codex_config: (
            configured.encode(),
            codex_config.stat().st_mode & 0o777 if codex_config.exists() else 0o600,
        ),
        hooks_path: ((json.dumps(payload, indent=2) + "\n").encode(), 0o600),
        unit_path: (unit("memory-worker", ["--watch"], "simple"), 0o644),
        curator_unit_path: (unit("memory-vault", ["curate", "--write-report"], "oneshot"), 0o644),
        curator_timer_path: (
            b"[Unit]\nDescription=Daily memory curator\n\n[Timer]\n"
            b"OnCalendar=daily\nPersistent=true\nRandomizedDelaySec=15m\n\n"
            b"[Install]\nWantedBy=timers.target\n",
            0o644,
        ),
    }
    # Existing user-selected permission bits are part of the preserved metadata.
    # Defaults apply only to newly created destinations.
    for path, (content, default_mode) in files.items():
        mode = path.stat().st_mode & 0o7777 if path.exists() else default_mode
        files[path] = (content, mode)
    if not environment.exists():
        files[environment] = (b"# Keep private; do not commit.\nDEEPSEEK_API_KEY=\n", 0o600)
    if len(files) != len(set(path.resolve() for path in files)):
        raise ValueError("Installation destinations overlap")
    for path in [*files, environment, settings.vault_root, settings.state_root]:
        if any(part.is_symlink() for part in [path, *path.parents]):
            raise ValueError(f"Symlink installation destination: {path}")
        parent = path.parent
        while not parent.exists():
            parent = parent.parent
        if not parent.is_dir() or not os.access(parent, os.W_OK | os.X_OK):
            raise ValueError(f"Destination is not writable: {path}")
    for directory in [settings.state_root, root_path()]:
        if directory == settings.vault_root or directory.is_relative_to(settings.vault_root):
            raise ValueError("Runtime state and application must be outside the vault")
    if settings.vault_root.is_relative_to(root_path()):
        raise ValueError("Vault must be outside the application")
    if any(path.is_relative_to(settings.vault_root) for path in files):
        raise ValueError("User configuration must be outside the vault")
    if (
        settings.vault_root.exists()
        and any(settings.vault_root.iterdir())
        and not (settings.vault_root / "00-system/memory-schema.md").is_file()
    ):
        raise ValueError("Refusing to initialize a nonempty unrecognized vault")
    git_prefix = ["git"]
    needs_initial_commit = True
    if (settings.vault_root / ".git").exists():
        git_prefix += ["-C", str(settings.vault_root)]
        probe = subprocess.run([*git_prefix, "rev-parse", "--verify", "HEAD"], capture_output=True)
        needs_initial_commit = probe.returncode != 0
    if needs_initial_commit:
        for key in ("user.name", "user.email"):
            identity = subprocess.run([*git_prefix, "config", "--get", key], capture_output=True)
            if identity.returncode or not identity.stdout.strip():
                raise ValueError(f"Configure Git {key} before installation")
    result = {
        "app_config": str(app_config),
        "environment": str(environment),
        "hooks": str(hooks_path),
        "systemd_unit": str(unit_path),
        "curator_systemd_unit": str(curator_unit_path),
        "curator_systemd_timer": str(curator_timer_path),
        "app_config_backup": "",
        "codex_config_backup": "",
        "hooks_backup": "",
        "mcp_server": MCP_SERVER_NAME,
        "mcp_package": MCPVAULT_PACKAGE,
        "mcp_enabled_tools": list(MCP_READ_ONLY_TOOLS),
    }

    def initialize():
        if not (settings.vault_root / "00-system/memory-schema.md").exists():
            initialize_vault(settings)
        initialize_vault_repository(settings.vault_root)

    return result, files, initialize


def install_user_files(settings, executable_directory, *, config_path=None, dry_run=False):
    from .transaction import apply_files

    if dry_run:
        result, files, _ = _prepare_installation(
            settings, executable_directory, config_path=config_path
        )
        return {
            **result,
            "status": "dry_run",
            "recovery_journal": "",
            "planned_files": [str(path) for path in files],
        }
    result = {}

    def planner():
        planned, files, initialize = _prepare_installation(
            settings, executable_directory, config_path=config_path
        )
        result.update(planned)
        return files, initialize

    # A user-wide journal/lock is independent of configurable runtime state.
    transaction = apply_files(
        None, Path.home() / ".local/state/agent-memory-vault-installer", None, planner=planner
    )
    backups = transaction["backups"]
    result["app_config_backup"] = backups.get(result["app_config"], "")
    result["codex_config_backup"] = backups.get(str(codex_home() / "config.toml"), "")
    result["hooks_backup"] = backups.get(result["hooks"], "")
    return {**result, **transaction}


def root_path() -> Path:
    return Path(__file__).resolve().parents[2]
