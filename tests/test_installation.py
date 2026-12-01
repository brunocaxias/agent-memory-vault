import json
import os
import shlex
from pathlib import Path

import pytest

from agent_memory_vault import transaction
from agent_memory_vault.config import Settings
from agent_memory_vault.installer import install_user_files
from agent_memory_vault.paths import xdg_data_home


@pytest.fixture
def isolated(tmp_path, monkeypatch):
    for key, suffix in [
        ("HOME", "home"),
        ("XDG_CONFIG_HOME", "config"),
        ("XDG_DATA_HOME", "data"),
        ("XDG_STATE_HOME", "state"),
        ("CODEX_HOME", "codex"),
    ]:
        monkeypatch.setenv(key, str(tmp_path / suffix))
    monkeypatch.setenv("GIT_CONFIG_COUNT", "2")
    monkeypatch.setenv("GIT_CONFIG_KEY_0", "user.name")
    monkeypatch.setenv("GIT_CONFIG_VALUE_0", "Synthetic Tester")
    monkeypatch.setenv("GIT_CONFIG_KEY_1", "user.email")
    monkeypatch.setenv("GIT_CONFIG_VALUE_1", "synthetic@example.invalid")
    binaries = tmp_path / "persistent bin"
    binaries.mkdir()
    for name in ["memory-worker", "memory-vault", "memory-context", "memory-hook"]:
        f = binaries / name
        f.write_text("#!/bin/sh\nexit 0\n")
        f.chmod(0o755)
    return Settings().resolved(), binaries


def test_dry_run_has_no_writes_and_missing_executable_fails(isolated, tmp_path):
    settings, binaries = isolated
    before = set(tmp_path.rglob("*"))
    result = install_user_files(settings, binaries, dry_run=True)
    assert result["status"] == "dry_run"
    assert set(tmp_path.rglob("*")) == before
    (binaries / "memory-worker").unlink()
    with pytest.raises(ValueError, match="executable"):
        install_user_files(settings, binaries)
    assert not settings.vault_root.exists()


def test_install_reinstall_custom_config_and_unmanaged_hooks(isolated, tmp_path):
    settings, binaries = isolated
    codex = Path(os.environ["CODEX_HOME"])
    codex.mkdir()
    (codex / "config.toml").write_text('model = "test"\n')
    (codex / "hooks.json").write_text(
        json.dumps(
            {
                "hooks": {
                    "SessionEnd": [
                        {
                            "hooks": [
                                {"type": "command", "command": "echo retained"},
                                {"type": "command", "command": "memory-hook session-end"},
                            ]
                        }
                    ]
                }
            }
        )
    )
    environment = Path(os.environ["XDG_CONFIG_HOME"]) / "agent-memory-vault/agent-memory-vault.env"
    environment.parent.mkdir(parents=True)
    environment.write_text("SYNTHETIC_EXISTING=value\n")
    environment.chmod(0o640)
    config = tmp_path / "custom config.toml"
    result = install_user_files(settings, binaries, config_path=config)
    assert result["status"] == "installed"
    assert (settings.vault_root / ".git").exists()
    hooks = json.loads((codex / "hooks.json").read_text())["hooks"]
    assert hooks["SessionEnd"][0]["hooks"][0]["command"] == "echo retained"
    args = shlex.split(hooks["SessionEnd"][-1]["hooks"][0]["command"])
    assert args == [str(binaries / "memory-hook"), "session-end", "--config", str(config)]
    schema = settings.vault_root / "00-system/memory-schema.md"
    schema.write_text("Existing owner customization\n")
    assert install_user_files(settings, binaries, config_path=config)["changed_files"] == []
    assert schema.read_text() == "Existing owner customization\n"
    assert environment.read_text() == "SYNTHETIC_EXISTING=value\n"
    assert environment.stat().st_mode & 0o777 == 0o640


@pytest.mark.parametrize("failure_after", range(4))
def test_failure_recovers_every_mutation_boundary(tmp_path, monkeypatch, failure_after):
    files = {tmp_path / str(i): (f"after-{i}".encode(), 0o600) for i in range(4)}
    original = next(iter(files))
    original.write_text("before")
    original.chmod(0o640)
    real = transaction.atomic_write
    count = 0

    def fail_once(path, content, mode=0o600):
        nonlocal count
        if path in files:
            count += 1
            if count == failure_after + 1:
                raise OSError("injected write failure")
        real(path, content, mode)

    monkeypatch.setattr(transaction, "atomic_write", fail_once)
    with pytest.raises(OSError, match="injected"):
        transaction.apply_files(files, tmp_path / "installer", lambda: None)
    assert original.read_text() == "before"
    assert original.stat().st_mode & 0o777 == 0o640
    assert all(not p.exists() for p in list(files)[1:])
    monkeypatch.setattr(transaction, "atomic_write", real)
    assert (
        transaction.apply_files(files, tmp_path / "installer", lambda: None)["status"]
        == "installed"
    )


def test_interrupted_recovery_refuses_user_changes(tmp_path):
    target = tmp_path / "config"
    target.write_text("user change")
    journal = tmp_path / "journal"
    journal.write_text(
        json.dumps(
            {
                "status": "applying",
                "files": [
                    {
                        "path": str(target),
                        "before": None,
                        "before_mode": None,
                        "after": transaction.digest(b"installed"),
                        "after_mode": 0o600,
                        "backup": None,
                    }
                ],
            }
        )
    )
    with pytest.raises(RuntimeError, match="user edit"):
        transaction.recover(journal)
    assert target.read_text() == "user change"


def test_empty_xdg_falls_back_and_relative_is_rejected(monkeypatch):
    monkeypatch.setenv("XDG_DATA_HOME", "")
    assert xdg_data_home() == Path.home() / ".local/share"
    monkeypatch.setenv("XDG_DATA_HOME", "relative")
    with pytest.raises(ValueError, match="absolute"):
        xdg_data_home()


def test_install_lock_conflict(tmp_path):
    import fcntl

    lock_path = tmp_path / "installation.lock"
    with lock_path.open("a+b") as handle:
        fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
        with pytest.raises(RuntimeError, match="Another installation"):
            transaction.apply_files({}, tmp_path, lambda: None)


def test_successful_interrupted_recovery_preserves_backup(tmp_path):
    target = tmp_path / "target"
    target.write_bytes(b"after")
    target.chmod(0o600)
    backup = tmp_path / "backup"
    backup.write_bytes(b"before")
    journal = tmp_path / "journal"
    journal.write_text(
        json.dumps(
            {
                "status": "applying",
                "files": [
                    {
                        "path": str(target),
                        "backup": str(backup),
                        "before": transaction.digest(b"before"),
                        "before_mode": 0o640,
                        "after": transaction.digest(b"after"),
                        "after_mode": 0o600,
                    }
                ],
            }
        )
    )
    transaction.recover(journal)
    assert target.read_bytes() == b"before"
    assert target.stat().st_mode & 0o777 == 0o640
    assert backup.read_bytes() == b"before"
    transaction.recover(journal)


def test_vault_initialization_failure_keeps_user_configuration_intact(tmp_path):
    target = tmp_path / "config"
    target.write_bytes(b"original")

    def fail():
        raise RuntimeError("synthetic git failure")

    with pytest.raises(RuntimeError, match="git failure"):
        transaction.apply_files({target: (b"new", 0o600)}, tmp_path / "state", fail)
    assert target.read_bytes() == b"original"
