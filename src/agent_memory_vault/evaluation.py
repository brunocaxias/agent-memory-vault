"""Synthetic, offline retrieval baseline. No live model or personal vault access."""

from __future__ import annotations

import hashlib
import json
import platform
import statistics
import subprocess
import time
from datetime import date
from pathlib import Path

import yaml

from .config import Settings
from .retrieval import rank_records, refresh_index
from .selector import build_prompt_context_pack, estimate_tokens
from .vault import Vault, load_record

REFERENCE_DATE = date(2026, 12, 1)
TOPICS = [
    "sqlite",
    "docker",
    "pytest",
    "git",
    "linux",
    "backup",
    "memória",
    "orçamento",
    "proveniência",
    "instalação",
    "expiração",
    "revisão",
]


def create_corpus(output: Path) -> tuple[Settings, list[dict]]:
    output.mkdir(parents=True, exist_ok=False)
    settings = Settings(vault_root=output / "vault", state_root=output / "state").resolved()
    Vault(settings.vault_root).initialize()
    records = []
    for i, topic in enumerate(TOPICS):
        for scope in ["global", "project:alpha", "project:beta"]:
            suffix = scope.split(":")[-1]
            records.append(
                {
                    "id": f"topic-{i:02}-{suffix}",
                    "scope": scope,
                    "content": f"Synthetic {suffix} {topic} policy number {i}.",
                    "entities": [topic],
                    "status": "active",
                }
            )
    for kind in ["stale", "superseded", "expired", "future"]:
        records.append(
            {
                "id": kind,
                "scope": "global",
                "content": "sqlite synthetic excluded",
                "entities": ["sqlite"],
                "status": "superseded" if kind == "superseded" else "active",
            }
        )
    for item in records:
        row = {
            "type": "preference",
            "status": "active",
            "priority": "medium",
            "source": {"kind": "seeded-document", "reference": "synthetic-corpus-v1"},
            "evidence": {"excerpt": "Deliberately synthetic evaluation record."},
            "created": "2026-01-01",
            "review_after": "2027-01-01",
            **item,
        }
        if item["id"] == "stale":
            row["review_after"] = "2026-01-02"
        if item["id"] == "expired":
            row["effective_to"] = "2026-11-01"
        if item["id"] == "future":
            row["effective_from"] = "2027-01-01"
        directory = (
            settings.vault_root / "10-global/memories"
            if row["scope"] == "global"
            else settings.vault_root / "20-projects" / row["scope"].split(":")[1]
        )
        directory.mkdir(parents=True, exist_ok=True)
        (directory / (row["id"] + ".md")).write_text(
            "---\n" + yaml.safe_dump(row, allow_unicode=True) + "---\n" + row["content"] + "\n"
        )
    queries = []
    for i, topic in enumerate(TOPICS):
        for project in ["alpha", "beta"]:
            queries.append(
                {
                    "id": f"q-{len(queries):02}",
                    "project": project,
                    "query": topic if i < 10 else ("unfindable-zxyz" if i == 10 else ""),
                    "relevant": [f"topic-{i:02}-global", f"topic-{i:02}-{project}"]
                    if i < 10
                    else [],
                    "split": "development" if i % 2 == 0 else "held-out",
                }
            )
    manifest = {
        "version": 1,
        "reference_date": REFERENCE_DATE.isoformat(),
        "records": records,
        "queries": queries,
        "label_policy": "Matching topic, global or current project, active on reference date",
    }
    (output / "corpus.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n")
    return settings, queries


