"""Generate outputs for a system through a simple adapter. The benchmark itself only ever reads text files,
so this is optional: any other way of producing outputs/<system>/<case>_<run>.txt works just as well.

--cmd  : shell command; the request arrives on stdin, it prints one "Artist - Title" per line on stdout.
--url  : HTTP endpoint; POSTed {"request": "..."}, must answer {"tracks": ["Artist - Title", ...]}.
"""
import json
import subprocess
import urllib.request
from datetime import datetime, timezone

from .common import OUTPUTS_DIR, load_cases, write_tracks


def _tracks_from_text(text: str) -> list[str]:
    return [l.strip() for l in text.splitlines() if l.strip() and not l.strip().startswith("#")]


def _call_cmd(cmd: str, request: str) -> list[str]:
    p = subprocess.run(cmd, shell=True, input=request, capture_output=True, text=True, timeout=600)
    if p.returncode != 0:
        raise RuntimeError(p.stderr.strip() or f"exit code {p.returncode}")
    return _tracks_from_text(p.stdout)


def _call_url(url: str, request: str) -> list[str]:
    req = urllib.request.Request(url, data=json.dumps({"request": request}).encode(),
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=600) as r:
        return [str(t).strip() for t in json.loads(r.read())["tracks"]]


def generate(system: str, cmd: str | None, url: str | None, case_ids: list[str], runs: int, force: bool) -> None:
    if bool(cmd) == bool(url):
        raise SystemExit("pass exactly one of --cmd or --url")
    cases = load_cases()
    if case_ids:
        missing = [c for c in case_ids if c not in cases]
        if missing:
            raise SystemExit(f"Unknown case(s): {', '.join(missing)}")
        cases = {c: cases[c] for c in case_ids}
    out_dir = OUTPUTS_DIR / system
    out_dir.mkdir(parents=True, exist_ok=True)
    meta = out_dir / "_meta.json"
    if not meta.exists():
        meta.write_text(json.dumps({  # fields described in CONTRIBUTING.md; fill in the nulls
            "system": system, "product": None, "model": None, "web_search": None, "runs_per_case": runs,
            "run_date": datetime.now(timezone.utc).date().isoformat(), "adapter": "cmd" if cmd else "url",
            "notes": "settings and anything else needed to reproduce",
        }, indent=2) + "\n", encoding="utf-8")
    for case_id, case in cases.items():
        for run in range(1, runs + 1):
            path = out_dir / f"{case_id}_{run}.txt"
            if path.exists() and not force:
                print(f"[skip] {path.name}")
                continue
            try:
                tracks = _call_cmd(cmd, case["request"]) if cmd else _call_url(url, case["request"])
                write_tracks(path, tracks)
                print(f"[ok]   {path.name} ({len(tracks)} tracks)")
            except Exception as e:
                msg = " ".join(str(e).split())
                print(f"[FAIL] {path.name}: {msg}")
                write_tracks(path, [f"# FAILED: {msg}"])
