# Contributing

## Submit a system

1. Generate outputs for all 54 cases (or state clearly which subset) into `outputs/<system>/<case_id>_<run>.txt`.
2. Add `outputs/<system>/_meta.json` with at least: model or product, date, tools (web search yes/no), runs per case, anything needed to reproduce.
3. Run `playlist-bench judge --system <system>` and commit `results/<system>.jsonl`, or leave it to the maintainer to judge.
4. Open a PR. Please don't edit cases or the judge prompt in the same PR.

Systems with and without web search are different entries; name them accordingly.

## Add or change a case

Follow "Adding cases" in [docs/METHOD.md](docs/METHOD.md): a reference must be a real playlist (compilation, soundtrack, DJ mix, editorial or named-curator playlist), never a ranking; the request must not name the reference; time-bound requests include the year. Include `source`, `snapshot_date` and, if possible, `url`.

Changing a case or the judge prompt invalidates earlier scores for it, so bump the prompt `version` in `playlist_bench/judge_prompt.md` when the judge changes.

## Tests

```bash
pip install -e '.[dev]' && pytest
```
