"""Draw Figure 1 (EN and FR): pillars and the four-role loop. Needs matplotlib only.

Usage: python3 -I paper/figures/make_fig1.py
Drawn at the printed width (17 cm), so the font sizes below are the sizes on paper.
"""
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch  # noqa: E402

HERE = Path(__file__).resolve().parent
INK, MUTED = "#1c2430", "#566070"
C = dict(blue="#2a5db0", green="#1a7f5a", purple="#6a3fb5", orange="#b85c00", red="#b3261e", teal="#0b6fa4",
         slate="#3d4a5c")

TXT = {
    "en": dict(
        pillars="Three technical pillars",
        loop="One closed review loop, four roles",
        p=[("1. OrgaBench", "benchmarks without leakage",
            ["split by donor, lineage, cohort", "scaling fitted on features only", "a trivial baseline in every table",
             "controls and nulls reported"]),
           ("2. OrgaCell", "geometry of real tissue",
            ["spatial graphs on public slides", "persistent homology", "optimal transport between tissues",
             "platform-matched controls"]),
           ("3. Lean 4 core", "statements a machine checks",
            ["one statement, one honest name", "searched in Mathlib before proof", "no sorry, standard axioms only",
             "compiled again by the reviewer"])],
        r=[("A. Builder", "full context (\"elephant\")",
            ["reads every past review", "writes code, data and text", "runs the mechanical gates"]),
           ("B. Critic", "no context (\"goldfish\")",
            ["sees only the diff and data", "four hostile readings", "before anything is pushed"]),
           ("C. Reviewer", "recomputes at source",
            ["re-derives every headline", "compiles the Lean files", "writes numbered instructions"]),
           ("D. Human owner", "decides",
            ["thresholds and policy", "what is merged or published", "no verdict by an agent"])],
        back="numbered instructions return to the builder;\nthe next package must answer them",
    ),
    "fr": dict(
        pillars="Trois piliers techniques",
        loop="Une boucle de revue fermée, quatre rôles",
        p=[("1. OrgaBench", "bancs d'essai sans fuite",
            ["découpage par donneur, lignée, cohorte", "normalisation sur les variables seules",
             "une référence triviale dans chaque table", "contrôles et nuls rapportés"]),
           ("2. OrgaCell", "géométrie du tissu réel",
            ["graphes spatiaux sur lames publiques", "homologie persistante", "transport optimal entre tissus",
             "contrôles appariés par plateforme"]),
           ("3. Noyau Lean 4", "des énoncés vérifiés par machine",
            ["un énoncé, un nom honnête", "cherché dans Mathlib avant la preuve", "aucun sorry, axiomes standards",
             "recompilé par le relecteur"])],
        r=[("A. Constructeur", "contexte complet (« éléphant »)",
            ["lit toutes les revues passées", "écrit code, données et texte", "exécute les portes mécaniques"]),
           ("B. Critique", "sans contexte (« poisson rouge »)",
            ["ne voit que le diff et les données", "quatre lectures hostiles", "avant tout envoi"]),
           ("C. Relecteur", "recalcule à la source",
            ["recalcule chaque chiffre clé", "compile les fichiers Lean", "écrit des instructions numérotées"]),
           ("D. Responsable humain", "décide",
            ["seuils et règles", "ce qui est fusionné ou publié", "aucun verdict par un agent"])],
        back="les instructions numérotées reviennent au constructeur ;\nle paquet suivant doit y répondre",
    ),
}


def box(ax, x, y, w, h, color, title, sub, lines, fs=9.2):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.0,rounding_size=0.12", fc="white", ec=color,
                                lw=1.8))
    ax.text(x + w / 2, y + h - 0.27, title, ha="center", va="center", fontsize=11.5, fontweight="bold", color=color)
    ax.text(x + w / 2, y + h - 0.55, sub, ha="center", va="center", fontsize=9.2, style="italic", color=MUTED)
    for i, s in enumerate(lines):
        ax.text(x + 0.14, y + h - 0.95 - i * 0.30, "• " + s, ha="left", va="center", fontsize=fs, color=INK)


def arrow(ax, a, b, color=INK, rad=0.0, lw=2.0):
    ax.add_patch(FancyArrowPatch(a, b, arrowstyle="-|>", mutation_scale=16, lw=lw, color=color,
                                 connectionstyle=f"arc3,rad={rad}"))


def draw(lang):
    t = TXT[lang]
    fig, ax = plt.subplots(figsize=(6.9, 9.3))
    ax.set_xlim(0, 6.9)
    ax.set_ylim(0, 9.3)
    ax.axis("off")
    ax.text(0.1, 9.08, t["pillars"], fontsize=12.5, fontweight="bold", color=INK, va="center")
    # pillars: full-width rows, text at reading size
    cols = [C["blue"], C["green"], C["purple"]]
    for i, (title, sub, lines) in enumerate(t["p"]):
        x = 0.1 + i * 2.27
        ax.add_patch(FancyBboxPatch((x, 5.55), 2.16, 3.25, boxstyle="round,pad=0.0,rounding_size=0.12", fc="white",
                                    ec=cols[i], lw=1.8))
        ax.text(x + 1.08, 8.5, title, ha="center", va="center", fontsize=11.5, fontweight="bold", color=cols[i])
        sw = sub.split()
        half = (len(sw) + 1) // 2
        sub2 = sub if len(sub) <= 22 else " ".join(sw[:half]) + "\n" + " ".join(sw[half:])
        ax.text(x + 1.08, 8.16, sub2, ha="center", va="center", fontsize=8.8, style="italic", color=MUTED,
                linespacing=1.1)
        for j, s in enumerate(lines):
            words, cur, out = s.split(), "", []
            for wd in words:
                if len(cur) + len(wd) + 1 > 21:
                    out.append(cur)
                    cur = wd
                else:
                    cur = (cur + " " + wd).strip()
            out.append(cur)
            ax.text(x + 0.13, 7.6 - j * 0.56, "• " + "\n  ".join(out), ha="left", va="center", fontsize=9.0,
                    color=INK, linespacing=1.15)
        arrow(ax, (x + 1.08, 5.52), (x + 1.08, 5.08), color=MUTED, lw=1.4)
    ax.text(0.1, 4.86, t["loop"], fontsize=12.5, fontweight="bold", color=INK, va="center")
    pos = [(0.1, 2.75), (3.7, 2.75), (3.7, 0.62), (0.1, 0.62)]
    rc = [C["orange"], C["red"], C["teal"], C["slate"]]
    for (x, y), col, (title, sub, lines) in zip(pos, rc, t["r"]):
        box(ax, x, y, 3.1, 1.85, col, title, sub, lines)
    arrow(ax, (3.22, 3.75), (3.69, 3.75))            # A -> B
    arrow(ax, (5.6, 2.74), (5.6, 2.48))          # B -> C
    arrow(ax, (3.69, 1.3), (3.22, 1.3))            # C -> D
    arrow(ax, (4.3, 2.48), (2.6, 2.74), color=C["teal"], rad=0.0, lw=2.4)   # C -> A feedback
    ax.text(3.45, 0.28, t["back"], ha="center", va="center", fontsize=9.0, color=C["teal"], fontweight="bold",
            linespacing=1.2)
    out = HERE / f"fig1_organon_architecture_{lang}.png"
    fig.savefig(out, dpi=300, bbox_inches="tight", pad_inches=0.05)
    plt.close(fig)
    print("wrote", out.name)


if __name__ == "__main__":
    for lang in ("en", "fr"):
        draw(lang)
