"""Tables and charts for benchmark.ipynb. Input: {label: BenchmarkResult} from evals.playlist.benchmark.

Presentation style: every chart has a headline, a one-line explanation and a source note, readable model
and genre names, and one y-scale. Blue = the measure, gray = context, red/blue = below/above average.
Comparisons with up to three models use three fixed colors (blue, orange, aqua) plus a legend.
"""
import math
import re

import httpx
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.ticker import FuncFormatter
from matplotlib.transforms import Bbox

# Reference palette (dataviz skill): light surface, ink tokens, blue sequential ramp, red<->blue diverging.
SURFACE, INK, INK_2, MUTED, GRID, AXIS = "#fcfcfb", "#0b0b0b", "#52514e", "#898781", "#e1e0d9", "#c3c2b7"
BLUE, RED = "#2a78d6", "#e34948"
SERIES = ["#2a78d6", "#eb6834", "#1baf7a"]  # categorical slots 1-3: validated for any pair
BLUES = ["#cde2fb", "#9ec5f4", "#6da7ec", "#3987e5", "#256abf", "#184f95", "#0d366b"]
SCORE_STEPS = ["#86b6ef", "#5598e7", "#2a78d6", "#1c5cab", "#104281"]  # ordinal: score 1..5
SEQ = LinearSegmentedColormap.from_list("vybe_blues", BLUES)
DIV = LinearSegmentedColormap.from_list("vybe_div", [RED, "#f0efec", BLUE])
FOOTNOTE = "Vybe playlist benchmark · each model builds 10-song playlists for 54 requests in 10 genres · " \
           "scored 1–5 by an LLM judge against expert-curated playlists"

plt.rcParams.update({
    "figure.facecolor": SURFACE, "axes.facecolor": SURFACE, "savefig.facecolor": SURFACE,
    "figure.dpi": 110, "savefig.dpi": 200,
    "font.family": "sans-serif", "font.sans-serif": ["Helvetica Neue", "Avenir Next", "Arial"],
    "font.size": 10, "text.color": INK, "axes.labelcolor": INK_2, "axes.labelsize": 10,
    "axes.titlesize": 11.5, "axes.titleweight": "bold", "axes.titlelocation": "left", "axes.titlepad": 10,
    "xtick.color": MUTED, "ytick.color": INK_2, "xtick.labelsize": 9, "ytick.labelsize": 10,
    "axes.edgecolor": AXIS, "axes.spines.top": False, "axes.spines.right": False, "axes.grid": False,
    "grid.color": GRID, "grid.linewidth": 0.7, "legend.frameon": False,
})

# --- names --------------------------------------------------------------------------------
_WORDS = {"gpt": "GPT", "glm": "GLM", "deepseek": "DeepSeek", "qwen4": "Qwen4", "hy4": "Hy4"}
_GENRES = {"hip_hop": "Hip-hop", "rnb_soul": "R&B / soul", "classical_ambient": "Classical & ambient"}


def pretty(label: str) -> str:
    """'claude-opus-5.5 medium' -> 'Claude Opus 5.5 · medium'; 'gpt-6.2-sol' -> 'GPT-6.2 Sol'."""
    name, _, effort = label.partition(" ")
    words = [_WORDS.get(w.lower(), w.upper() if re.fullmatch(r"v\d.*", w) else w.capitalize()) for w in name.split("-")]
    out = []
    for w in words:  # "GPT 6.2" -> "GPT-6.2", "GLM 5.3" -> "GLM-5.3"
        if out and out[-1] in ("GPT", "GLM") and w[0].isdigit():
            out[-1] += "-" + w
        else:
            out.append(w)
    return " ".join(out) + (f" · {effort}" if effort else "")


def pretty_genre(g: str) -> str:
    return _GENRES.get(g, g.replace("_", " ").capitalize())


