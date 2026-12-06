"""Figures 3, 4 and 5 of the Organon paper (v1.1.0), English and French.

    python3 make_fig345.py            # writes fig3_*, fig4_*, fig5_* PNG files beside this script

Every plotted number is read from fig3_intervals.csv and fig4_ranks.csv, which repeat values of
paper/data/directions_evidence.psv (source file, line and SHA-256 are given there). Figure 4b is the curve
(1 - m)^n, the quantity bounded by the Lean theorem `miss_rate_excluded`. Figure 5 is a schema, no data.
Colours: two categorical slots (#257de0, #d9730d), checked for colour-vision separation; text in ink colours.
"""
import csv
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

HERE = Path(__file__).resolve().parent
BLUE, ORANGE, INK, INK2, GRID, SHADE = "#257de0", "#d9730d", "#191919", "#666666", "#e3e3e3", "#eeeeee"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 7.5, "axes.edgecolor": INK2, "axes.linewidth": 0.6,
                     "xtick.color": INK2, "ytick.color": INK2, "xtick.labelsize": 7, "ytick.labelsize": 7,
                     "axes.labelcolor": INK, "text.color": INK, "axes.spines.top": False, "axes.spines.right": False})

T = {
    "en": {
        "a3": "Lymphocyte count and death from cancer (E42)", "a3x": "Lymphocyte count band ($10^{9}$/L)", "a3y": "Rate ratio (log scale)",
        "ref": "reference", "b3": "Epigenetic clock and death from cancer (E5, E6)", "b3y": "Hazard ratio per s.d.",
        "c3": "Two exclusions (E50, E46)", "c3x": "Ratio (log scale)", "excl": "excluded", "bar": "registered effect",
        "d3": "Perfluorinated compounds and rubella antibody (E44)", "d3x": "Change in titre per doubling (%)",
        "pub": "published value", "hepb": "Hepatitis B antibody, sum of four: odds ratio\n1.051 [0.988, 1.119]; registered prediction refuted",
        "a4": "Seven curated gene axes among 200 random gene sets (D150, D152)", "a4x": "Rank among 201 (1 = best)",
        "coh": "per-cohort scaling", "ws": "within-sample rank scaling", "sig": "rank 10 or better: p < 0.05",
        "b4": "Planted defects: chance of a clean run", "b4x": "Planted defects, none missed (n)", "b4y": "Probability",
        "miss": "true miss rate", "n150": "n = 150, miss rate 2 %:\nbelow 0.05 (kernel-checked)",
        "boxes": ["Registered test\nprints a number\nin a log", "Evidence table row:\nfile, line,\nSHA-256, quote",
                  "Lean theorem:\nthe number as a\ncomparison in ℚ", "Lean kernel:\naccepts the proof\n(3 standard axioms)",
                  "Sentence in\nthe paper"],
        "ok": "Checked by machine: the quote is in the file; the comparison holds; table, theorems and both editions agree.",
        "no": "Not checked: that the number printed in the log is right; anything about biology. Human review, no peer review.",
    },
    "fr": {
        "a3": "Taux de lymphocytes et décès par cancer (E42)", "a3x": "Bande du taux de lymphocytes ($10^{9}$/L)", "a3y": "Rapport de taux (échelle log)",
        "ref": "référence", "b3": "Horloge épigénétique et décès par cancer (E5, E6)", "b3y": "Rapport de risque par écart-type",
        "c3": "Deux exclusions (E50, E46)", "c3x": "Rapport (échelle log)", "excl": "exclu", "bar": "effet enregistré",
        "d3": "Composés perfluorés et anticorps antirubéole (E44)", "d3x": "Variation du titre par doublement (%)",
        "pub": "valeur publiée", "hepb": "Anticorps de l'hépatite B, somme de quatre : rapport de\ncotes 1,051 [0,988 ; 1,119] ; prédiction enregistrée réfutée",
        "a4": "Sept axes de gènes choisis parmi 200 ensembles aléatoires (D150, D152)", "a4x": "Rang sur 201 (1 = meilleur)",
        "coh": "normalisation par cohorte", "ws": "normalisation par rangs intra-échantillon", "sig": "rang 10 ou mieux : p < 0,05",
        "b4": "Défauts plantés : chance d'une série propre", "b4x": "Défauts plantés, aucun oublié (n)", "b4y": "Probabilité",
        "miss": "taux d'oubli réel", "n150": "n = 150, taux d'oubli 2 % :\nsous 0,05 (vérifié par le noyau)",
        "boxes": ["Un test enregistré\nimprime un nombre\ndans un journal", "Ligne du tableau :\nfichier, ligne,\nSHA-256, citation",
                  "Théorème Lean :\nle nombre en\ncomparaison dans ℚ", "Noyau Lean :\naccepte la preuve\n(3 axiomes standard)",
                  "Phrase dans\nle papier"],
        "ok": "Vérifié par machine : citation présente dans le fichier ; comparaison vraie ; tableau, théorèmes et éditions concordants.",
        "no": "Non vérifié : la justesse du nombre imprimé ; toute affirmation biologique. Relecture humaine, sans revue par les pairs.",
    },
}


