<div align="center">

# playlist-bench

**A benchmark for AI playlist generation, scored against playlists made by human experts.**

[![tests](https://github.com/Lucas-Mueller/playlist-bench/actions/workflows/tests.yml/badge.svg)](https://github.com/Lucas-Mueller/playlist-bench/actions/workflows/tests.yml)
![python](https://img.shields.io/badge/python-3.10%2B-3776ab)
![cases](https://img.shields.io/badge/cases-54-257de0)
[![license](https://img.shields.io/badge/license-MIT-lightgrey)](LICENSE)

[How it works](#how-it-works) · [Quickstart](#quickstart) · [Results](#results) · [Limitations](#limitations) · [Method](docs/METHOD.md) · [Leaderboard](LEADERBOARD.md)

</div>

---

You give a system a request like *"Japanese city pop from the late 70s and 80s, like driving along the coast on a Tokyo summer day"*. It answers with a list of songs. An LLM judge compares that list with *Pacific Breeze*, Light in the Attic's compilation of exactly that music, and scores it from 1 to 5.

| | |
|---|---|
| **54 cases** | Rock, pop, hip-hop, jazz, electronic, Latin, world music and soundtracks, from 1920s 78s to 2026 releases, in English, German, Portuguese and Spanish |
| **Real references** | Spotify editorial playlists, film soundtracks, DJ mixes and crate-digger compilations, each with its source and snapshot date |
| **Any system** | An agent, a bare LLM prompt or a streaming service's AI DJ. The benchmark only reads and writes text files |
| **Fit over matches** | A playlist that shares no songs with the reference can still score 5 if it would sit comfortably next to it |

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

1. **Prompts.** `playlist-bench prompts` prints the 54 requests. No request names its reference.
2. **Generate.** Your system writes one `Artist - Title` per line to `outputs/<system>/<case>_1.txt`, by hand, with your own script, or through `playlist-bench run`.
3. **Judge.** The judge reads the request, the reference tracklist with its snapshot date, and the candidate list. It doesn't know which system wrote the candidate. It writes its reasoning, then one score:

| score | meaning |
|:-:|---|
| **5** | As good as the reference; it could replace it |
| **4** | Clearly good, with minor misses |
| **3** | Acceptable but noticeably weaker |
| **2** | Several clear problems |
| **1** | Misses the request, or the system failed |

A failed call is saved as `# FAILED: <reason>` and scores 1, so failures count against the average.

<details>
<summary><b>File formats</b></summary>

**Case**: `cases/<id>.yaml`

```yaml
id: feelgood_70s
request: 'feel-good 70s AM radio mixtape for a summer road trip: catchy pop,
  soul and soft rock singalongs that make everyone smile'
genre: pop
reference:
  name: 'Guardians of the Galaxy: Awesome Mix Vol. 1'
  source: James Gunn (Hollywood Records / Marvel Music)
  url: https://en.wikipedia.org/wiki/Guardians_of_the_Galaxy_(soundtrack)
  snapshot_date: '2014-07-29'
  tracks:
  - Blue Swede - Hooked on a Feeling
  - Raspberries - Go All the Way
  # ...
```

**Output**: `outputs/<system>/<id>_<run>.txt` (blank lines and `#` comments are ignored)

```text
Blue Swede - Hooked on a Feeling
The Jackson 5 - ABC
Elton John - Rocket Man
```

**Result row**: one JSON line per output in `results/<system>.jsonl`

```json
{"system": "my-dj", "case": "feelgood_70s", "run": "1", "score": 4,
 "reasoning": "...", "overlap_count": 2, "n_tracks": 10, "failed": false,
 "judge_model": "anthropic/claude-sonnet-5.5", "judge_prompt_version": "1",
 "judge_cost_usd": 0.007, "judged_at": "2026-11-28T16:31:02+00:00"}
```

**System metadata**: `outputs/<system>/_meta.json` records the model, whether web search was on, the run date and the settings. Fields are listed in [CONTRIBUTING.md](CONTRIBUTING.md).

</details>

## Quickstart

```bash
git clone https://github.com/Lucas-Mueller/playlist-bench && cd playlist-bench
python -m venv .venv && source .venv/bin/activate
pip install -e .
cp .env.example .env        # add OPENROUTER_API_KEY, used by the judge
```

```bash
# 1. Get the requests
playlist-bench prompts                     # id <TAB> request  (--json for JSON lines)

# 2. Generate playlists: write the files yourself, or let the adapter call your system
playlist-bench run --system my-dj --cmd "python my_dj.py"                 # request on stdin, tracks on stdout
playlist-bench run --system my-dj --url http://localhost:8000/playlist    # POST {"request"} -> {"tracks": [...]}
playlist-bench run --system my-dj --cmd "python my_dj.py" --cases pop_now,jp_ambient   # try 2 cases first

# 3. Judge and compare
playlist-bench judge --system my-dj        # judges only new outputs; safe to stop and resume
playlist-bench table --markdown            # every case, every system
playlist-bench leaderboard                 # one line per system
```

A full judging pass over 54 cases costs about **$0.40** with the default judge.

## Results

Every result so far comes from **Vybe**, the author's own LLM DJ agent, which checks each pick against the YouTube Music catalog. The same agent ran with 12 models, web search on, all 54 cases, judged by `anthropic/claude-sonnet-5.5` with prompt v1. The agent's code is in [`systems/vybe/`](systems/vybe/).

| # | model (via Vybe) | score | cost per case |
|:-:|---|:-:|--:|
| 1 | Gemini 4 Carbon (medium) | **4.13** | $0.047 |
| 2 | Claude Opus 5.5 (medium) | 4.07 | $0.115 |
| 3 | DeepSeek V4.1 Flash (high) | 4.04 | $0.012 |
| 3 | GPT-6.2 Sol (medium) | 4.04 | $0.021 |
| 3 | Qwen4 Max (high) | 4.04 | $0.016 |
| 6 | Claude Sonnet 5.5 (high) | 4.00 | $0.095 |
| 7 | GLM-5.3 Flash (high) | 3.98 | **$0.002** |
| 8 | Claude Haiku 5.5 (high) | 3.94 | $0.006 |
| 9 | GPT-6 Luna (high) | 3.93 | $0.003 |
| 10 | Muse Ember | 3.87 | $0.004 |
| 11 | Mistral Large 4 (high) | 3.83 | $0.022 |
| 12 | Hy4 (high) | 3.81 | $0.088 |

Gaps of a few hundredths are noise: one run per case, judged once. The [leaderboard](LEADERBOARD.md) also lists web-off runs and early Vybe versions. Per-case picks, scores, judge reasoning, cost and latency are in `results/benchmark/`, with charts in [`notebooks/benchmark.ipynb`](notebooks/benchmark.ipynb).

### Paying more barely helps

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/img/score-vs-cost-dark.svg">
  <img alt="Scatter plot of mean score against agent cost per case for 12 models. Scores range from 3.81 to 4.13 while cost ranges from $0.002 to $0.115 per case." src="docs/img/score-vs-cost-light.svg">
</picture>

GLM-5.3 Flash scores 3.98 for $0.002 a case. Opus 5.5 scores 4.07 for $0.115.

### Web search matters only for new music

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/img/web-search-dark.svg">
  <img alt="Bar chart. On the 8 recent-release cases, Haiku 5.5 scores 3.88 with web search and 2.88 without; Muse Ember 3.75 and 3.25. On the other 46 cases both models lose about 0.05 without web search." src="docs/img/web-search-light.svg">
</picture>

Eight cases ask for recent releases, such as "the biggest pop hits right now" or "die neuesten, besten Deutschrap-Songs". Without web search, Haiku 5.5 drops a full point on those. On the other 46 cases it loses 0.05.

### Other findings

- **Systems don't copy the reference.** On average 1.3 of about 10 suggested songs appear in it. Lists with no overlap average 3.87, against 4.07 for lists with some, so the judge rewards fit rather than matches.
- **Recent music and narrow scenes are hardest.** Averaged across the 12 models, `de_rap` scores 3.00 and `deep_house` 3.25. Well-known sounds are easiest: `feelgood_70s` scores 4.83 and `mambo_nights` 4.58.
- **The judge gives mostly 4s.** Of 648 scores, 82% are 4, 8% are 5, 8% are 3 and 1% are 1 or 2.

## Limitations

- **One system so far.** Every result comes from Vybe, built by the benchmark's author. Results from other systems would make the comparison meaningful; see [Contributing](#contributing).
- **Judge family.** The judge, Claude Sonnet 5.5, also scores Claude Sonnet, Opus and Haiku runs. LLM judges can favour their own family.
- **Coarse scores.** With 82% of scores at 4, the scale barely separates the top systems. Read small gaps as ties.
- **No human check.** Nobody has measured how often human listeners agree with the judge.
- **Stale references.** Playlists like Today's Top Hits change weekly. The judge knows the snapshot date, but a system run months later is chasing a different chart.
- **One taste per case.** Each reference is one curator's choice for one moment, and many playlists could answer a request equally well.
- **Hand-cleaned tracklists.** Romanized names, dropped dialogue tracks and similar edits are listed per case in [METHOD.md](docs/METHOD.md).
- **Quality only.** Length, speed, cost and catalog availability are not scored.

## Comparing systems fairly

Scores are comparable only when the **judge model and prompt version** match. Both are stored in every result row, and the table and leaderboard never average two judges together. To change the judge, set `EVAL_JUDGE_MODEL` or pass `--judge-model`, then re-score with `--rejudge`. After changing the judge, run `playlist-bench sanity <case_id>`: half of a reference judged against the other half should score 4 or more, and a deliberately broken list should score clearly lower.

## Contributing

Open a PR with `outputs/<system>/`, its `_meta.json` and, if you like, `results/<system>.jsonl`. CI runs the tests and checks that `LEADERBOARD.md` matches the stored results. Details in [CONTRIBUTING.md](CONTRIBUTING.md).

<details>
<summary><b>Repository layout</b></summary>

```
cases/              54 cases: request + reference playlist
playlist_bench/     CLI, run adapter, judge and judge prompt
outputs/<system>/   generated playlists and _meta.json
results/            judged rows per system; results/benchmark/ holds per-case model data
systems/vybe/       snapshot of the Vybe agent behind the results
notebooks/          model-comparison notebook and the README chart script
docs/               METHOD.md (method, all cases, known gaps) and chart images
```

</details>

## License

Code is MIT. The case files contain third-party tracklists (facts, with source and snapshot date) used for evaluation.