# --- layout helpers -----------------------------------------------------------------------
def _finish(fig, title: str, subtitle: str = "", note: str | None = None, extra_top: float = 0,
            extra_bottom: float = 0, **layout):
    """Headline + one-line explanation on top, source note at the bottom, then show.
    extra_top/extra_bottom (inches) reserve room for things tight_layout can't see, like legends under radars."""
    w, h = fig.get_size_inches()
    head, foot = ((0.95 if subtitle else 0.6) + extra_top) / h, (0.4 + extra_bottom) / h
    fig.tight_layout(rect=[0, foot, 1, 1 - head], **layout)
    fig.text(0.12 / w, 1 - 0.22 / h, title, fontsize=16, fontweight="bold", color=INK, va="top")
    if subtitle:
        fig.text(0.12 / w, 1 - 0.58 / h, subtitle, fontsize=10.5, color=INK_2, va="top")
    fig.text(0.12 / w, 0.14 / h, note if note is not None else FOOTNOTE, fontsize=7.5, color=MUTED, va="bottom")
    plt.show()


def _label_points(ax, xs, ys, texts, colors, weights=None, fontsize=9, lines=()):
    """Name each point without overlapping other names, points, `lines` ([(xs, ys)] in data units) or the
    frame: try spots around the point (right, left, above, below, then further out), keep the first free one."""
    fig = ax.figure
    fig.canvas.draw()
    r = fig.canvas.get_renderer()
    pts = ax.transData.transform(np.column_stack([xs, ys]))
    rad = 6 * fig.dpi / 72
    taken = [Bbox.from_bounds(px - rad, py - rad, 2 * rad, 2 * rad) for px, py in pts]
    for lx, ly in lines:  # sample each line densely in screen space; every sample is a small obstacle
        seg = ax.transData.transform(np.column_stack([lx, ly]))
        for (x0, y0), (x1, y1) in zip(seg[:-1], seg[1:]):
            for f in np.linspace(0, 1, max(2, int(np.hypot(x1 - x0, y1 - y0) / 4))):
                taken.append(Bbox.from_bounds(x0 + f * (x1 - x0) - 2, y0 + f * (y1 - y0) - 2, 4, 4))
    frame = ax.get_window_extent(r)
    spots = [(8, 0, "left", "center"), (-8, 0, "right", "center"), (0, 9, "center", "bottom"),
             (0, -9, "center", "top"), (8, 10, "left", "bottom"), (8, -10, "left", "top"),
             (-8, 10, "right", "bottom"), (-8, -10, "right", "top"), (8, 22, "left", "bottom"),
             (8, -22, "left", "top"), (-8, 22, "right", "bottom"), (-8, -22, "right", "top"),
             (0, 30, "center", "bottom"), (0, -30, "center", "top")]
    for (x, y), text, color, weight in zip(zip(xs, ys), texts, colors, weights or ["normal"] * len(texts)):
        for i, (dx, dy, ha, va) in enumerate(spots):
            t = ax.annotate(text, (x, y), xytext=(dx, dy), textcoords="offset points", ha=ha, va=va,
                            fontsize=fontsize, color=color, fontweight=weight,
                            arrowprops={"arrowstyle": "-", "color": AXIS, "lw": 0.7} if abs(dy) > 15 else None)
            bb = t.get_window_extent(r).expanded(1.04, 1.25)
            inside = frame.x0 <= bb.x0 and bb.x1 <= frame.x1 and frame.y0 <= bb.y0 and bb.y1 <= frame.y1
            if (inside and not any(bb.overlaps(o) for o in taken)) or i == len(spots) - 1:
                taken.append(bb)
                break
            t.remove()


def _empty(results) -> bool:
    if not results:
        print("No results yet: add models to MODELS and run the benchmark cell.")
    return not results