def rows(name):
    with open(HERE / name, encoding="utf-8") as f:
        return list(csv.DictReader(f))


def num(s, lang):
    return s.replace(".", ",") if lang == "fr" else s


def panel_letter(ax, letter):
    ax.text(-0.02, 1.03, letter, transform=ax.transAxes, fontsize=10, fontweight="bold", va="bottom", ha="right")


def interval(ax, x, r, horizontal=False, color=BLUE, hollow=False):
    est, lo, hi = float(r["est"]), float(r["lo"]), float(r["hi"])
    kw = dict(color=color, lw=1.6, solid_capstyle="round")
    mk = dict(marker="o", ms=5.5, mfc="white" if hollow else color, mec=color, mew=1.4, ls="none", zorder=3)
    if horizontal:
        ax.plot([lo, hi], [x, x], **kw)
        ax.plot([est], [x], **mk)
    else:
        ax.plot([x, x], [lo, hi], **kw)
        ax.plot([x], [est], **mk)


def fig3(lang):
    t, d = T[lang], rows("fig3_intervals.csv")
    fig, axs = plt.subplots(2, 2, figsize=(7.2, 5.5))
    lab = "label_" + lang
    # a: lymphocyte bands
    ax = axs[0, 0]
    pa = [r for r in d if r["panel"] == "a"]
    ax.axhline(1, color=INK2, lw=0.6, ls=(0, (3, 3)))
    for i, r in enumerate(pa):
        if r["kind"] == "reference":
            ax.plot([i], [1], marker="s", ms=5, color=INK2, ls="none")
            ax.annotate(t["ref"], (i, 1), xytext=(0, 7), textcoords="offset points", ha="center", fontsize=6.5, color=INK2)
        else:
            interval(ax, i, r)
            if float(r["lo"]) > 1:
                ax.annotate(num(r["est"], lang), (i, float(r["hi"])), xytext=(0, 4), textcoords="offset points", ha="center", fontsize=6.5)
    ax.set_yscale("log"); ax.set_yticks([0.8, 1, 1.5, 2, 2.5]); ax.set_yticklabels([num(x, lang) for x in ["0.8", "1", "1.5", "2", "2.5"]])
    ax.minorticks_off(); ax.set_ylim(0.72, 2.75)
    ax.set_xticks(range(len(pa))); ax.set_xticklabels([num(r[lab], lang) for r in pa]); ax.set_xlabel(t["a3x"]); ax.set_ylabel(t["a3y"])
    panel_letter(ax, "a")
    # b: clock chain
    ax = axs[0, 1]
    pb = [r for r in d if r["panel"] == "b"]
    ax.axhline(1, color=INK2, lw=0.6, ls=(0, (3, 3)))
    for i, r in enumerate(pb):
        interval(ax, i, r, hollow=(r["kind"] == "descriptive"))
        ax.annotate(num(r["est"], lang), (i, float(r["hi"])), xytext=(0, 4), textcoords="offset points", ha="center", fontsize=6.5)
    ax.set_xticks(range(len(pb))); ax.set_xticklabels([r[lab].replace("\\n", "\n") for r in pb], fontsize=5.6)
    ax.set_ylim(0.75, 1.85); ax.set_ylabel(t["b3y"]); ax.set_yticks([0.8, 1.0, 1.2, 1.4, 1.6, 1.8])
    ax.set_yticklabels([num(x, lang) for x in ["0.8", "1.0", "1.2", "1.4", "1.6", "1.8"]])
    panel_letter(ax, "b")
    # c: exclusions
    ax = axs[1, 0]
    pc = [r for r in d if r["panel"] == "c"]
    ax.set_xscale("log"); ax.set_xlim(0.78, 1.36); ax.axvline(1, color=INK2, lw=0.6, ls=(0, (3, 3)))
    for i, r in enumerate(pc):
        y = 1.5 * (1 - i)
        bar = float(r["bar"])
        if r["kind"] == "upper":
            ax.fill_betweenx([y - 0.3, y + 0.3], bar, 1.36, color=SHADE, lw=0)
            ax.text(1.25, y + 0.02, t["excl"], fontsize=6.5, color=INK2, ha="center", va="center")
        else:
            ax.fill_betweenx([y - 0.3, y + 0.3], 0.78, bar, color=SHADE, lw=0)
            ax.text(0.845, y + 0.02, t["excl"], fontsize=6.5, color=INK2, ha="center", va="center")
        ax.plot([bar, bar], [y - 0.3, y + 0.3], color=ORANGE, lw=1.6)
        ax.annotate(f"{t['bar']} {num(r['bar'], lang)}", (bar, y - 0.3), xytext=(0, -9), textcoords="offset points", ha="center", fontsize=6.3, color=INK)
        interval(ax, y, r, horizontal=True)
        ax.annotate(f"{num(r['est'], lang)} [{num(r['lo'], lang)}, {num(r['hi'], lang)}]".replace(", ", " ; " if lang == "fr" else ", "),
                    (float(r["est"]), y), xytext=(0, 6), textcoords="offset points", ha="center", fontsize=6.3,
                    bbox=dict(fc="white", ec="none", pad=0.8))
    for i, r in enumerate(pc):
        ax.text(0.785, 1.5 * (1 - i) + 0.5, r[lab].replace("\\n", ", "), fontsize=6.5, color=INK, va="bottom", ha="left", fontweight="bold")
    ax.set_yticks([]); ax.spines["left"].set_visible(False); ax.set_ylim(-0.62, 2.3)
    ax.set_xticks([0.8, 0.9, 1.0, 1.1, 1.2, 1.3]); ax.set_xticklabels([num(x, lang) for x in ["0.8", "0.9", "1.0", "1.1", "1.2", "1.3"]]); ax.minorticks_off()
    ax.set_xlabel(t["c3x"]); panel_letter(ax, "c")
    # d: PFAS
    ax = axs[1, 1]
    pd_ = [r for r in d if r["panel"] == "d"]
    ax.axvline(0, color=INK2, lw=0.6, ls=(0, (3, 3)))
    for i, r in enumerate(pd_):
        y = 1 - i
        interval(ax, y, r, horizontal=True)
        ax.annotate(f"{num(r['est'], lang)} [{num(r['lo'], lang)}, {num(r['hi'], lang)}]".replace(", ", " ; " if lang == "fr" else ", "),
                    (float(r["est"]), y), xytext=(0, 6), textcoords="offset points", ha="center", fontsize=6.3,
                    bbox=dict(fc="white", ec="none", pad=0.8))
        if r["bar"]:
            ax.plot([float(r["bar"])], [y], marker="D", ms=5, color=ORANGE, ls="none", zorder=4)
            ax.annotate(f"{t['pub']} {num(r['bar'], lang)}", (float(r["bar"]), y), xytext=(0, -11), textcoords="offset points", ha="center", fontsize=6.3)
    for i, r in enumerate(pd_):
        ax.text(-19.7, 1 - i + 0.42, r[lab].replace("\\n", ", "), fontsize=6.5, color=INK, va="bottom", ha="left", fontweight="bold")
    ax.set_yticks([]); ax.spines["left"].set_visible(False); ax.set_ylim(-1.3, 1.85); ax.set_xlim(-20, 3)
    ax.text(-19.7, -0.95, t["hepb"], fontsize=6.2, color=INK2, va="center")
    ax.set_xlabel(t["d3x"]); panel_letter(ax, "d")
    fig.tight_layout(h_pad=1.8, w_pad=2.2)
    fig.savefig(HERE / f"fig3_registered_intervals_{lang}.png", dpi=300)
    plt.close(fig)


