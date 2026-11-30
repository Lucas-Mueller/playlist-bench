# playlist-bench

**How good is an AI at making a playlist?** playlist-bench gives a system a natural request ("Japanese city pop from the late 70s and 80s, like driving along the coast on a Tokyo summer day"), takes the songs it suggests, and has an LLM judge score them from 1 to 5 against a playlist a human expert made for the same kind of request.

- **54 cases** covering rock, pop, hip-hop, jazz, electronic, Latin, world music and soundtracks, in four languages and from the 1920s to 2026. Every case has a real reference: a Spotify editorial playlist, a film soundtrack, a DJ mix or a crate-digger compilation.
- **Works with any system.** An agent, a bare LLM prompt or a streaming service's AI DJ all fit, because the benchmark only reads and writes text files.
- **The reference is a standard, not an answer key.** A playlist that shares no songs with the reference can still score 5 if it would sit comfortably next to it.

## How it works

```mermaid
flowchart LR
    subgraph case["cases/{id}.yaml"]
        R["request<br/><i>'feel-good 70s AM radio mixtape<br/>for a summer road trip'</i>"]
        REF["reference playlist<br/><i>Guardians of the Galaxy:<br/>Awesome Mix Vol. 1</i>"]
    end
    R --> SYS["your system<br/>(agent, LLM, API, …)"]
    SYS --> OUT["outputs/{system}/{id}_1.txt<br/>Artist - Title, one per line"]
    OUT --> J{"LLM judge<br/>temperature 0"}
    REF --> J
    R --> J
    J --> RES["results/{system}.jsonl<br/>score 1–5 + reasoning"]
    RES --> LB["table / LEADERBOARD.md"]
```

1. **Prompts.** `playlist-bench prompts` prints the 54 requests. None of them names its reference playlist.
2. **Generate.** Your system answers each request with a list of `Artist - Title` lines. You can write the files yourself, or let `playlist-bench run` call your command or HTTP endpoint.
3. **Judge.** For each output, the judge sees the request, the reference tracklist and its snapshot date, and the candidate tracklist. It doesn't see which system made the candidate. It writes its reasoning first and then gives one score:

   | score | meaning |
   |---|---|
   | 5 | As good as the reference; it could replace it |
   | 4 | Clearly good, with minor misses |
   | 3 | Acceptable but noticeably weaker |
   | 2 | Several clear problems |
   | 1 | Misses the request |

   If a system fails on a case, its output is written as `# FAILED: <reason>` and scores 1, so failures can't drop out of the average.

### Data formats

<table>
<tr><th>Case: <code>cases/&lt;id&gt;.yaml</code></th><th>Output: <code>outputs/&lt;system&gt;/&lt;id&gt;_&lt;run&gt;.txt</code></th></tr>
<tr><td>

```yaml
id: feelgood_70s
request: 'feel-good 70s AM radio mixtape for a
  summer road trip: catchy pop, soul and soft
  rock singalongs that make everyone smile'
genre: pop
reference:
  name: 'Guardians of the Galaxy: Awesome Mix Vol. 1'
  source: James Gunn (Hollywood Records)
  url: https://en.wikipedia.org/wiki/...
  snapshot_date: '2014-07-29'
  tracks:
  - Blue Swede - Hooked on a Feeling
  - Raspberries - Go All the Way
  - ...
```

</td><td>

```text
Blue Swede - Hooked on a Feeling
The Jackson 5 - ABC
Elton John - Rocket Man
...
```

`# comments` and blank lines are ignored.

**Result row** (`results/<system>.jsonl`):

```json
{"system": "...", "case": "feelgood_70s",
 "run": "1", "score": 4, "reasoning": "...",
 "overlap_count": 2, "n_tracks": 10,
 "judge_model": "anthropic/claude-sonnet-5.5",
 "judge_prompt_version": "1",
 "judge_cost_usd": 0.007, "failed": false}
```

</td></tr>
</table>

What goes in `outputs/<system>/_meta.json` (model, web search on or off, run date, …) is described in [CONTRIBUTING.md](CONTRIBUTING.md). The full method, the case list and the rules for adding cases are in [docs/METHOD.md](docs/METHOD.md).

## Quickstart

```bash
git clone https://github.com/Lucas-Mueller/playlist-bench && cd playlist-bench
python -m venv .venv && source .venv/bin/activate
pip install -e .
cp .env.example .env        # add OPENROUTER_API_KEY (used by the judge)
```

```bash
# 1. the requests
playlist-bench prompts                  # id <TAB> request   (--json for JSON lines)

# 2. outputs: write outputs/<system>/<case_id>_1.txt yourself, or use the adapter
playlist-bench run --system my-dj --cmd "python my_dj.py"            # request on stdin, tracks on stdout
playlist-bench run --system my-dj --url http://localhost:8000/playlist   # POST {"request"} -> {"tracks": [...]}
playlist-bench run --system my-dj --cmd "python my_dj.py" --cases pop_now,seattle_grunge,jp_ambient  # cheap first pass

# 3. judge and compare
playlist-bench judge --system my-dj     # scores only what isn't judged yet; safe to stop and resume
playlist-bench table --markdown         # case-by-case table for every system
playlist-bench leaderboard              # one line per system
```

Judging all 54 cases costs about **$0.40** with the default judge. `judge` resumes where it stopped, retries cases where the judge call failed, and keeps the results from each judge model separate.

## Results

All of these runs come from the author's own system, **Vybe**: an LLM DJ agent that checks each pick against the YouTube Music catalog. The same agent was run with 12 different models, all with web search on, all on the full 54 cases, all judged by `anthropic/claude-sonnet-5.5` (prompt v1). The agent itself is in [systems/vybe/](systems/vybe/), so these runs can be reproduced.

