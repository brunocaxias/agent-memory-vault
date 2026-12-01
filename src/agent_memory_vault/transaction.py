"""Private, recoverable configuration installation (never deletes vault data)."""

from __future__ import annotations

import base64
import fcntl
import hashlib
import json
import os
import tempfile
from pathlib import Path
from uuid import uuid4


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def metadata(path: Path) -> dict | None:
    if not path.exists():
        return None
    stat = path.stat()
    return {
        "mode": stat.st_mode & 0o7777,
        "uid": stat.st_uid,
        "gid": stat.st_gid,
        "xattrs": {
            name: base64.b64encode(os.getxattr(path, name)).decode() for name in os.listxattr(path)
        },
    }


def atomic_write(path: Path, content: bytes, mode: int = 0o600, *, attrs=None) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    attrs = attrs if attrs is not None else metadata(path)
    descriptor, name = tempfile.mkstemp(prefix=f".{path.name}.", dir=path.parent)
    temporary = Path(name)
    try:
        with os.fdopen(descriptor, "wb") as handle:
            if attrs:
                os.fchown(handle.fileno(), attrs["uid"], attrs["gid"])
            os.fchmod(handle.fileno(), mode)
            if attrs:
                for key, encoded in attrs["xattrs"].items():
                    value = base64.b64decode(encoded)
                    if key not in os.listxattr(temporary) or os.getxattr(temporary, key) != value:
                        os.setxattr(temporary, key, value)
                # ACL restoration must not silently change requested mode.
                if temporary.stat().st_mode & 0o7777 != mode:
                    raise ValueError(f"Requested mode conflicts with existing ACL: {path}")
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
    # Validate all contents, metadata and backups before restoring anything.
    for item in payload["files"]:
        path = Path(item["path"])
        current = digest(path.read_bytes()) if path.exists() else None
        attrs = metadata(path)
        if "before_metadata" in item:
            expected = [
                (item["before"], item["before_metadata"]),
                (item["after"], item["after_metadata"]),
            ]
            valid = (current, attrs) in expected
        else:  # Recover journals created before metadata snapshots were added.
            mode = attrs["mode"] if attrs else None
            valid = (current, mode) in {
                (item["before"], item["before_mode"]),
                (item["after"], item["after_mode"]),
            }
        if path.is_symlink() or not valid:
            raise RuntimeError(f"Installation recovery conflicts with a user edit: {path}")
        if item["backup"] and digest(Path(item["backup"]).read_bytes()) != item["before"]:
            raise RuntimeError("Installation backup was modified")
    for item in reversed(payload["files"]):
        path = Path(item["path"])
        if item["backup"]:
            kwargs = {"attrs": item["before_metadata"]} if item.get("before_metadata") else {}
            atomic_write(path, Path(item["backup"]).read_bytes(), item["before_mode"], **kwargs)
        else:
            path.unlink(missing_ok=True)
    payload["status"] = "recovered"
    atomic_write(journal, (json.dumps(payload, indent=2) + "\n").encode())


def apply_files(files, state: Path, initialize, *, planner=None) -> dict:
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
        if planner is not None:
            files, initialize = planner()
        batch = state / ("backups-" + uuid4().hex)
        batch.mkdir(mode=0o700)
        items = []
        for index, (path, (content, mode)) in enumerate(files.items()):
            if path.is_symlink():
                raise ValueError(f"Refusing symlink destination: {path}")
            before = path.read_bytes() if path.exists() else None
            before_metadata = metadata(path)
            if before_metadata and (
                before_metadata["uid"] != os.geteuid()
                or before_metadata["gid"] not in {os.getegid(), *os.getgroups()}
            ):
                raise ValueError(f"Cannot preserve destination ownership: {path}")
            before_mode = before_metadata["mode"] if before_metadata else None
            if before == content and before_mode == mode:
                continue
            backup = batch / str(index) if before is not None else None
            if backup:
                atomic_write(backup, before)
            if before_metadata:
                after_metadata = {**before_metadata, "mode": mode}
            else:
                # Record actual inherited ownership/xattrs without replacing the target.
                path.parent.mkdir(parents=True, exist_ok=True)
                descriptor, name = tempfile.mkstemp(dir=path.parent)
                os.close(descriptor)
                temporary = Path(name)
                try:
                    temporary.chmod(mode)
                    after_metadata = metadata(temporary)
                finally:
                    temporary.unlink()
            items.append(
                {
                    "path": str(path),
                    "backup": str(backup) if backup else None,
                    "before": digest(before) if before is not None else None,
                    "before_mode": before_mode,
                    "after": digest(content),
                    "after_mode": mode,
                    "before_metadata": before_metadata,
                    "after_metadata": after_metadata,
                }
            )
        payload = {"status": "applying", "files": items}
        atomic_write(journal, (json.dumps(payload, indent=2) + "\n").encode())
        try:
            initialize()
            for item in items:
                path = Path(item["path"])
                current = digest(path.read_bytes()) if path.exists() else None
                if current != item["before"] or metadata(path) != item["before_metadata"]:
                    raise RuntimeError(f"Installation destination changed: {path}")
                content, mode = files[path]
                # New files use normal inherited metadata; existing files preserve their snapshot.
                kwargs = {"attrs": item["before_metadata"]} if item["before_metadata"] else {}
                atomic_write(path, content, mode, **kwargs)
            payload["status"] = "complete"
            atomic_write(journal, (json.dumps(payload, indent=2) + "\n").encode())
        except Exception:
            recover(journal)
            raise
        return {
            "status": "installed",
            "recovery_journal": str(journal),
            "changed_files": [item["path"] for item in items],
            "backups": {item["path"]: item["backup"] for item in items if item["backup"]},
        }