# --- tables -------------------------------------------------------------------------------
def fetch_model_info(model_ids) -> pd.DataFrame:
    """List price (USD per 1M tokens) and context length from OpenRouter's public model list."""
    try:
        data = {m["id"]: m for m in httpx.get("https://openrouter.ai/api/v1/models", timeout=30).json()["data"]}
    except Exception as e:
        print(f"OpenRouter model list unavailable ({e}); prices left blank")
        data = {}
    rows = []
    for mid in model_ids:
        m = data.get(mid.split(":")[0], {})
        p = m.get("pricing", {})
        rows.append({"model": mid, "price_in_per_m": float(p["prompt"]) * 1e6 if p.get("prompt") else None,
                     "price_out_per_m": float(p["completion"]) * 1e6 if p.get("completion") else None,
                     "context_k": m["context_length"] // 1000 if m.get("context_length") else None})
    return pd.DataFrame(rows)


def case_rows(results) -> pd.DataFrame:
    """One row per (model, case), without traces."""
    frames = [r.to_dataframe().assign(label=label) for label, r in results.items()]
    return pd.concat(frames, ignore_index=True) if frames else pd.DataFrame()


def leaderboard(results) -> pd.DataFrame:
    """One row per model: settings, list prices, score, cost, latency, tokens, failures. Best score first."""
    rows = []
    for label, r in results.items():
        df, s, st = r.to_dataframe(), r.summary, r.settings
        scores = df["score"].dropna()
        rows.append({
            "label": label, "model": st["model"], "effort": st["effort"],
            "temperature": st["effective_temperature"],
            "cases": s["n_cases"], "mean_score": s["mean_score"],
            "ci95": 1.96 * scores.std(ddof=1) / math.sqrt(len(scores)) if len(scores) > 1 else 0.0,
            "share_4plus": (scores >= 4).mean() if len(scores) else None,
            "cost_per_playlist": df["agent_cost_usd"].mean(), "agent_cost_total": s["agent_cost_usd"],
            "judge_cost_total": s["judge_cost_usd"],
            "latency_median_s": df["latency_s"].median(), "latency_p90_s": df["latency_s"].quantile(0.9),
            "output_tokens": df["completion_tokens"].mean(), "reasoning_tokens": df["reasoning_tokens"].mean(),
            "llm_calls": df["llm_calls"].mean(),
            "web_searches": df["web_searches"].mean() if "web_searches" in df else None,
            "failed": s["n_agent_failed"], "overlap": s["mean_overlap"],
        })
    board = pd.DataFrame(rows)
    if board.empty:
        return board
    board = board.merge(fetch_model_info(board["model"]), on="model", how="left")
    return board.sort_values("mean_score", ascending=False).reset_index(drop=True)


def style_leaderboard(board: pd.DataFrame):
    fmt = {"mean_score": "{:.2f}", "ci95": "±{:.2f}", "share_4plus": "{:.0%}", "cost_per_playlist": "${:.4f}",
           "agent_cost_total": "${:.2f}", "judge_cost_total": "${:.2f}", "latency_median_s": "{:.1f}",
           "latency_p90_s": "{:.1f}", "output_tokens": "{:.0f}", "reasoning_tokens": "{:.0f}",
           "llm_calls": "{:.1f}", "web_searches": "{:.1f}", "overlap": "{:.1f}", "price_in_per_m": "${:.2f}",
           "price_out_per_m": "${:.2f}", "temperature": "{:.1f}"}
    return (board.style.format(fmt, na_rep="–").hide(axis="index")
            .background_gradient(cmap=SEQ, subset=["mean_score"], vmin=1, vmax=5))


def genre_table(results) -> pd.DataFrame:
    """Genre x model mean score; genres ordered by their mean across models, models by overall score."""
    df = pd.DataFrame({label: {g: v["mean_score"] for g, v in r.summary["by_genre"].items()}
                       for label, r in results.items()})
    order = sorted(results, key=lambda l: -(results[l].summary["mean_score"] or 0))
    return df[order].loc[df.mean(axis=1).sort_values(ascending=False).index]


def case_table(results) -> pd.DataFrame:
    """Case x model score, cases where models disagree most first."""
    rows = case_rows(results)
    t = rows.pivot_table(index=["genre", "case"], columns="label", values="score")
    return t.loc[t.std(axis=1).fillna(0).sort_values(ascending=False).index]


# --- charts -------------------------------------------------------------------------------
def _clean_y(ax, labels):
    ax.set_yticks(range(len(labels)), labels)
    ax.invert_yaxis()
    ax.spines["left"].set_visible(False)
    ax.tick_params(axis="y", length=0)
    ax.grid(axis="x")
    ax.set_axisbelow(True)


def plot_overview(board: pd.DataFrame):
    """Score (dot with 95% CI), cost per playlist and median latency side by side, best model on top."""
    if board.empty:
        return print("No results yet.")
    names = [pretty(l) for l in board["label"]]
    y = np.arange(len(board))
    fig, axes = plt.subplots(1, 3, figsize=(15, 0.48 * len(board) + 2.4), sharey=True,
                             gridspec_kw={"width_ratios": [1.3, 1, 1]})
    ax = axes[0]
    ax.errorbar(board["mean_score"], y, xerr=board["ci95"], fmt="none", ecolor=BLUES[1], elinewidth=3, zorder=2)
    ax.scatter(board["mean_score"], y, s=70, color=BLUE, edgecolor=SURFACE, linewidth=2, zorder=3)
    for yi, v, e in zip(y, board["mean_score"], board["ci95"]):
        ax.text(v + e + 0.015, yi, f"{v:.2f}", va="center", fontsize=9, color=INK_2)
    lo, hi = (board["mean_score"] - board["ci95"]).min(), (board["mean_score"] + board["ci95"]).max()
    ax.set_xlim(lo - 0.05, hi + 0.12)
    ax.set_title("Playlist score (out of 5, ±95% CI)")
    _clean_y(ax, names)
    for ax, col, title, fmt in [(axes[1], "cost_per_playlist", "Cost per playlist", "${:.3f}"),
                                (axes[2], "latency_median_s", "Median time per playlist", "{:.0f} s")]:
        ax.barh(y, board[col], color=BLUE, height=0.56)
        for yi, v in zip(y, board[col]):
            ax.text(v, yi, "  " + fmt.format(v), va="center", fontsize=9, color=INK_2)
        ax.set_xlim(0, board[col].max() * 1.3)
        ax.set_title(title)
        ax.xaxis.set_major_formatter(FuncFormatter(lambda v, _, f=fmt: f.format(v) if v else "0"))
        _clean_y(ax, names)
    best = board.iloc[0]
    _finish(fig, "How the models compare",
            f"{pretty(best['label'])} builds the best playlists; most of the top half is within the margin of error.")


def plot_score_distribution(results, board: pd.DataFrame):
    """Share of cases scored 1..5 per model (stacked, ordinal blues)."""
    if board.empty:
        return print("No results yet.")
    rows = case_rows(results)
    dist = (rows.dropna(subset=["score"]).groupby("label")["score"].value_counts(normalize=True)
            .unstack(fill_value=0).reindex(columns=[1, 2, 3, 4, 5], fill_value=0).loc[board["label"]])
    fig, ax = plt.subplots(figsize=(11, 0.45 * len(dist) + 2.2))
    left = np.zeros(len(dist))
    y = np.arange(len(dist))
    for score, color in zip(dist.columns, SCORE_STEPS):
        ax.barh(y, dist[score], left=left, color=color, height=0.6, edgecolor=SURFACE, linewidth=2, label=str(score))
        for i, (l, w) in enumerate(zip(left, dist[score])):
            if w >= 0.08:
                ax.text(l + w / 2, i, f"{w:.0%}", ha="center", va="center", color="white", fontsize=8.5)
        left += dist[score].to_numpy()
    _clean_y(ax, [pretty(l) for l in dist.index])
    ax.grid(False)
    ax.set_xlim(0, 1)
    ax.xaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:.0%}"))
    ax.legend(title="Score", ncols=5, loc="lower right", bbox_to_anchor=(1, 1.0), fontsize=9, title_fontsize=9,
              handlelength=1, columnspacing=1)
    _finish(fig, "How consistent is each model?", "Share of playlists that received each score from 1 (poor) to 5 (excellent).")


def plot_latency(results, board: pd.DataFrame):
    """Per-case latency per model: box (quartiles) plus every case as a dot."""
    if board.empty:
        return print("No results yet.")
    rows = case_rows(results)
    labels = list(board["label"])
    data = [rows.loc[rows["label"] == l, "latency_s"].dropna().to_numpy() for l in labels]
    fig, ax = plt.subplots(figsize=(11, 0.5 * len(labels) + 2.2))
    ax.boxplot(data, positions=range(len(labels)), vert=False, widths=0.5, showfliers=False, patch_artist=True,
               boxprops={"facecolor": "#cde2fb", "edgecolor": BLUE}, medianprops={"color": BLUES[-1], "linewidth": 2},
               whiskerprops={"color": AXIS}, capprops={"color": AXIS})
    rng = np.random.default_rng(0)
    for i, d in enumerate(data):
        ax.scatter(d, i + rng.uniform(-0.12, 0.12, len(d)), s=9, color=INK_2, alpha=0.45, linewidths=0, zorder=3)
    _clean_y(ax, [pretty(l) for l in labels])
    ax.xaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:.0f} s"))
    _finish(fig, "How long a playlist takes",
            "Seconds per playlist. The box is the middle half of playlists, the dots are individual playlists.")