| model (via Vybe, web search on) | mean score | agent cost per case |
|---|---|---|
| google/gemini-4-carbon (medium) | **4.13** | $0.047 |
| anthropic/claude-opus-5.5 (medium) | 4.07 | $0.115 |
| deepseek/deepseek-v4.1-flash-1017 (high) | 4.04 | $0.012 |
| openai/gpt-6.2-sol (medium) | 4.04 | $0.021 |
| qwen/qwen4-max (high) | 4.04 | $0.016 |
| anthropic/claude-sonnet-5.5 (high) | 4.00 | $0.095 |
| z-ai/glm-5.3-flash (high) | 3.98 | **$0.002** |
| anthropic/claude-haiku-5.5 (high) | 3.94 | $0.006 |
| openai/gpt-6-luna (high) | 3.93 | $0.003 |
| meta/muse-ember | 3.87 | $0.004 |
| mistralai/mistral-large-4 (high) | 3.83 | $0.022 |
| tencent/hy4 (high) | 3.81 | $0.088 |

The full list, including web-off runs and early Vybe versions, is in [LEADERBOARD.md](LEADERBOARD.md). Per-case data (picks, scores, judge reasoning, cost, latency, tokens) is in `results/benchmark/`, and [notebooks/benchmark.ipynb](notebooks/benchmark.ipynb) draws the charts from it (`pip install -e '.[notebook]'`).

### What stands out

- **The models are close, and cost isn't.** All 12 score between 3.81 and 4.13. GLM-5.3-flash gets 3.98 for $0.002 per case, while Opus 5.5 gets 4.07 for $0.115, about 50 times as much for 0.09 more.
- **Web search only matters for new music.** Eight cases ask for recent releases ("the biggest pop hits right now", "die neuesten Deutschrap-Songs", a 2025 club night, …). On those eight, Haiku 5.5 scores **3.88 with web search and 2.88 without**. On the other 46 cases the difference is 3.96 versus 3.91. Muse Ember shows the same pattern (3.75 versus 3.25 on recent releases).
- **Systems build their own playlists rather than copying the reference.** On average only 1.3 of about 10 suggested songs also appear in the reference. Playlists that share no songs with it still average 3.87, against 4.07 for those that share some, so the judge rewards fit, not matches.
- **The hardest cases are recent music and narrow scenes.** Averaged over the 12 models, the hardest are `de_rap` (3.00), `deep_house` (3.25), `club_2025`, `kpop`, `bollywood_retro` and `obama_summer` (all 3.58). The easiest are canonical sounds: `feelgood_70s` (4.83), `mambo_nights` (4.58) and `reggae_classics` (4.33). The eight recent-release cases average 3.67, the rest 4.03.
- **The judge mostly gives 4s.** Of the 648 scores, 82% are 4, 8% are 5, 8% are 3 and only 1% are 1 or 2 (see the limitations below).

## Limitations

- **One system, one author.** Every result so far comes from Vybe, which the benchmark's author built. Results from other systems are what would make it useful. See [Submitting results](#submitting-results).
- **The judge is related to some models it scores.** The judge (Claude Sonnet 5.5) scores Claude Sonnet, Opus and Haiku runs, and LLM judges can favour their own family. Results from different judges also can't be compared: each result row records its judge model and prompt version, and the table never averages two judges together.
- **The scores are coarse.** With 82% of scores at 4, the scale can barely tell systems apart near the top. The gaps between models are a few tenths of a point, from one run per case judged once. Treat close rankings as ties.
- **The judge hasn't been checked against people.** Nobody has yet measured how often human listeners agree with its scores.
- **Recent-music references go stale.** References like Today's Top Hits are snapshots. The judge is told the snapshot date, but a system run months later is chasing a moving target, so its `run_date` matters.
- **The reference is one expert's taste.** A soundtrack or a compilation is one person's choices for one moment. Many different playlists could answer the request equally well, and the judge has to recognize that.
- **Tracklists are cleaned up by hand.** Romanized names, dropped dialogue tracks and similar edits are listed per case in [METHOD.md](docs/METHOD.md#4-cases-54-v1-12--v2-5--v3-6--v4-7--v5-10--v6-8--v7-6).
- **Only quality is scored.** Playlist length, speed, cost and whether a song exists on a streaming service are deliberately left out, so judge them separately.

## Comparing fairly

Scores are comparable only when the **judge model and prompt version** match. Both are stored in every result row and shown in the table. Change the judge with `EVAL_JUDGE_MODEL` or `--judge-model`, re-score stored outputs with `--rejudge`, and after changing the judge run `playlist-bench sanity <case_id>` as a self-check: half of a reference judged against the other half should score 4 or more, and a deliberately broken list should score clearly lower.

Leaderboard rows with fewer than 54 cases (the early Vybe versions, and `dummy-perfect`, the reference judged against itself) can't be compared with full runs.

## Submitting results

Open a PR adding `outputs/<system>/` with its `_meta.json` and, optionally, `results/<system>.jsonl`. See [CONTRIBUTING.md](CONTRIBUTING.md). CI runs the tests and checks that `LEADERBOARD.md` matches the results.

## Repo layout

```
cases/              54 cases: request + reference playlist
playlist_bench/     CLI, run adapter, judge and judge prompt
outputs/<system>/   generated playlists (+ _meta.json)
results/            judged rows per system; results/benchmark/ has per-case model data
systems/vybe/       snapshot of the Vybe agent used for the results above
notebooks/          charts for the model comparison
docs/METHOD.md      method, all cases, known gaps
```

## License

Code: MIT. The case files contain third-party tracklists (facts, with their source and snapshot date) used for evaluation.
