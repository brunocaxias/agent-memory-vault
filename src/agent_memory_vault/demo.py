"""Standalone synthetic demonstration; modifies only a newly created output directory."""

from __future__ import annotations

import json
import os
from datetime import UTC, date, datetime, timedelta
from pathlib import Path

from .classifier import Classification, ClassifierError
from .config import Settings
from .evaluation import REFERENCE_DATE, create_corpus
from .gitops import initialize_vault_repository
from .hooks import session_end, session_start, user_prompt_submit
from .models import CandidateHandoff, CandidateMemory, ClassifierOutput, HookInput
from .selector import build_prompt_context_pack, estimate_tokens
from .vault import Vault
from .worker import MemoryWorker


class SyntheticClassifier:
    fail_once = False

    def classify(self, excerpt, project_slug):
        if self.fail_once:
            self.fail_once = False
            raise ClassifierError("synthetic temporary failure")
        text = "I prefer local tools."
        return Classification(
            ClassifierOutput(
                memories=[
                    CandidateMemory(
                        type="preference",
                        scope=f"project:{project_slug}",
                        content=text,
                        eligibility="explicit-user-statement",
                        evidence_excerpt=text,
                        review_after=date.today() + timedelta(days=30),
                    )
                ],
                handoff=CandidateHandoff(
                    summary="Synthetic capture completed.",
                    next_steps=["Inspect source-cited recall."],
                ),
            ),
            100,
            20,
        )


def run_demo(output: Path) -> dict:
    output.mkdir(parents=True, exist_ok=False)
    overrides = {
        "HOME": str(output / "home"),
        "CODEX_HOME": str(output / "codex"),
        "XDG_CONFIG_HOME": str(output / "config"),
        "XDG_STATE_HOME": str(output / "user-state"),
        "XDG_DATA_HOME": str(output / "data"),
        "GIT_CONFIG_COUNT": "2",
        "GIT_CONFIG_KEY_0": "user.name",
        "GIT_CONFIG_VALUE_0": "Synthetic Demo",
        "GIT_CONFIG_KEY_1": "user.email",
        "GIT_CONFIG_VALUE_1": "synthetic@example.invalid",
    }
    original = {key: os.environ.get(key) for key in overrides}
    os.environ.update(overrides)
    try:
        settings = Settings(
            vault_root=output / "capture-vault",
            state_root=output / "state",
            allowed_project_roots=[output / "projects"],
        ).resolved()
        project = output / "projects/alpha"
        (project / ".git").mkdir(parents=True)
        codex = Path(overrides["CODEX_HOME"])
        codex.mkdir()
        (codex / "config.toml").write_text(f'[projects."{project}"]\ntrust_level = "trusted"\n')
        Vault(settings.vault_root).initialize()
        initialize_vault_repository(settings.vault_root)
        classifier = SyntheticClassifier()
        worker = MemoryWorker(settings, classifier=classifier)

        def enqueue(identifier, text):
            transcript = output / (identifier + ".jsonl")
            transcript.write_text(
                json.dumps(
                    {
                        "type": "response_item",
                        "payload": {
                            "type": "message",
                            "role": "user",
                            "content": [{"type": "input_text", "text": text}],
                        },
                    }
                )
                + "\n"
            )
            return session_end(
                settings,
                HookInput(
                    session_id=identifier,
                    cwd=project,
                    transcript_path=transcript,
                    hook_event_name="SessionEnd",
                ),
            )

        assert enqueue("capture", "I prefer local tools.")[0]
        assert worker.run_once().state == "completed"
        start = session_start(
            settings,
            HookInput(
                session_id="next", cwd=project, hook_event_name="SessionStart", source="startup"
            ),
        )
        recall = user_prompt_submit(
            settings,
            HookInput(
                session_id="next",
                cwd=project,
                hook_event_name="UserPromptSubmit",
                prompt="local tools",
            ),
        )
        assert "source:" in recall and "Synthetic capture" in start
        assert enqueue("secret", "api_key = sk-abcdefghijklmnopqrstuvwxyz123456")[0]
        assert worker.run_once().state == "blocked"
        classifier.fail_once = True
        assert enqueue("retry", "I prefer local tools.")[0]
        assert worker.run_once().state == "retry"
        # Explicit synthetic time advancement; do not sleep or contact a service.
        for pending in (worker.queue.root / "pending").glob("*.json"):
            data = json.loads(pending.read_text())
            data["next_attempt_at"] = datetime.now(UTC).isoformat()
            pending.write_text(json.dumps(data))
        assert worker.run_once().state == "completed"
        (project / ".codex").mkdir()
        (project / ".codex/agent-memory.toml").write_text("enabled = false\n")
        assert not enqueue("optout", "I prefer local tools.")[0]
        corpus, _ = create_corpus(output / "recall-corpus")
        pack = build_prompt_context_pack(
            corpus, project_slug="alpha", prompt="sqlite", reference_date=REFERENCE_DATE
        )
        assert pack.files and all("beta" not in path.name for path in pack.files)
        assert all(
            path.stem not in {"stale", "superseded", "expired", "future"} for path in pack.files
        )
        result = {
            "synthetic": True,
            "live_calls": 0,
            "checks": [
                "capture",
                "handoff",
                "source-cited recall",
                "secret rejection",
                "retry recovery",
                "opt-out",
                "scope isolation",
                "lifecycle exclusion",
            ],
            "session_start": json.loads(start),
            "prompt_recall": json.loads(recall),
            "prompt_context_estimated_tokens": estimate_tokens(pack.text),
            "artifacts": str(output),
        }
        (output / "demo.json").write_text(json.dumps(result, indent=2) + "\n")
        return result
    finally:
        for key, value in original.items():
            if value is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = value
