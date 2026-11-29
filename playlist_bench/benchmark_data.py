"""Load saved model-benchmark runs (results/benchmark/*.json) for notebooks/benchmark.ipynb."""
import json
from dataclasses import dataclass, field
from pathlib import Path

from .common import RESULTS_DIR


@dataclass
class BenchmarkResult:
    settings: dict      # agent + judge settings, cases, git state, timestamps
    rows: list[dict]    # one per case that ran
    summary: dict       # scores (overall, by genre), costs, failures
    path: Path | None = field(default=None)
    retried: list[dict] = field(default_factory=list)

    def to_dataframe(self, trace: bool = False):
        import pandas as pd
        return pd.DataFrame([r if trace else {k: v for k, v in r.items() if k != "trace"} for r in self.rows])


def load_result(path: str | Path) -> BenchmarkResult:
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    return BenchmarkResult(data["settings"], data["rows"], data["summary"], Path(path), data.get("retried", []))


def load_all(directory: Path = RESULTS_DIR / "benchmark") -> dict[str, BenchmarkResult]:
    """{label: result} for every file directly in `directory` (subfolders such as web-off/ are skipped)."""
    results = (load_result(p) for p in sorted(directory.glob("*.json")))
    return {r.settings["label"]: r for r in results}
