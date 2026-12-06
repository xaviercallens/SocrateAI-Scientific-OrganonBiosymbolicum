"""Draw Figure 2 (EN and FR) from fig2_rounds.csv and fig2_lean.csv. Needs matplotlib only.

Usage: python3 -I paper/figures/make_fig2.py
Every plotted value is a row of the two CSV files; see FIG2_PROVENANCE.md.
"""
import csv
import math
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

HERE = Path(__file__).resolve().parent


def load(name):
    with open(HERE / name, encoding="utf-8") as f:
        rows = list(csv.DictReader(f, delimiter=";"))
    out = []
    for r in rows:
        out.append({k: (float(v) if v not in ("nan", "") and k not in ("rev_id", "package") else
                        (math.nan if v in ("nan", "") else v)) for k, v in r.items()})
    return out


TXT = {
    "en": dict(
        a_title="A. What the review register records (19 rounds)",
        a_y="Numbered reviewer instructions",
        a_bar="Instructions written that round",
        a_none="no feedback file",
        a_mark_bad="a written defect reappeared",
        a_mark_ok="no written defect reappeared",
        a_mark_na="no package merged",
        a_x="Review round (row of program/REVIEW-ROUNDS.psv)",
        b_title="B. Lean lineage (44 modules, 690 theorems)",
        b_y="Cumulative public theorems and lemmas",
        b_y2="Reviewer-confirmed restatements (of 20)",
        b_dup="Restatements confirmed by the reviewer",
        b_comp="compiled 20/20 by the reviewer on v4.34.1",
        b_note="D113 onward: restatements not\ncounted by the reviewer",
        foot="Source: origin/main d6d3688 of the source repository; CSV files beside this figure.",
    ),
    "fr": dict(
        a_title="A. Ce que consigne le registre de revue (19 tours)",
        a_y="Instructions numérotées du relecteur",
        a_bar="Instructions écrites ce tour-là",
        a_none="pas de fichier de retour",
        a_mark_bad="un défaut déjà écrit est réapparu",
        a_mark_ok="aucun défaut écrit n'est réapparu",
        a_mark_na="aucun paquet fusionné",
        a_x="Tour de revue (ligne de program/REVIEW-ROUNDS.psv)",
        b_title="B. Lignée Lean (44 modules, 690 théorèmes)",
        b_y="Théorèmes et lemmes publics cumulés",
        b_y2="Reformulations confirmées par le relecteur (sur 20)",
        b_dup="Reformulations confirmées par le relecteur",
        b_comp="compilé 20/20 par le relecteur sur v4.34.1",
        b_note="À partir de D113 : reformulations\nnon comptées par le relecteur",
        foot="Source : origin/main d6d3688 du dépôt source ; fichiers CSV à côté de cette figure.",
    ),
}

BLUE, RED, GREEN, GREY, PURPLE, ORANGE = "#3b6fb6", "#c0392b", "#1e8449", "#9e9e9e", "#6c4bb4", "#d35400"


