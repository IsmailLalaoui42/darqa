"""Graphiques du dossier (SVG, theme clair) et du deck (PNG, theme sombre)."""
from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.ticker import FuncFormatter  # noqa: E402

from common import ACCENT, DARK, LIGHT, MOIS, fr_num  # noqa: E402
from modele import H, MONTHS, START_YEAR, compute  # noqa: E402

OUT = Path(__file__).resolve().parents[1] / "assets"
OUT.mkdir(exist_ok=True)
plt.rcParams.update({"svg.fonttype": "none", "font.family": "Segoe UI", "font.size": 9,
                     "axes.spines.top": False, "axes.spines.right": False})
MONO = "IBM Plex Mono"


def theme(dark: bool):
    t = DARK if dark else LIGHT
    ctx = "#3A4248" if dark else "#9AA3AA"  # gris de contexte (barres non mises en avant)
    return t, ctx


def frame(ax, t):
    ax.set_facecolor("none")
    for s in ("left",):
        ax.spines[s].set_visible(False)
    ax.spines["bottom"].set_color(t["line"] if t is LIGHT else "#2A3136")
    ax.spines["bottom"].set_linewidth(0.8)
    ax.tick_params(colors=t["muted"], length=0, labelsize=8)
    for lab in ax.get_xticklabels() + ax.get_yticklabels():
        lab.set_fontfamily(MONO)
    ax.grid(axis="y", color=t["line"] if t is LIGHT else "#1C2328", linewidth=0.6)
    ax.set_axisbelow(True)


def save(fig, name, dark):
    if dark:
        fig.savefig(OUT / f"{name}_dark.png", dpi=220, transparent=True)
    else:
        fig.savefig(OUT / f"{name}.svg", transparent=True)
    plt.close(fig)


def bars(name, years, values, highlight, ylabel, notes, dark, stack=None, size=(6.4, 2.9), fmt=lambda v: fr_num(v, 0)):
    t, ctx = theme(dark)
    fig, ax = plt.subplots(figsize=size)
    x = range(len(years))
    cols = [ACCENT if h else ctx for h in highlight]
    ax.bar(x, [v or 0 for v in values], width=0.56, color=[ctx] * len(values) if stack else cols, zorder=2)
    if stack:
        ax.bar(x, [s or 0 for s in stack], width=0.56, color=ACCENT, zorder=3)
    for i, v in enumerate(values):
        if v is None:
            ax.text(i, max(v2 for v2 in values if v2) * 0.04, "n. v.", ha="center", color=t["muted"], fontsize=8, fontfamily=MONO)
            continue
        ax.text(i, v + max(values_ for values_ in values if values_) * 0.025, fmt(v), ha="center", va="bottom",
                color=t["fg"], fontsize=8.5, fontfamily=MONO)
        if stack and stack[i]:
            ax.text(i, stack[i] / 2, fmt(stack[i]), ha="center", va="center", color=DARK["bg"], fontsize=8, fontfamily=MONO)
    ax.set_xticks(list(x), years)
    ax.set_ylabel(ylabel, color=t["muted"], fontsize=8, fontfamily=MONO)
    frame(ax, t)
    ax.set_ylim(0, max(v for v in values if v) * 1.16)
    if notes:
        fig.text(0.01, 0.01, notes, color=t["muted"], fontsize=7, fontfamily=MONO)
    fig.tight_layout(rect=(0, 0.05 if notes else 0, 1, 1))
    save(fig, name, dark)


