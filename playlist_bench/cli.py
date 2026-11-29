import argparse
import json

from .common import load_cases


def main() -> None:
    ap = argparse.ArgumentParser(prog="playlist-bench")
    sub = ap.add_subparsers(dest="command", required=True)

    p = sub.add_parser("prompts", help="print the requests to send to your system")
    p.add_argument("--json", action="store_true", help="JSON lines: {id, request, genre}")

    p = sub.add_parser("run", help="generate outputs through a --cmd or --url adapter (optional)")
    p.add_argument("--system", required=True)
    p.add_argument("--cmd")
    p.add_argument("--url")
    p.add_argument("--cases", default="", help="comma-separated case ids (default: all)")
    p.add_argument("--runs", type=int, default=1)
    p.add_argument("--force", action="store_true")

    p = sub.add_parser("judge", help="judge every output that has no result yet, then print the table")
    p.add_argument("--system")
    p.add_argument("--rejudge", action="store_true")
    p.add_argument("--judge-model", help="override EVAL_JUDGE_MODEL")

    p = sub.add_parser("table", help="print the table from existing results")
    p.add_argument("--system")
    p.add_argument("--markdown", action="store_true")

    sub.add_parser("leaderboard", help="one Markdown line per system, best first")

    p = sub.add_parser("sanity", help="judge self-check on one case")
    p.add_argument("case")

    a = ap.parse_args()
    if a.command == "prompts":
        for cid, c in load_cases().items():
            print(json.dumps({"id": cid, "request": c["request"], "genre": c.get("genre")}, ensure_ascii=False) if a.json
                  else f"{cid}\t{c['request']}")
    elif a.command == "run":
        from .run import generate
        generate(a.system, a.cmd, a.url, [c.strip() for c in a.cases.split(",") if c.strip()], a.runs, a.force)
    elif a.command == "judge":
        from .judge import format_table, judge_all, load_results
        judge_all(a.system, a.rejudge, a.judge_model)
        print(format_table([r for r in load_results() if not a.system or r["system"] == a.system]))
    elif a.command == "table":
        from .judge import format_table, load_results
        print(format_table([r for r in load_results() if not a.system or r["system"] == a.system], a.markdown))
    elif a.command == "leaderboard":
        from .judge import format_leaderboard, load_results
        print(format_leaderboard(load_results()))
    elif a.command == "sanity":
        from .sanity import run
        run(a.case)


if __name__ == "__main__":
    main()