def _heatmap(ax, table, cmap, vmin, vmax, fmt, center_text=False):
    im = ax.imshow(table.to_numpy(dtype=float), cmap=cmap, vmin=vmin, vmax=vmax, aspect="auto")
    ax.set_xticks(range(table.shape[1]), [pretty(c) for c in table.columns], rotation=35, ha="right")
    ax.set_yticks(range(table.shape[0]), [pretty_genre(g) for g in table.index])
    ax.tick_params(length=0)
    ax.tick_params(axis="x", colors=INK_2)
    for s in ax.spines.values():
        s.set_visible(False)
    ax.set_xticks(np.arange(-0.5, table.shape[1]), minor=True)
    ax.set_yticks(np.arange(-0.5, table.shape[0]), minor=True)
    ax.grid(which="minor", color=SURFACE, linewidth=2.5)  # surface gap between cells
    ax.tick_params(which="minor", length=0)
    mid = (vmin + vmax) / 2
    for (i, j), v in np.ndenumerate(table.to_numpy(dtype=float)):
        if v == v:
            strong = abs(v - mid) > (vmax - vmin) * 0.3 if center_text else v > mid
            ax.text(j, i, fmt(v), ha="center", va="center", fontsize=9, color="white" if strong else INK)
    return im


def plot_genre_heatmaps(results):
    """Top: absolute mean score per genre. Bottom: each model's genre score minus its own overall score,
    i.e. where that model is relatively strong (blue) or weak (red)."""
    if _empty(results):
        return
    t = genre_table(results)
    overall = pd.Series({l: results[l].summary["mean_score"] for l in t.columns})
    rel = t - overall
    lim = max(0.5, float(np.nanmax(np.abs(rel.to_numpy()))))
    w = max(7, 1.0 * len(t.columns) + 3.5)
    fig, axes = plt.subplots(2, 1, figsize=(w, 2 * (0.42 * len(t) + 2.3)))
    im = _heatmap(axes[0], t, SEQ, 1, 5, "{:.1f}".format)
    axes[0].set_title("Mean score per genre (out of 5)")
    fig.colorbar(im, ax=axes[0], fraction=0.03, pad=0.015).outline.set_visible(False)
    im = _heatmap(axes[1], rel, DIV, -lim, lim, lambda v: f"{round(v, 1) + 0.0:+.1f}", center_text=True)
    axes[1].set_title("Compared with the model's own average   (blue = stronger, red = weaker)")
    fig.colorbar(im, ax=axes[1], fraction=0.03, pad=0.015).outline.set_visible(False)
    _finish(fig, "Where each model's taste is strongest",
            "Genres sorted by average score across models; models sorted by overall score, best on the left.")