def main():
    for dark in (False, True):
        # FIG : capital-risque mondial, total et part IA (Crunchbase, derniere revision publiee)
        bars("fig_vc_mondial", ["2021", "2022", "2023", "2024", "2025"], [681, 462, 304, 328, 425],
             [False] * 5, "Md$ levés", "Gris : total · orange : startups d'IA (non isolé avant 2023 sur une base comparable). Crunchbase News.",
             dark, stack=[None, None, 55.6, 114, 211])
        # FIG : capital-risque cybersecurite (Crunchbase)
        bars("fig_vc_cyber", ["2021", "2022", "2023", "2024", "2025"], [21.8, 17, 8.1, 11.6, 18],
             [False, False, False, False, True], "Md$ levés", "Crunchbase News (janv. 2022, janv. 2025, janv. 2026). 2024 : chiffre publié en janv. 2025.",
             dark, fmt=lambda v: fr_num(v, 1))
        # FIG : levees des startups marocaines (Partech)
        bars("fig_vc_maroc", ["2021", "2022", "2023", "2024", "2025"], [33, None, 93, 82, 80],
             [False, False, False, False, True], "M$ levés", "Partech Africa (equity + dette). 2022 non vérifié à la source ; 2023 inclut 62 M$ pour CashPlus.",
             dark)
        # FIG : etude DMARC, 57 grandes organisations marocaines
        t, ctx = theme(dark)
        cats = ["Aucune politique DMARC", "DMARC p=none (observation)", "DMARC p=quarantine", "DMARC p=reject"]
        vals = [18, 14, 10, 15]
        fig, ax = plt.subplots(figsize=(6.4, 2.3))
        y = list(range(len(cats)))[::-1]
        ax.barh(y, vals, height=0.55, color=[ACCENT, ACCENT, ctx, ctx], zorder=2)
        for yy, v in zip(y, vals):
            ax.text(v + 0.4, yy, f"{v}  ·  {fr_num(100 * v / 57, 1)} %", va="center", color=t["fg"], fontsize=8.5, fontfamily=MONO)
        ax.set_yticks(y, cats)
        for lab in ax.get_yticklabels():
            lab.set_color(t["fg"]); lab.set_fontsize(8.5)
        ax.set_xlim(0, 25)
        ax.set_xticks([])
        ax.spines["bottom"].set_visible(False)
        ax.spines["left"].set_visible(False)
        ax.tick_params(length=0)
        fig.text(0.01, 0.02, "Orange : usurpation possible (56,1 %). Mesure DNS-over-HTTPS du 07/12/2026, n = 57 domaines.",
                 color=t["muted"], fontsize=7, fontfamily=MONO)
        fig.tight_layout(rect=(0, 0.07, 1, 1))
        save(fig, "fig_dmarc", dark)
        # FIG : tresorerie et chiffre d'affaires mensuels
        r = compute()["rows"]
        fig, ax = plt.subplots(figsize=(6.4, 2.8))
        xs = list(range(1, MONTHS + 1))
        ax.plot(xs, [v / 1000 for v in r["tresorerie"]], color=ACCENT, linewidth=2, zorder=3)
        ax.plot(xs, [v / 1000 for v in r["ca"]], color=t["fg"], linewidth=1.2, zorder=3)
        ax.axhline(0, color=t["muted"], linewidth=0.6)
        ax.text(36.6, r["tresorerie"][-1] / 1000, "Trésorerie", color=t["fg"], fontsize=8, va="center")
        ax.text(36.6, r["ca"][-1] / 1000, "CA mensuel", color=t["fg"], fontsize=8, va="center")
        for m, lab in ((4, "Tech Start"), (10, "Seed"), (12, "Innov Risk")):
            v = r["tresorerie"][m - 1] / 1000
            ax.plot([m], [v], "o", color=ACCENT, markersize=5, markeredgecolor=t["bg"], markeredgewidth=1.5, zorder=4)
            ax.annotate(lab, (m, v), xytext=(0, 9), textcoords="offset points", ha="center", fontsize=7.5,
                        color=t["muted"], fontfamily=MONO)
        ax.set_xticks([1, 7, 13, 19, 25, 31, 36], [f"{MOIS[(m - 1) % 12]} {str(START_YEAR + (m - 1) // 12)[2:]}" for m in (1, 7, 13, 19, 25, 31, 36)])
        ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: fr_num(v, 0)))
        ax.set_ylabel("milliers de MAD", color=t["muted"], fontsize=8, fontfamily=MONO)
        ax.set_xlim(0.5, 41)
        frame(ax, t)
        fig.tight_layout()
        save(fig, "fig_tresorerie", dark)
    print("ok", sorted(p.name for p in OUT.glob("fig_*")))


if __name__ == "__main__":
    main()
