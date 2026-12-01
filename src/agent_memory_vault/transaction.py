"""Private, recoverable configuration installation (never deletes vault data)."""

from __future__ import annotations

import fcntl
import hashlib
import json
import os
import tempfile
from pathlib import Path
from uuid import uuid4


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def atomic_write(path: Path, content: bytes, mode: int = 0o600) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    descriptor, name = tempfile.mkstemp(prefix=f".{path.name}.", dir=path.parent)
    temporary = Path(name)
    try:
        with os.fdopen(descriptor, "wb") as handle:
            os.fchmod(handle.fileno(), mode)
            handle.write(content)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temporary, path)
        directory = os.open(path.parent, os.O_RDONLY | os.O_DIRECTORY)
        try:
            os.fsync(directory)
        finally:
            os.close(directory)
    finally:
        temporary.unlink(missing_ok=True)


def recover(journal: Path) -> None:
    if not journal.exists():
        return
    payload = json.loads(journal.read_text())
    if payload["status"] != "applying":
        return
    # Validate the complete set first: do not partially restore around a user edit.
    for item in payload["files"]:
        path = Path(item["path"])
        current = digest(path.read_bytes()) if path.exists() else None
        mode = path.stat().st_mode & 0o777 if path.exists() else None
        expected = {(item["before"], item["before_mode"]), (item["after"], item["after_mode"])}
        if path.is_symlink() or (current, mode) not in expected:
            raise RuntimeError(f"Installation recovery conflicts with a user edit: {path}")
    for item in payload["files"]:
        if item["backup"] and digest(Path(item["backup"]).read_bytes()) != item["before"]:
            raise RuntimeError("Installation backup was modified")
    for item in reversed(payload["files"]):
        path = Path(item["path"])
        if item["backup"]:
            content = Path(item["backup"]).read_bytes()
            if digest(content) != item["before"]:
                raise RuntimeError("Installation backup was modified")
            atomic_write(path, content, item["before_mode"])
        else:
            path.unlink(missing_ok=True)
    payload["status"] = "recovered"
    atomic_write(journal, (json.dumps(payload, indent=2) + "\n").encode())


def apply_files(files: dict[Path, tuple[bytes, int]], state: Path, initialize) -> dict:
    state.mkdir(parents=True, exist_ok=True, mode=0o700)
    state.chmod(0o700)
    journal = state / "installation.json"
    with (state / "installation.lock").open("a+b") as lock:
        os.chmod(lock.name, 0o600)
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError as exc:
            raise RuntimeError("Another installation is running") from exc
        recover(journal)
        batch = state / ("backups-" + uuid4().hex)
        batch.mkdir(mode=0o700)
        items = []
        for index, (path, (content, mode)) in enumerate(files.items()):
            if path.is_symlink():
                raise ValueError(f"Refusing symlink destination: {path}")
            before = path.read_bytes() if path.exists() else None
            before_mode = path.stat().st_mode & 0o777 if before is not None else None
            if before == content and before_mode == mode:
                continue
            backup = batch / str(index) if before is not None else None
            if backup:
                atomic_write(backup, before)
            items.append(
                {
                    "path": str(path),
                    "backup": str(backup) if backup else None,
                    "before": digest(before) if before is not None else None,
                    "before_mode": before_mode,
                    "after": digest(content),
                    "after_mode": mode,
                }
            )
        payload = {"status": "applying", "files": items}
        atomic_write(journal, (json.dumps(payload, indent=2) + "\n").encode())
        try:
            initialize()
            for item in items:
                path = Path(item["path"])
                current = digest(path.read_bytes()) if path.exists() else None
                if current != item["before"]:
                    raise RuntimeError(f"Installation destination changed: {path}")
                content, mode = files[path]
                atomic_write(path, content, mode)
            payload["status"] = "complete"
            atomic_write(journal, (json.dumps(payload, indent=2) + "\n").encode())
        except Exception:
            recover(journal)
            raise
        return {
            "status": "installed",
            "recovery_journal": str(journal),
            "changed_files": [item["path"] for item in items],
        }
