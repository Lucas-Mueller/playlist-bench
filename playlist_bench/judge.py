"""LLM judge. One call per output: request + reference + candidate -> {reasoning, score 1-5}."""
import json
import os
import re
import statistics
from datetime import datetime, timezone
from importlib import resources

from dotenv import load_dotenv
from openai import OpenAI

from .common import OUTPUTS_DIR, RESULTS_DIR, load_cases, read_tracks

load_dotenv()
JUDGE_MODEL = os.getenv("EVAL_JUDGE_MODEL", "anthropic/claude-sonnet-5.5")
PROMPT = resources.files("playlist_bench").joinpath("judge_prompt.md").read_text(encoding="utf-8")
PROMPT_VERSION = re.search(r"version:\s*(\S+)", PROMPT).group(1)


def norm(track: str) -> str:
    t = re.sub(r"\(.*?\)|\[.*?\]", "", track.lower())
    t = re.sub(r"(?<= - )(.*?)\s-\s[^-]*(remaster|version|mix|edit).*$", r"\1", t)
    return re.sub(r"\s+", " ", t).strip()


def overlap_count(candidate: list[str], reference: list[str]) -> int:
    return len({norm(t) for t in candidate} & {norm(t) for t in reference})


def parse_judgment(text: str) -> tuple[str, int]:
    text = re.sub(r"^```(?:json)?\s*|\s*```$", "", text.strip())
    data = json.loads(text)
    score = data["score"]
    if isinstance(score, bool) or not isinstance(score, int) or not 1 <= score <= 5:
        raise ValueError(f"score must be an int 1-5, got {score!r}")
    return str(data.get("reasoning", "")), score


def judge_call(case: dict, candidate: list[str], reference: list[str] | None = None, model: str | None = None) -> dict:
    """Returns {"reasoning", "score" (None if the judge failed twice), "cost_usd" (as billed by OpenRouter)}."""
    ref = case["reference"]
    prompt = PROMPT.format(
        request=case["request"], reference_name=ref["name"], snapshot_date=ref["snapshot_date"],
        reference_tracks="\n".join(reference if reference is not None else ref["tracks"]),
        candidate_tracks="\n".join(candidate),
    )
    key = os.getenv("OPENROUTER_API_KEY")
    if not key:
        raise SystemExit("OPENROUTER_API_KEY is not set (see .env.example)")
    client = OpenAI(base_url="https://openrouter.ai/api/v1", api_key=key)
    error, cost = "", 0.0
    for _ in range(2):
        try:
            resp = client.chat.completions.create(
                model=model or JUDGE_MODEL, temperature=0, max_tokens=2000, extra_body={"usage": {"include": True}},
                messages=[{"role": "user", "content": prompt}],
            )
            cost += float(getattr(resp.usage, "cost", None) or 0)
            reasoning, score = parse_judgment(resp.choices[0].message.content or "")
            return {"reasoning": reasoning, "score": score, "cost_usd": cost}
        except Exception as e:
            error = f"{type(e).__name__}: {e}"
    return {"reasoning": f"judge failed: {error}", "score": None, "cost_usd": cost}


def failed_result(text: str) -> tuple[str, int]:
    """An output with no tracks is a failed run: lowest score, no LLM call."""
    m = re.search(r"#\s*FAILED:\s*(.*)", text)
    return f"FAILED: {m.group(1).strip() if m else ''}".strip(), 1


def read_rows(path) -> list[dict]:
    return [json.loads(l) for l in path.read_text(encoding="utf-8").splitlines() if l.strip()]


def load_results() -> list[dict]:
    rows = []
    for path in sorted(RESULTS_DIR.glob("*.jsonl")):
        rows += read_rows(path)
    return rows