def _radar(ax, genres, series, rmin=3.0, rmax=5.0):
    """series: [(name, values, color)]. Radial axis from rmin, labelled, so differences are visible."""
    angles = np.linspace(0, 2 * np.pi, len(genres), endpoint=False).tolist()
    for name, vals, color in series:
        v = [min(max(x, rmin), rmax) for x in vals]
        ax.plot(angles + angles[:1], v + v[:1], color=color, linewidth=2, label=name)
        ax.fill(angles + angles[:1], v + v[:1], color=color, alpha=0.08)
    ax.set_ylim(rmin, rmax)
    ticks = [t for t in (3.5, 4.0, 4.5, 5.0) if rmin < t <= rmax]
    ax.set_yticks(ticks, [f"{t:g}" for t in ticks], color=MUTED, fontsize=7)
    ax.set_rlabel_position(90 / len(genres))
    ax.set_xticks(angles, [pretty_genre(g) for g in genres], fontsize=8.5, color=INK_2)
    ax.tick_params(axis="x", pad=6)
    ax.grid(color=GRID)
    ax.spines["polar"].set_color(AXIS)


def plot_taste_profiles(results, cols: int = 4):
    """One radar per model: mean score per genre. Same genre order and scale (3-5) in every panel."""
    if _empty(results):
        return
    t = genre_table(results)
    n = len(t.columns)
    cols = min(cols, n)
    rows = math.ceil(n / cols)
    fig, axes = plt.subplots(rows, cols, figsize=(3.9 * cols, 3.9 * rows + 1.4), subplot_kw={"polar": True},
                             squeeze=False)
    for ax, label in zip(axes.flat, t.columns):
        _radar(ax, list(t.index), [(label, t[label].fillna(3).tolist(), BLUE)])
        ax.set_title(f"{pretty(label)}\n{results[label].summary['mean_score']:.2f} overall", fontsize=10,
                     pad=16, loc="center")
    for ax in list(axes.flat)[n:]:
        ax.set_visible(False)
    _finish(fig, "Taste profile of every model", "Mean score per genre; the scale runs from 3 (center) to 5 (edge).",
            extra_top=0.3)


