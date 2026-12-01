"""Build/install a wheel in an isolated persistent-layout environment and exercise CLI."""

import json
import os
import subprocess
import tempfile
from pathlib import Path


def run(args, **kwargs):
    return subprocess.run(args, check=True, text=True, capture_output=True, **kwargs).stdout


root = Path(__file__).resolve().parents[1]
wheel = root / "dist/agent_memory_vault-0.2.0-py3-none-any.whl"
with tempfile.TemporaryDirectory(prefix="memory-wheel-") as temporary:
    sandbox = Path(temporary)
    venv = sandbox / "persistent venv"
    run(["uv", "venv", "--python", "3.14", str(venv)])
    requirements = sandbox / "requirements.txt"
    requirements.write_text(
        run(["uv", "export", "--frozen", "--no-dev", "--no-emit-project"], cwd=root)
    )
    python = venv / "bin/python"
    run(["uv", "pip", "install", "--python", str(python), "-r", str(requirements)])
    run(["uv", "pip", "install", "--python", str(python), "--no-deps", str(wheel)])
    env = {
        key: value
        for key, value in os.environ.items()
        if key not in {"PYTHONPATH", "AGENT_MEMORY_VAULT_CONFIG", "AGENT_MEMORY_VAULT_STATE"}
    }
    for key in ["HOME", "CODEX_HOME", "XDG_CONFIG_HOME", "XDG_STATE_HOME", "XDG_DATA_HOME"]:
        env[key] = str(sandbox / key.lower())
    env.update(
        {
            "GIT_CONFIG_COUNT": "2",
            "GIT_CONFIG_KEY_0": "user.name",
            "GIT_CONFIG_VALUE_0": "Synthetic Smoke",
            "GIT_CONFIG_KEY_1": "user.email",
            "GIT_CONFIG_VALUE_1": "synthetic@example.invalid",
        }
    )
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    run(
        [
            str(python),
            "-c",
            "from agent_memory_vault import __version__; "
            "from importlib.metadata import version; "
            "assert __version__ == version('agent-memory-vault') == '0.2.0'",
        ],
        env=env,
        cwd=sandbox,
    )
    cli = venv / "bin/memory-vault"
    before = set(sandbox.rglob("*"))
    preview = json.loads(run([str(cli), "install", "--dry-run"], env=env, cwd=sandbox))
    assert preview["status"] == "dry_run"
    assert before == set(sandbox.rglob("*"))
    installed = json.loads(run([str(cli), "install"], env=env, cwd=sandbox))
    assert installed["status"] == "installed"
    assert json.loads(run([str(cli), "install"], env=env, cwd=sandbox))["changed_files"] == []
    assert json.loads(run([str(cli), "validate"], env=env, cwd=sandbox)) == []
    run([str(cli), "demo", "--output", str(sandbox / "demo")], env=env, cwd=sandbox)
    print("Wheel installation, no-write preview, reinstall, validation and synthetic demo passed.")
