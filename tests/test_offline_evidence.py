from agent_memory_vault.demo import run_demo
from agent_memory_vault.evaluation import run_evaluation


def test_synthetic_demo_is_self_contained(tmp_path):
    result = run_demo(tmp_path / "demo")
    assert result["live_calls"] == 0
    assert "retry recovery" in result["checks"]


def test_evaluation_is_dated_scoped_and_reports_failures(tmp_path):
    result = run_evaluation(tmp_path / "evaluation", repetitions=1)
    assert result["records"] == 40
    assert result["queries"] == 24
    assert result["reference_date"] == "2026-12-01"
    assert result["isolation_violations"] == []
    assert result["empty_expected_runs"] == 4
    assert result["false_positive_empty_runs"] == 0