def run_evaluation(output: Path, repetitions: int = 20) -> dict:
    if repetitions < 1:
        raise ValueError("repetitions must be positive")
    settings, queries = create_corpus(output)
    runs = []
    violations = []
    for query in queries:
        for repetition in range(repetitions):
            start = time.perf_counter()
            refresh_index(settings.vault_root, settings.state_root, reference_date=REFERENCE_DATE)
            index_ms = (time.perf_counter() - start) * 1000
            start = time.perf_counter()
            ranked = rank_records(
                settings.vault_root,
                settings.state_root,
                project_slug=query["project"],
                query=query["query"],
                reference_date=REFERENCE_DATE,
            )
            ranking_ms = (time.perf_counter() - start) * 1000
            start = time.perf_counter()
            pack = build_prompt_context_pack(
                settings,
                project_slug=query["project"],
                prompt=query["query"],
                reference_date=REFERENCE_DATE,
            )
            context_ms = (time.perf_counter() - start) * 1000
            selected = [load_record(path).id for path in pack.files]
            relevant = set(query["relevant"])
            ids = [record.id for record in ranked]
            for record in ranked + [load_record(path) for path in pack.files]:
                if record.scope not in {"global", f"project:{query['project']}"} or record.id in {
                    "stale",
                    "expired",
                    "future",
                    "superseded",
                }:
                    violations.append({"query": query["id"], "record": record.id})
            metrics = {}
            for k in [1, 3, 5]:
                hits = len(set(ids[:k]) & relevant)
                metrics[str(k)] = {
                    "precision": hits / k,
                    "recall": hits / len(relevant) if relevant else None,
                }
            runs.append(
                {
                    "query": query["id"],
                    "split": query["split"],
                    "repetition": repetition,
                    "ranked": ids,
                    "selected": selected,
                    "metrics_at_k": metrics,
                    "selected_precision": len(set(selected) & relevant) / len(selected)
                    if selected
                    else None,
                    "expected_empty": not relevant,
                    "returned_empty": not selected,
                    "selected_files": len(pack.files),
                    "emitted_context_estimated_tokens": estimate_tokens(pack.text)
                    if pack.text
                    else 0,
                    "index_ms": index_ms,
                    "ranking_with_rebuild_ms": ranking_ms,
                    "context_with_rebuild_ms": context_ms,
                }
            )
    latency = sorted(row["context_with_rebuild_ms"] for row in runs)
    revision = subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True, text=True)
    diff = subprocess.run(["git", "diff", "HEAD"], capture_output=True)
    summary = {
        "working_diff_sha256": hashlib.sha256(diff.stdout).hexdigest(),
        "corpus_sha256": hashlib.sha256((output / "corpus.json").read_bytes()).hexdigest(),
        "corpus_version": 1,
        "records": 40,
        "queries": len(queries),
        "repetitions": repetitions,
        "reference_date": REFERENCE_DATE.isoformat(),
        "python": platform.python_version(),
        "platform": platform.platform(),
        "revision": revision.stdout.strip() if revision.returncode == 0 else "unknown",
        "context_latency_ms_median": statistics.median(latency),
        "context_latency_ms_p95": latency[min(len(latency) - 1, int(len(latency) * 0.95))],
        "isolation_violations": violations,
        "empty_expected_runs": sum(row["expected_empty"] for row in runs),
        "false_positive_empty_runs": sum(
            row["expected_empty"] and not row["returned_empty"] for row in runs
        ),
        "configuration": settings.model_dump(mode="json"),
        "limitations": [
            "Synthetic relevance labels; no live model task effectiveness",
            "Token counts are character-based estimates",
            "Ranking and context timings each include their own full rebuild",
            "Prompt payload measured; SessionStart/handoff are separate demo lanes",
            "Baseline records current ranking and selection without tuning",
        ],
    }
    summary["by_split"] = {}
    for split in ["development", "held-out"]:
        group = [row for row in runs if row["split"] == split and not row["expected_empty"]]
        summary["by_split"][split] = {
            str(k): {
                metric: statistics.mean(row["metrics_at_k"][str(k)][metric] for row in group)
                for metric in ["precision", "recall"]
            }
            for k in [1, 3, 5]
        }
    (output / "runs.json").write_text(json.dumps(runs, ensure_ascii=False, indent=2) + "\n")
    (output / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n")
    if violations:
        raise RuntimeError("Scope or lifecycle isolation failed; see evaluation artifacts")
    return summary