def price_tiers(board: pd.DataFrame, cheap: float = 0.01, premium: float = 0.04, top: int = 3) -> dict[str, list]:
    """Comparison groups for plot_radar_compare: the best `top` models per price tier (agent cost per
    playlist), plus the best-value model on the cost frontier against the best model overall."""
    c = board["cost_per_playlist"]
    tiers = {f"Budget · under ${cheap:g} per playlist": board[c < cheap],
             f"Mid-range · ${cheap:g}–{premium:g} per playlist": board[(c >= cheap) & (c < premium)],
             f"Premium · over ${premium:g} per playlist": board[c >= premium]}
    groups = {k: list(v.sort_values("mean_score", ascending=False)["label"][:top]) for k, v in tiers.items() if len(v)}
    front = board.loc[pareto_front(board["cost_per_playlist"], board["mean_score"])]
    value, best = front.sort_values("cost_per_playlist")["label"].iloc[0], board.iloc[0]["label"]
    if value != best:
        groups["Best value vs best overall"] = [value, best]
    return groups


def plot_radar_compare(results, board: pd.DataFrame, groups: dict[str, list[str]]):
    """One radar per group, models overlaid (max 3 per group), with score and cost in the legend."""
    if _empty(results) or not groups:
        return
    t = genre_table(results)
    info = board.set_index("label")
    n = len(groups)
    cols = 2 if n > 1 else 1
    rows = math.ceil(n / cols)
    fig, axes = plt.subplots(rows, cols, figsize=(6.4 * cols, 6.9 * rows + 2.2), subplot_kw={"polar": True},
                             squeeze=False)
    for ax, (title, labels) in zip(axes.flat, groups.items()):
        labels = labels[:len(SERIES)]
        series = [(f"{pretty(l)}   {info.at[l, 'mean_score']:.2f}  ·  ${info.at[l, 'cost_per_playlist']:.3f}",
                   t[l].fillna(3).tolist(), color) for l, color in zip(labels, SERIES)]
        _radar(ax, list(t.index), series)
        ax.set_title(title, fontsize=11.5, pad=22, loc="center")
        ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.07), fontsize=8.5, handlelength=1.6)
    for ax in list(axes.flat)[n:]:
        ax.set_visible(False)
    _finish(fig, "Taste profiles compared, by price",
            "Mean score per genre (3 at the center, 5 at the edge). Legend: overall score · cost per playlist.",
            extra_top=0.35, extra_bottom=0.75, h_pad=7)


def pareto_front(x: pd.Series, y: pd.Series) -> pd.Index:
    """Points not beaten on both axes (lower x and higher y is better)."""
    front, best = [], -np.inf
    for i in x.sort_values(kind="stable").index:
        if y[i] > best:
            front.append(i)
            best = y[i]
    return pd.Index(front)


