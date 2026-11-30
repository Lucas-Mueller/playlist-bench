"""Shared helpers. Contracts:

- Case file:   cases/<id>.yaml -> {id, request, genre, reference: {name, source, snapshot_date, tracks: ["Artist - Title", ...]}}
- Output file: outputs/<system>/<case_id>_<run>.txt -> one "Artist - Title" per line (blank lines and '#' comments ignored)
- Result file: results/<system>.jsonl -> one judged row per output
"""
import os
from pathlib import Path

import yaml


def _find_root() -> Path:
    """The benchmark folder (the one holding cases/): $PLAYLIST_BENCH_ROOT, else the source checkout this package
    lives in (editable install), else the current directory (regular `pip install .`, run from the checkout)."""
    if os.getenv("PLAYLIST_BENCH_ROOT"):
        return Path(os.environ["PLAYLIST_BENCH_ROOT"]).resolve()
    for candidate in (Path(__file__).resolve().parent.parent, Path.cwd()):
        if (candidate / "cases").is_dir():
            return candidate
    raise SystemExit("cases/ not found: run from the playlist-bench folder or set PLAYLIST_BENCH_ROOT")


ROOT = _find_root()
CASES_DIR = ROOT / "cases"
OUTPUTS_DIR = ROOT / "outputs"
RESULTS_DIR = ROOT / "results"


def load_cases() -> dict[str, dict]:
    cases = {}
    for path in sorted(CASES_DIR.glob("*.yaml")):
        case = yaml.safe_load(path.read_text(encoding="utf-8"))
        cases[case["id"]] = case
    return cases


def read_tracks(path: Path) -> list[str]:
    lines = path.read_text(encoding="utf-8").splitlines()
    return [l.strip() for l in lines if l.strip() and not l.strip().startswith("#")]


def write_tracks(path: Path, tracks: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(tracks) + "\n", encoding="utf-8")
