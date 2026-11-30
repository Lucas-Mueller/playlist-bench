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


@pytest.fixture
def sandbox(tmp_path, monkeypatch):
    """Two outputs for system 'demo' in a temp dir; returns a function reading back the result rows."""
    for mod in (common, run, judge):
        monkeypatch.setattr(mod, "OUTPUTS_DIR", tmp_path / "outputs")
    monkeypatch.setattr(judge, "RESULTS_DIR", tmp_path / "results")
    for case in ("piano", "lofi"):
        common.write_tracks(tmp_path / "outputs" / "demo" / f"{case}_1.txt", ["Artist - Song"])
    return lambda: judge.read_rows(tmp_path / "results" / "demo.jsonl")


def fake_judge(monkeypatch, score):
    calls = []
    def call(case, cand, reference=None, model=None):
        calls.append(case["id"])
        if isinstance(score, BaseException):
            raise score
        return {"reasoning": "r", "score": score(case["id"]) if callable(score) else score, "cost_usd": 0.0}
    monkeypatch.setattr(judge, "judge_call", call)
    return calls


def test_judge_failure_is_retried(sandbox, monkeypatch):
    fake_judge(monkeypatch, lambda cid: None if cid == "piano" else 4)  # judge fails on piano
    judge.judge_all("demo", rejudge=False)
    calls = fake_judge(monkeypatch, 3)
    judge.judge_all("demo", rejudge=False)
    assert calls == ["piano"]  # only the failed one is judged again
    rows = sandbox()
    assert len(rows) == 2 and {r["case"]: r["score"] for r in rows} == {"lofi": 4, "piano": 3}


def test_interrupted_rejudge_keeps_old_results(sandbox, monkeypatch):
    fake_judge(monkeypatch, 4)
    judge.judge_all("demo", rejudge=False)
    fake_judge(monkeypatch, KeyboardInterrupt())  # stopped on the first case
    with pytest.raises(KeyboardInterrupt):
        judge.judge_all("demo", rejudge=True)
    assert len(sandbox()) == 2


def test_rejudge_replaces_rows(sandbox, monkeypatch):
    fake_judge(monkeypatch, 4)
    judge.judge_all("demo", rejudge=False)
    fake_judge(monkeypatch, 2)
    judge.judge_all("demo", rejudge=True)
    assert [r["score"] for r in sandbox()] == [2, 2]


def test_new_judge_model_is_judged_and_kept_separate(sandbox, monkeypatch):
    fake_judge(monkeypatch, 4)
    judge.judge_all("demo", rejudge=False)
    calls = fake_judge(monkeypatch, 2)
    judge.judge_all("demo", rejudge=False, model="other/judge")
    assert sorted(calls) == ["lofi", "piano"]  # not skipped because another judge already scored them
    rows = sandbox()
    assert len(rows) == 4
    board = judge.format_leaderboard(rows)
    assert f"demo [{judge.JUDGE_MODEL} v{judge.PROMPT_VERSION}] | 4.00" in board
    assert f"demo [other/judge v{judge.PROMPT_VERSION}] | 2.00" in board  # never averaged into 3.00


def test_leaderboard_md_is_up_to_date():
    table = judge.format_leaderboard(judge.load_results())
    text = (common.ROOT / "LEADERBOARD.md").read_text(encoding="utf-8")
    assert table in text, "LEADERBOARD.md is stale: regenerate the table with `playlist-bench leaderboard`"
