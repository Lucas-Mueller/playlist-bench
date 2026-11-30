"""Draw the README charts (light and dark SVGs) from the stored results.

    pip install -e '.[notebook]' && python notebooks/readme_charts.py
"""
import json
import statistics as st
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from playlist_bench.common import OUTPUTS_DIR, ROOT
from playlist_bench.judge import load_results

OUT = ROOT / "docs" / "img"
RECENT = ["pop_now", "us_rap", "de_rap", "latin", "kpop", "country", "club_2025", "hamilton_summer"]
THEMES = {  # GitHub's page surfaces; series steps validated per mode (dataviz palette slots 1 and 2)
    "light": dict(bg="#ffffff", text="#191919", muted="#666666", grid="#e6e6e6", s1="#257de0", s2="#f47230"),
    "dark": dict(bg="#0d1117", text="#efefef", muted="#9c9c9c", grid="#2a2f37", s1="#338ced", s2="#e76624"),
}
SHORT = {
    "google/gemini-4-carbon": "Gemini 4 Carbon", "anthropic/claude-opus-5.5": "Opus 5.5",
    "deepseek/deepseek-v4.1-flash-1017": "DeepSeek V4.1 Flash", "openai/gpt-6.2-sol": "GPT-6.2 Sol",
    "qwen/qwen4-max": "Qwen4 Max", "anthropic/claude-sonnet-5.5": "Sonnet 5.5", "z-ai/glm-5.3-flash": "GLM-5.3 Flash",
    "anthropic/claude-haiku-5.5": "Haiku 5.5", "openai/gpt-6-luna": "GPT-6 Luna", "meta/muse-ember": "Muse Ember",
    "mistralai/mistral-large-4-0": "Mistral Large 4", "tencent/hy4": "Hy4",
}


def load():
    by_sys: dict[str, dict[str, int]] = {}
    for r in load_results():
        if r["score"] is not None:
            by_sys.setdefault(r["system"], {})[r["case"]] = r["score"]
    return by_sys


def style(ax, t):
    ax.set_facecolor(t["bg"])
    for side in ("top", "right", "left"):
        ax.spines[side].set_visible(False)
    ax.spines["bottom"].set_color(t["muted"])
    ax.tick_params(colors=t["muted"], labelsize=10, length=0)
    ax.grid(axis="y", color=t["grid"], linewidth=0.8)
    ax.set_axisbelow(True)


def title(fig, t, text, sub):
    fig.text(0.02, 0.95, text, color=t["text"], fontsize=14, fontweight="bold", va="top")
    fig.text(0.02, 0.885, sub, color=t["muted"], fontsize=10.5, va="top")


def score_vs_cost(data, t, mode):
    pts = []
    for s, scores in data.items():
        meta = json.loads((OUTPUTS_DIR / s / "_meta.json").read_text())
        if len(scores) == 54 and meta.get("web_search") and meta.get("mean_agent_cost_usd_per_case"):
            pts.append((meta["mean_agent_cost_usd_per_case"], st.mean(scores.values()), SHORT[meta["model"]]))
    fig, ax = plt.subplots(figsize=(9, 5.2), facecolor=t["bg"])
    fig.subplots_adjust(left=0.07, right=0.97, top=0.78, bottom=0.12)
    style(ax, t)
    ax.set_xscale("log")
    ax.scatter([p[0] for p in pts], [p[1] for p in pts], s=70, color=t["s1"], edgecolor=t["bg"], linewidth=2, zorder=3)
    nudge = {"Qwen4 Max": (8, -12), "GPT-6.2 Sol": (8, 4), "DeepSeek V4.1 Flash": (-8, 6), "Sonnet 5.5": (8, -3),
             "Haiku 5.5": (8, -10), "GPT-6 Luna": (8, 2), "GLM-5.3 Flash": (8, 2)}
    for x, y, name in pts:
        dx, dy = nudge.get(name, (8, -3))
        ax.annotate(name, (x, y), xytext=(dx, dy), textcoords="offset points", color=t["text"], fontsize=9.5,
                    ha="right" if dx < 0 else "left")
    ax.set_xticks([0.002, 0.005, 0.01, 0.02, 0.05, 0.1])
    ax.set_xticklabels(["$0.002", "$0.005", "$0.01", "$0.02", "$0.05", "$0.10"])
    ax.set_xlim(0.0016, 0.2)
    ax.set_ylim(3.7, 4.2)
    ax.set_xlabel("agent cost per case (log scale)", color=t["muted"], fontsize=10)
    ax.set_ylabel("mean score (1–5)", color=t["muted"], fontsize=10)
    title(fig, t, "Opus 5.5 costs 50× more than GLM-5.3 Flash and scores 0.09 higher",
          "Mean judge score against agent cost per case: 12 models, same agent, web search on, 54 cases each")
    fig.savefig(OUT / f"score-vs-cost-{mode}.svg", facecolor=t["bg"])
    plt.close(fig)


def web_search(data, t, mode):
    pairs = [("Haiku 5.5", "vybe-claude-haiku-5.5-high"), ("Muse Ember", "vybe-muse-ember")]
    groups, on, off = [], [], []
    for name, s in pairs:
        a, b = data[s], data[s + "-noweb"]
        for label, cases in (("recent releases (8)", RECENT), ("everything else (46)", [c for c in a if c not in RECENT])):
            groups.append(f"{name}\n{label}")
            on.append(st.mean(a[c] for c in cases))
            off.append(st.mean(b[c] for c in cases))
    fig, ax = plt.subplots(figsize=(9, 5.2), facecolor=t["bg"])
    fig.subplots_adjust(left=0.07, right=0.97, top=0.75, bottom=0.15)
    style(ax, t)
    w, x = 0.36, range(len(groups))
    for vals, off_x, color, label in ((on, -w / 2 - 0.01, t["s1"], "web search on"), (off, w / 2 + 0.01, t["s2"], "web search off")):
        bars = ax.bar([i + off_x for i in x], [v - 1 for v in vals], w, bottom=1, color=color, label=label, zorder=3)
        for b, v in zip(bars, vals):
            ax.text(b.get_x() + b.get_width() / 2, v + 0.04, f"{v:.2f}", ha="center", va="bottom", color=t["text"], fontsize=10)
    ax.set_xticks(list(x))
    ax.set_xticklabels(groups, color=t["text"], fontsize=10)
    ax.set_ylim(1, 4.5)
    ax.set_yticks([1, 2, 3, 4])
    ax.set_ylabel("mean score (1 = lowest)", color=t["muted"], fontsize=10)
    leg = ax.legend(loc="lower left", bbox_to_anchor=(-0.01, 0.98), ncol=2, frameon=False, fontsize=10, handlelength=1, handleheight=1)
    for txt in leg.get_texts():
        txt.set_color(t["text"])
    title(fig, t, "Web search only matters for new music",
          "Mean judge score for the same agent and model, with and without web search")
    fig.savefig(OUT / f"web-search-{mode}.svg", facecolor=t["bg"])
    plt.close(fig)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    plt.rcParams["svg.hashsalt"] = "playlist-bench"  # stable SVG ids, so regenerating doesn't churn git
    data = load()
    for mode, t in THEMES.items():
        score_vs_cost(data, t, mode)
        web_search(data, t, mode)
    print(f"wrote charts to {OUT}")


if __name__ == "__main__":
    main()