def draw(lang):
    t = TXT[lang]
    rounds, lean = load("fig2_rounds.csv"), load("fig2_lean.csv")
    # Stacked panels at the printed width (17 cm): font sizes below are the sizes on paper.
    fig, (ax, bx) = plt.subplots(2, 1, figsize=(6.9, 8.4), gridspec_kw={"height_ratios": [1, 1]})

    xs = [r["round"] for r in rounds]
    ys = [0 if math.isnan(r["numbered_instructions"]) else r["numbered_instructions"] for r in rounds]
    ax.bar(xs, ys, color=BLUE, alpha=0.85, width=0.7, label=t["a_bar"])
    for r, y in zip(rounds, ys):
        if math.isnan(r["numbered_instructions"]):
            ax.text(r["round"], 0.8, "–", ha="center", va="bottom", color=GREY, fontsize=9)
        else:
            ax.text(r["round"], y + 0.6, f"{int(y)}", ha="center", va="bottom", fontsize=8, color="#222")
        d = r["defect_reappeared"]
        if isinstance(d, float) and math.isnan(d):
            ax.plot(r["round"], -3.2, marker="o", mfc="white", mec=GREY, ms=6, clip_on=False)
        elif d == 1:
            ax.plot(r["round"], -3.2, marker="X", color=RED, ms=8, clip_on=False)
        else:
            ax.plot(r["round"], -3.2, marker="o", color=GREEN, ms=7, clip_on=False)
    ax.set_ylim(-5.5, 47)
    ax.axhline(0, color="#444", lw=0.6)
    ax.set_xticks(xs)
    ax.set_xticklabels([f"{int(x)}" for x in xs], fontsize=8)
    ax.set_xlabel(t["a_x"], fontsize=9)
    ax.set_ylabel(t["a_y"], fontsize=9)
    ax.set_title(t["a_title"], fontsize=11, loc="left", fontweight="bold")
    h = [plt.Rectangle((0, 0), 1, 1, color=BLUE, alpha=0.85),
         plt.Line2D([], [], marker="X", color=RED, ls="", ms=8),
         plt.Line2D([], [], marker="o", color=GREEN, ls="", ms=7),
         plt.Line2D([], [], marker="o", mfc="white", mec=GREY, ls="", ms=6),
         plt.Line2D([], [], color=GREY, marker="$–$", ls="", ms=8)]
    ax.legend(h, [t["a_bar"], t["a_mark_bad"], t["a_mark_ok"], t["a_mark_na"], t["a_none"]],
              fontsize=8, loc="upper right", frameon=False)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)

    lx = [r["x"] for r in lean]
    bx.bar(lx, [r["cumulative_theorems"] for r in lean], color=PURPLE, alpha=0.25, width=0.62,
           edgecolor=PURPLE)
    for r in lean:
        bx.text(r["x"], r["cumulative_theorems"] + 4, f"{int(r['cumulative_theorems'])}", ha="center",
                fontsize=8, color=PURPLE)
        if r["v4341_compile"] == 1:
            bx.text(r["x"], 437, "✓", ha="center", fontsize=12, color=GREEN, fontweight="bold")
    bx.set_ylim(430, 720)
    bx.set_xticks(lx)
    bx.set_xticklabels([f"{r['package']}\n#{int(r['modules_through'])}" for r in lean], fontsize=8)
    bx.set_ylabel(t["b_y"], fontsize=9, color=PURPLE)
    bx.set_title(t["b_title"], fontsize=11, loc="left", fontweight="bold")
    b2 = bx.twinx()
    pts = [(r["x"], r["reviewer_confirmed_duplicates"]) for r in lean
           if not math.isnan(r["reviewer_confirmed_duplicates"])]
    b2.plot([p[0] for p in pts], [p[1] for p in pts], color=ORANGE, marker="s", lw=2, label=t["b_dup"])
    for x, y in pts:
        b2.text(x + 0.14, y + (0.35 if y != 2 else -0.9), f"{int(y)}/20", color=ORANGE, fontsize=8)
    b2.set_ylim(0, 14)
    b2.set_ylabel(t["b_y2"], fontsize=9, color=ORANGE)
    b2.text(4.5, 10.6, t["b_note"], fontsize=8, color="#555", ha="right")
    h2 = [plt.Line2D([], [], color=ORANGE, marker="s", lw=2),
          plt.Line2D([], [], color=GREEN, marker="$✓$", ls="", ms=9)]
    b2.legend(h2, [t["b_dup"], t["b_comp"]], fontsize=8, loc="upper left", frameon=False)
    for a in (bx, b2):
        a.spines["top"].set_visible(False)

    fig.text(0.01, 0.005, t["foot"], fontsize=7.5, color="#555")
    fig.tight_layout(rect=(0, 0.03, 1, 1))
    out = HERE / f"fig2_loop_convergence_and_examples_{lang}.png"
    fig.savefig(out, dpi=300)
    plt.close(fig)
    print("wrote", out.name)


if __name__ == "__main__":
    for lang in ("en", "fr"):
        draw(lang)