def fig4(lang):
    t, d = T[lang], rows("fig4_ranks.csv")
    fig, axs = plt.subplots(1, 2, figsize=(7.2, 2.9), gridspec_kw={"width_ratios": [1.45, 1]})
    ax = axs[0]
    n = len(d)
    ax.axvspan(0.5, 10.5, color=SHADE, lw=0)
    ax.text(1, n - 0.3, t["sig"], fontsize=6.3, color=INK2, va="center")
    for i, r in enumerate(d):
        y = n - 1 - i
        ax.plot([1, 201], [y, y], color=GRID, lw=0.6, zorder=1)
        ax.plot([int(r["rank_cohort"])], [y], marker="o", ms=6, color=BLUE, ls="none", zorder=3, label=t["coh"] if i == 0 else None)
        ax.plot([int(r["rank_ws"])], [y], marker="D", ms=5.5, color=ORANGE, ls="none", zorder=3, label=t["ws"] if i == 0 else None)
        ax.annotate(r["rank_cohort"], (int(r["rank_cohort"]), y), xytext=(0, 5), textcoords="offset points", ha="center", fontsize=6)
        close = abs(int(r["rank_ws"]) - int(r["rank_cohort"])) < 9
        ax.annotate(r["rank_ws"], (int(r["rank_ws"]), y), xytext=(0, -11 if close else 5), textcoords="offset points", ha="center", fontsize=6)
    ax.set_yticks(range(n)); ax.set_yticklabels([r["axis_" + lang] for r in reversed(d)], fontsize=6.5)
    ax.set_xlim(-3, 205); ax.set_ylim(-0.6, n + 0.05); ax.set_xticks([1, 10, 50, 100, 150, 201]); ax.set_xlabel(t["a4x"])
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.2), ncol=2, frameon=False, fontsize=6.5, handletextpad=0.3)
    panel_letter(ax, "a")
    ax = axs[1]
    ns = list(range(0, 401))
    for m, c, ls in ((0.01, INK2, (0, (4, 2))), (0.02, BLUE, "-"), (0.05, ORANGE, "-")):
        ax.plot(ns, [(1 - m) ** k for k in ns], color=c, lw=1.6, ls=ls, label=f"{int(m * 100)} %")
    ax.axhline(0.05, color=INK2, lw=0.6, ls=(0, (3, 3))); ax.text(398, 0.07, num("0.05", lang), fontsize=6.5, color=INK2, ha="right")
    ax.plot([150], [0.98 ** 150], marker="o", ms=5.5, mfc="white", mec=BLUE, mew=1.4, ls="none", zorder=4)
    ax.annotate(t["n150"], (150, 0.98 ** 150), xytext=(14, 26), textcoords="offset points", fontsize=6.3,
                arrowprops=dict(arrowstyle="-", color=INK2, lw=0.6))
    ax.legend(title=t["miss"], loc="upper right", frameon=False, fontsize=6.5, title_fontsize=6.5)
    ax.set_xlim(0, 400); ax.set_ylim(0, 1.02); ax.set_xlabel(t["b4x"]); ax.set_ylabel(t["b4y"])
    ax.set_yticks([0, 0.25, 0.5, 0.75, 1]); ax.set_yticklabels([num(x, lang) for x in ["0", "0.25", "0.5", "0.75", "1"]])
    panel_letter(ax, "b")
    fig.tight_layout(w_pad=1.8)
    fig.savefig(HERE / f"fig4_random_sets_and_planted_defects_{lang}.png", dpi=300)
    plt.close(fig)


