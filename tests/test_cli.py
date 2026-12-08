from __future__ import annotations

import json

import pytest

from robust_siting_lab import cli
from robust_siting_lab.cli import main


def test_validate_default_passes(capsys) -> None:
    assert main(["validate"]) == 0
    assert "OK instance=toy_public" in capsys.readouterr().out


def test_show_prints_ranked_result(capsys) -> None:
    assert main(["show"]) == 0
    out = capsys.readouterr().out
    # ranked table header + the optimal/announced rows + a regret headline
    assert "ranked by expected cost" in out
    assert "optimal" in out
    assert "announced" in out
    assert "lowest expected cost: ercot-west" in out
    assert "regret" in out
    # the headline percentage is shown with its dependence on the weights
    assert "depends on the hand-set weights" in out
    assert "az-campus is optimal when the risk weights are scaled by x0.000 to x0.485" in out


def test_solve_missing_instance_reports_clean_error(capsys) -> None:
    with pytest.raises(SystemExit) as exc:
        main(["solve", "--instance", "does_not_exist.json"])
    # nonzero exit with an actionable message, not a traceback
    assert exc.value.code != 0
    message = str(exc.value.code)
    assert "does_not_exist.json" in message


@pytest.mark.parametrize("explicit_out", [False, True])
def test_custom_solve_keeps_bundled_report_and_writes_its_own_outputs(tmp_path, monkeypatch, explicit_out):
    instance = json.loads(cli.DEFAULT_INSTANCE.read_text(encoding="utf-8"))
    instance["instance_id"] = "water-sensitivity"
    instance["candidate_sites"][2]["water_shortfall_risk"] = 0.29
    source = tmp_path / "custom.json"
    source.write_text(json.dumps(instance), encoding="utf-8")
    stored_report = tmp_path / "published.jsonl"
    stored_report.write_text("historical receipt", encoding="utf-8")
    monkeypatch.setattr(cli, "DEFAULT_REPORT", stored_report)
    monkeypatch.setattr(cli, "DEFAULT_RESULT", tmp_path / "published.json")
    result = tmp_path / ("other.json" if explicit_out else "custom.result.json")
    args = ["solve", "--instance", str(source)]
    if explicit_out:
        args += ["--out", str(result)]
    assert main(args) == 0
    assert stored_report.read_text(encoding="utf-8") == "historical receipt"
    assert not cli.DEFAULT_RESULT.exists()
    assert json.loads(result.read_text(encoding="utf-8"))["solution"]["selected_site"] == "az-campus"
    report = result.with_name(f"{result.stem}.report.jsonl")
    assert json.loads(report.read_text(encoding="utf-8"))["instance_id"] == "water-sensitivity"