def judge_all(system: str | None, rejudge: bool, model: str | None = None) -> None:
    cases = load_cases()
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    for sys_dir in sorted(p for p in OUTPUTS_DIR.iterdir() if p.is_dir()):
        if system and sys_dir.name != system:
            continue
        result_path = RESULTS_DIR / f"{sys_dir.name}.jsonl"
        rows = read_rows(result_path) if result_path.exists() and not rejudge else []
        done = {(r["case"], r["run"]) for r in rows}
        for path in sorted(sys_dir.glob("*.txt")):
            case_id, _, run = path.stem.rpartition("_")
            case = cases.get(case_id)
            if case is None:
                print(f"warning: skipping {path.name} (unknown case)")
                continue
            if (case_id, run) in done:
                continue
            candidate = read_tracks(path)
            failed = not candidate
            cost = 0.0
            if failed:
                reasoning, score = failed_result(path.read_text(encoding="utf-8"))
            else:
                out = judge_call(case, candidate, model=model)
                reasoning, score, cost = out["reasoning"], out["score"], out["cost_usd"]
            rows.append({
                "system": sys_dir.name, "case": case_id, "run": run, "score": score, "reasoning": reasoning,
                "failed": failed, "overlap_count": overlap_count(candidate, case["reference"]["tracks"]),
                "n_tracks": len(candidate), "judge_model": model or JUDGE_MODEL, "judge_prompt_version": PROMPT_VERSION,
                "judge_cost_usd": round(cost, 5), "judged_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            })
            result_path.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
            print(f"{sys_dir.name} {case_id} run {run}: {score}")


def _cell(scores: list[int]) -> str:
    if not scores:
        return "-"
    std = statistics.pstdev(scores) if len(scores) > 1 else 0.0
    return f"{statistics.mean(scores):.2f} ±{std:.2f} ({len(scores)})"


def format_table(rows: list[dict], markdown: bool = False) -> str:
    """Systems as columns, cases as rows, plus an overall row and the judge each system was scored with."""
    scored = [r for r in rows if r["score"] is not None]
    systems = sorted({r["system"] for r in scored})
    cases = sorted({r["case"] for r in scored})
    table = [["case"] + systems]
    for c in cases + ["overall"]:
        table.append([c] + [_cell([r["score"] for r in scored if r["system"] == s and (c == "overall" or r["case"] == c)])
                            for s in systems])
    judges = []
    for s in systems:
        js = sorted({f'{r["judge_model"]} / prompt v{r["judge_prompt_version"]}' for r in scored if r["system"] == s})
        judges.append("; ".join(js))
    table.append(["judge"] + judges)
    if markdown:
        lines = ["| " + " | ".join(table[0]) + " |", "|" + "---|" * len(table[0])]
        lines += ["| " + " | ".join(r) + " |" for r in table[1:]]
        return "\n".join(lines)
    widths = [max(len(r[i]) for r in table) for i in range(len(table[0]))]
    return "\n".join("  ".join(v.ljust(w) for v, w in zip(r, widths)) for r in table)


def format_leaderboard(rows: list[dict]) -> str:
    """One line per system, best first. Only compare rows scored by the same judge and prompt version."""
    import json as _json
    from .common import OUTPUTS_DIR as OUT
    scored = [r for r in rows if r["score"] is not None]
    out = ["| system | mean | cases | model | web search | judge |", "|---|---|---|---|---|---|"]
    by_sys: dict[str, list[dict]] = {}
    for r in scored:
        by_sys.setdefault(r["system"], []).append(r)
    for s, rs in sorted(by_sys.items(), key=lambda kv: -statistics.mean(r["score"] for r in kv[1])):
        meta_path = OUT / s / "_meta.json"
        meta = _json.loads(meta_path.read_text(encoding="utf-8")) if meta_path.exists() else {}
        web = {True: "yes", False: "no"}.get(meta.get("web_search"), "")
        j = rs[0]
        out.append(f'| {s} | {statistics.mean(r["score"] for r in rs):.2f} | {len({r["case"] for r in rs})} | '
                   f'{meta.get("model", "")} | {web} | {j["judge_model"]} v{j["judge_prompt_version"]} |')
    return "\n".join(out)