def fig5(lang):
    t = T[lang]
    fig, ax = plt.subplots(figsize=(7.2, 2.35))
    ax.set_xlim(-1, 101); ax.set_ylim(0, 32); ax.axis("off")
    w, h, gap, x0, y0 = 16.8, 12.5, 3.6, 0.8, 17.5
    for i, s in enumerate(t["boxes"]):
        x = x0 + i * (w + gap)
        edge = BLUE if i in (2, 3) else INK2
        ax.add_patch(FancyBboxPatch((x, y0), w, h, boxstyle="round,pad=0.2,rounding_size=1.2", fc="white", ec=edge, lw=1.2))
        ax.text(x + w / 2, y0 + h / 2, s, ha="center", va="center", fontsize=6.2)
        if i < len(t["boxes"]) - 1:
            ax.annotate("", xy=(x + w + gap - 0.4, y0 + h / 2), xytext=(x + w + 0.4, y0 + h / 2),
                        arrowprops=dict(arrowstyle="-|>", color=INK2, lw=0.9, shrinkA=0, shrinkB=0))
    ax.add_patch(FancyBboxPatch((1, 8.2), 98, 5.2, boxstyle="round,pad=0.2,rounding_size=1.0", fc="#eaf2fc", ec="none"))
    ax.text(2.2, 10.8, "✓  " + t["ok"], fontsize=6.1, va="center")
    ax.add_patch(FancyBboxPatch((1, 1.0), 98, 5.2, boxstyle="round,pad=0.2,rounding_size=1.0", fc="#fbeee0", ec="none"))
    ax.text(2.2, 3.6, "✗  " + t["no"], fontsize=6.1, va="center")
    fig.savefig(HERE / f"fig5_evidence_chain_{lang}.png", dpi=300, bbox_inches="tight", pad_inches=0.04)
    plt.close(fig)


if __name__ == "__main__":
    for lang in ("en", "fr"):
        fig3(lang); fig4(lang); fig5(lang)
    print("wrote fig3, fig4, fig5 (en, fr)")
