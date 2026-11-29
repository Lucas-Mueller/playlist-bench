import pytest

from playlist_bench import common, judge, run


def test_all_cases_are_well_formed():
    cases = common.load_cases()
    assert len(cases) >= 50
    for cid, c in cases.items():
        assert c["id"] == cid and c["request"] and c["reference"]["tracks"], cid
        assert c["reference"]["snapshot_date"] and c["reference"]["name"], cid
        assert all(" - " in t for t in c["reference"]["tracks"]), cid


def test_parse_judgment():
    assert judge.parse_judgment('```json\n{"reasoning": "ok", "score": 4}\n```') == ("ok", 4)
    for bad in ('{"score": 6}', '{"score": true}', '{"score": "4"}', "not json"):
        with pytest.raises(Exception):
            judge.parse_judgment(bad)


def test_overlap_ignores_remaster_and_parentheticals():
    assert judge.overlap_count(["A - Song (Live)", "B - Other - 2011 Remaster"], ["a - song", "b - other"]) == 2


def test_failed_output_scores_one():
    assert judge.failed_result("# FAILED: boom") == ("FAILED: boom", 1)


def test_cmd_adapter_then_judge(tmp_path, monkeypatch):
    monkeypatch.setattr(common, "OUTPUTS_DIR", tmp_path / "outputs")
    monkeypatch.setattr(run, "OUTPUTS_DIR", tmp_path / "outputs")
    monkeypatch.setattr(judge, "OUTPUTS_DIR", tmp_path / "outputs")
    monkeypatch.setattr(judge, "RESULTS_DIR", tmp_path / "results")
    monkeypatch.setattr(judge, "judge_call", lambda case, cand, reference=None, model=None:
                        {"reasoning": "fine", "score": 3, "cost_usd": 0.001})
    run.generate("demo", "printf 'Artist - Song\\nBand - Tune\\n'", None, ["piano", "lofi"], 1, False)
    run.generate("demo", "exit 3", None, ["country"], 1, False)  # adapter failure is recorded, not raised
    judge.judge_all("demo", rejudge=False)
    rows = judge.read_rows(tmp_path / "results" / "demo.jsonl")
    by_case = {r["case"]: r for r in rows}
    assert by_case["piano"]["score"] == 3 and by_case["country"]["failed"] and by_case["country"]["score"] == 1
    assert "demo" in judge.format_table(rows, markdown=True)
    judge.judge_all("demo", rejudge=False)  # resumes: nothing is judged twice
    assert len(judge.read_rows(tmp_path / "results" / "demo.jsonl")) == 3
