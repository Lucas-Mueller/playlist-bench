# Contributing

## Submit a system

1. Generate outputs for all 54 cases (or state clearly which subset) into `outputs/<system>/<case_id>_<run>.txt`.
2. Add `outputs/<system>/_meta.json` (`playlist-bench run` creates a template). The leaderboard reads `model` and `web_search`; the rest is for readers reproducing your run:

   | field | type | meaning |
   |---|---|---|
   | `system` | string | same as the folder name |
   | `product` | string | the product or agent, e.g. "Vybe (agent, YouTube Music catalog)" |
   | `model` | string | the model id, e.g. `anthropic/claude-sonnet-5.5` |
   | `web_search` | bool | whether the system could search the web |
   | `runs_per_case` | int | outputs per case (`<case>_1.txt`, `<case>_2.txt`, ...) |
   | `run_date` | `YYYY-MM-DD` | when the outputs were generated (matters for "right now" cases) |
   | `notes` | string | settings (temperature, effort, playlist length, ...) and anything else needed to reproduce |

   Extra fields are fine.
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