def plot_pareto(board: pd.DataFrame, x: str = "cost_per_playlist", xlabel: str = "Cost per playlist (log scale)"):
    """Score vs cost (or latency). Blue dots and line = the frontier; gray = beaten on both."""
    if board.empty:
        return print("No results yet.")
    b = board.dropna(subset=[x, "mean_score"])
    front = pareto_front(b[x], b["mean_score"])
    is_cost = "cost" in x
    fig, ax = plt.subplots(figsize=(11, 6.8))
    if b[x].min() > 0 and b[x].max() / b[x].min() > 20:
        ax.set_xscale("log")
    elif not is_cost:
        xlabel = xlabel.replace(" (log scale)", "")
    fb = b.loc[front].sort_values(x)
    ax.plot(fb[x], fb["mean_score"], color=BLUE, linewidth=2, alpha=0.6, zorder=2, drawstyle="steps-post")
    other = b.drop(front)
    ax.scatter(other[x], other["mean_score"], s=70, color=AXIS, edgecolor=SURFACE, linewidth=2, zorder=3)
    ax.scatter(fb[x], fb["mean_score"], s=95, color=BLUE, edgecolor=SURFACE, linewidth=2, zorder=4)
    ax.margins(x=0.12, y=0.12)
    tick = (lambda v, _: f"${v:g}") if is_cost else (lambda v, _: f"{v:g} s")
    ax.xaxis.set_major_formatter(FuncFormatter(tick))
    ax.xaxis.set_minor_formatter(FuncFormatter(lambda v, _: ""))
    ax.set_xlabel(xlabel)
    ax.set_ylabel("Playlist score (out of 5)")
    ax.grid(True)
    ax.set_axisbelow(True)
    order = list(front) + [i for i in b.index if i not in front]  # frontier names get the best spots
    sx, sy = [], []
    for (x0, y0), (x1, _) in zip(zip(fb[x], fb["mean_score"]), zip(list(fb[x])[1:], list(fb["mean_score"])[1:])):
        sx += [x0, x1]
        sy += [y0, y0]
    if len(fb) > 1:
        sx.append(fb[x].iloc[-1])
        sy.append(fb["mean_score"].iloc[-1])
    _label_points(ax, b.loc[order, x], b.loc[order, "mean_score"], [pretty(l) for l in b.loc[order, "label"]],
                  [INK if i in front else INK_2 for i in order], ["bold" if i in front else "normal" for i in order],
                  lines=[(sx, sy)] if len(fb) > 1 else ())
    what = "cost" if is_cost else "speed"
    _finish(fig, f"Quality vs {what}",
            f"Blue models are on the efficient frontier: no other model is both {'cheaper' if is_cost else 'faster'} "
            f"and better. Up and to the left is better.")


def show_case(results, case_id: str) -> pd.DataFrame:
    """Every model's picks, score and judge reasoning for one case."""
    rows = case_rows(results)
    cols = ["label", "score", "overlap", "agent_cost_usd", "latency_s", "picks", "judge_reasoning"]
    return rows.loc[rows["case"] == case_id, cols].sort_values("score", ascending=False)


def plot_vs_external(board: pd.DataFrame, external: dict[str, float], name: str):
    """Our mean score vs an external benchmark score per model, with a least-squares line and Pearson/Spearman r."""
    b = board.assign(ext=board["label"].map(external)).dropna(subset=["ext", "mean_score"])
    if len(b) < 3:
        return print(f"Need at least 3 models with a {name} score.")
    pearson = b["ext"].corr(b["mean_score"])
    spearman = b["ext"].rank().corr(b["mean_score"].rank())  # Spearman = Pearson on ranks (no scipy needed)
    slope, icept = np.polyfit(b["ext"], b["mean_score"], 1)
    fig, ax = plt.subplots(figsize=(11, 6.8))
    xs = np.linspace(b["ext"].min(), b["ext"].max(), 50)
    ax.plot(xs, slope * xs + icept, color=AXIS, linewidth=2, linestyle="--", zorder=2)
    ax.errorbar(b["ext"], b["mean_score"], yerr=b["ci95"], fmt="none", ecolor=BLUES[0], elinewidth=3, zorder=2)
    ax.scatter(b["ext"], b["mean_score"], s=90, color=BLUE, edgecolor=SURFACE, linewidth=2, zorder=3)
    ax.margins(x=0.1, y=0.1)
    ax.set_xlabel(name)
    ax.set_ylabel("Playlist score (out of 5)")
    ax.grid(True)
    ax.set_axisbelow(True)
    _label_points(ax, b["ext"], b["mean_score"], [pretty(l) for l in b["label"]], [INK_2] * len(b))
    _finish(fig, "Smarter models pick slightly better playlists",
            f"Correlation r = {pearson:.2f} (rank ρ = {spearman:.2f}) across {len(b)} models, but the effect is small: "
            f"+10 index points ≈ +{slope * 10:.2f} playlist score. Bars: 95% CI.")
    return pd.Series({"pearson_r": pearson, "spearman_rho": spearman, "n": len(b), "slope_per_10_points": slope * 10})
