# playlist-bench

A benchmark for AI playlist generation that works with **any system**: an agent framework, a bare LLM prompt, a streaming service's AI DJ. A request goes in, a list of `Artist - Title` lines comes out, and an LLM judge scores it from 1 to 5 against an expert-curated playlist made for the same kind of request.

- **54 cases** across rock, pop, hip-hop, jazz, electronic, Latin, world music and soundtracks, in several languages. Each pairs a natural request with a real reference playlist (a compilation, a soundtrack, a DJ mix or an editorial playlist), with its source and snapshot date.
- **No framework coupling.** The benchmark only reads and writes text files. How you produce the lists is up to you.
- **The reference is a standard, not an answer key.** A playlist with zero overlap can score 5 if it would sit comfortably next to the reference.

Method, case list and rules for adding cases: [docs/METHOD.md](docs/METHOD.md).

## Quickstart

```bash
git clone <this repo> && cd playlist-bench
python -m venv .venv && source .venv/bin/activate
pip install -e .
cp .env.example .env        # add OPENROUTER_API_KEY (used by the judge)
```

**1. Get the requests**

```bash
playlist-bench prompts            # id <TAB> request
playlist-bench prompts --json     # JSON lines
```

**2. Produce a playlist per request, however you like.** Write one file per case:

```
outputs/<your-system>/<case_id>_1.txt     # one "Artist - Title" per line
```

Or let the optional adapter call your system for you:

```bash
# your command reads the request on stdin and prints one "Artist - Title" per line
playlist-bench run --system my-system --cmd "python my_dj.py"
# or an HTTP endpoint: POST {"request": "..."} -> {"tracks": ["Artist - Title", ...]}
playlist-bench run --system my-system --url http://localhost:8000/playlist
# a cheap first pass
playlist-bench run --system my-system --cmd "python my_dj.py" --cases pop_now,seattle_grunge,jp_ambient
```

A failed call is written as `# FAILED: <reason>` and scores 1, so it can't silently disappear.

**3. Judge**

```bash
playlist-bench judge --system my-system     # scores new outputs, prints the table
playlist-bench table --markdown             # all systems, as Markdown
```

Results are appended to `results/<system>.jsonl` (score, reasoning, overlap with the reference, judge model and prompt version, cost). Judging 54 outputs costs a few cents to under a dollar depending on the judge model; run `--cases` subsets first.

## Comparing fairly

Scores are only comparable when the **judge model and prompt version** match; both are in every result row and shown in the table. Change the judge with `EVAL_JUDGE_MODEL` or `--judge-model`, and re-judge stored outputs with `--rejudge`. After changing the judge prompt or model, run `playlist-bench sanity <case_id>` as a self-check.

Put what you did in `outputs/<system>/_meta.json` (model, tools such as web search on/off, settings, runs per case) so results can be interpreted and reproduced.

## Results so far

[LEADERBOARD.md](LEADERBOARD.md) holds the existing results, all from the author's own system, **Vybe** (an LLM DJ agent that verifies each pick against a streaming catalog), so treat them with that conflict of interest in mind. They include:

- Twelve models run through the same agent, with web search on (`vybe-<model>`) and a few with it off (`*-noweb`). Some `-noweb` runs are partial (fewer than 54 cases) because they hit a cost limit.
- Early Vybe versions (`vybe-baseline*`, `vybe-harness-v2`, `vybe-youtube`) on 12 to 36 cases, and `dummy-perfect`, the reference itself, as the ceiling. The early runs used a different catalog and an earlier agent, so they are history, not competitors.

All were judged by `anthropic/claude-sonnet-5.5` with prompt version 1.

- **The system itself:** [systems/vybe/](systems/vybe/) is a snapshot of the Vybe agent (prompt, tool loop, catalog lookup) with an adapter, so these runs can be reproduced or compared against.
- **Model comparison:** `results/benchmark/*.json` holds the per-case data (picks, score, judge reasoning, cost, latency, tokens) for each model, without agent traces. [notebooks/benchmark.ipynb](notebooks/benchmark.ipynb) turns it into the charts (`pip install -e '.[notebook]'`, then open it); it only reads the saved files.

## Submitting results

Open a PR adding `outputs/<system>/` (with `_meta.json`) and, optionally, your `results/<system>.jsonl`. See [CONTRIBUTING.md](CONTRIBUTING.md).

## License

Code: MIT. The case files contain third-party track lists (facts, with their source and snapshot date) used for evaluation.
