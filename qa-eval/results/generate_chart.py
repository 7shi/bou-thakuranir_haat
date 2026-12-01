"""Generate a bar chart comparing per-model ceiling scores (English vs. Japanese).

Reads scores through `report.collect_rows` (the same discovery/aggregation
code `make report` uses), so this chart and the report can never disagree.
`--jev` (run by `make report`, see Makefile, which regenerates both) charts the
Jev verdicts into MODELS.svg/png; without a flag it charts the frozen qwen
verdicts into judge/MODELS.svg/png, and with a frozen judge's flag into
<dir>/MODELS-<dir>.svg/png.
"""
# /// script
# dependencies = ["matplotlib"]
# ///
import argparse
from pathlib import Path

import matplotlib
import matplotlib.pyplot as plt

from report import LANGS, TSV_DIRS, TSV_JUDGES, collect_rows, output_path

# Fix the SVG element id salt so regenerating the chart doesn't churn
# unrelated ids in the diff.
matplotlib.rcParams["svg.hashsalt"] = "qa-eval-models-chart"

HERE = Path(__file__).parent


def weighted_pct(row: dict) -> int:
    return (2 * row["correct"] + row["partial"]) * 100 // (2 * row["total"])


def load_ceiling_scores(tsv_dir: str | None = None) -> list[tuple[str, int, int]]:
    by_model: dict[str, dict[str, dict]] = {}
    for row in collect_rows(HERE, tsv_dir):
        if row["method"] != "ceiling":
            continue
        by_model.setdefault(row["model"], {})[row["lang"]] = row

    scores = []
    for model, per_lang in by_model.items():
        if not all(lang in per_lang for lang in LANGS):
            continue
        scores.append((model, weighted_pct(per_lang["en"]), weighted_pct(per_lang["ja"])))
    return scores


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group()
    for name in TSV_DIRS:
        group.add_argument(f"--{name}", dest="tsv_dir", action="store_const", const=name,
                           help=f"chart the {TSV_JUDGES[name][0]} verdicts ({name}/*.tsv) "
                                f"into {output_path('MODELS', name)}.svg/png")
    args = parser.parse_args()
    stem = output_path("MODELS", args.tsv_dir)
    output = HERE / f"{stem}.svg"
    output_png = HERE / f"{stem}.png"

    rows = load_ceiling_scores(args.tsv_dir)
    if not rows:
        print("No ceiling runs with both en and ja judged")
        return
    rows.sort(key=lambda row: (row[1] + row[2]) / 2, reverse=True)
    models = [row[0] for row in rows]
    en_scores = [row[1] for row in rows]
    ja_scores = [row[2] for row in rows]

    # Height grows with the model count so each row keeps room for its two
    # bars and their labels; the fixed part covers the title, axis and legend.
    fig, ax = plt.subplots(figsize=(8, max(4, 0.20 * len(models) + 1.5)))
    y = range(len(models))
    height = 0.30
    # Each bar's centre sits this far from the row centre: half a bar plus half
    # of a small gap between the English and Japanese bars.
    offset = height / 2 + 0.05
    # After invert_yaxis, a smaller offset sits higher on screen, so English
    # (listed first) goes above Japanese for each model.
    en_bars = ax.barh([i - offset for i in y], en_scores, height=height, label="English")
    ja_bars = ax.barh([i + offset for i in y], ja_scores, height=height, label="Japanese")
    # Each score just past its bar's end; the x-axis runs a little past 100
    # (below) so a 100 still has room for its label.
    for bars in (en_bars, ja_bars):
        ax.bar_label(bars, padding=2, fontsize=6)

    ax.set_yticks(list(y))
    ax.set_yticklabels(models, fontsize=8)
    ax.invert_yaxis()
    ax.set_xlabel("Score (correct × 2 + partial, out of 50 questions)")
    title_suffix = f" ({TSV_JUDGES[args.tsv_dir][0]})" if args.tsv_dir else ""
    # The legend sits in one row between the title and the plot (pad leaves
    # room for it), so no rows have to be left empty inside the axes for it.
    ax.set_title(f"Ceiling: per-model answerer comparison{title_suffix}", pad=22)
    ax.set_xlim(0, 105)
    ax.set_xticks(range(0, 101, 20))
    ax.legend(loc="lower center", bbox_to_anchor=(0.5, 1.0), ncol=2, frameon=False)
    # Matplotlib's default 5% margin grows with the figure height; keep only
    # a sliver above the first and below the last row.
    ax.margins(y=0.01)
    ax.grid(axis="x", alpha=0.3)

    fig.tight_layout()
    fig.savefig(output)
    print(f"Saved: {output}")
    fig.savefig(output_png)
    print(f"Saved: {output_png}")


if __name__ == "__main__":
    main()
