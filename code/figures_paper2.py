"""Figures of the inspection intervals and of the two bridge histories (PNG 300 dpi + PDF). Usage: python figures_paper2.py ROOT
Needs the outputs of inspection_intervals.py and case_histories.py in ROOT/out/paper/."""
import os, sys
import numpy as np, pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = sys.argv[1]
FIG = os.path.join(ROOT, "work", "final", "figures"); P = os.path.join(ROOT, "out", "paper")
os.makedirs(FIG, exist_ok=True)
C = ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac"]
INK, INK2, GRID = "#191919", "#666666", "#e6e6e6"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10, "axes.edgecolor": INK2, "axes.labelcolor": INK, "xtick.color": INK2, "ytick.color": INK2,
                     "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.8, "axes.axisbelow": True,
                     "legend.frameon": False})


def save(fig, name):
    for ext in ("png", "pdf"):
        fig.savefig(os.path.join(FIG, f"{name}.{ext}"), dpi=300, bbox_inches="tight")
    plt.close(fig)


# Fig. 9  Intervals between successive routine inspections
t = pd.read_csv(os.path.join(P, "inspection_intervals_by_period.csv"), index_col=0).loc[["1993-2004", "2005-2014", "2015-2025"]]
c = pd.read_csv(os.path.join(P, "inspection_intervals_by_condition.csv"))
bands = [("pct_<=12", "12 or less", "#1b5fb8"), ("pct_13-24", "13–24", "#9cc3f2"), ("pct_25-27", "25–27", "#f9c7a3"), ("pct_28-48", "28–48", "#f47230"), ("pct_>48", "more than 48", "#8f3207")]
fig, axes = plt.subplots(1, 2, figsize=(7.5, 3.3), gridspec_kw={"width_ratios": [1.25, 1]})
ax = axes[0]; y = np.arange(len(t))[::-1]; left = np.zeros(len(t))
for col, lab, colr in bands:
    v = t[col].values
    ax.barh(y, v, left=left, height=0.58, color=colr, edgecolor="white", linewidth=1.5, label=lab)
    for yi, vi, li in zip(y, v, left):
        if vi >= 7:
            ax.text(li + vi / 2, yi, f"{vi:.0f}", ha="center", va="center", fontsize=8.5, color="white" if colr in ("#1b5fb8", "#f47230", "#8f3207") else INK)
    left += v
ax.set_yticks(y); ax.set_yticklabels([s.replace("-", "–") for s in t.index]); ax.set_xlim(0, 100); ax.grid(axis="y", visible=False)
ax.set_xlabel("Intervals (%)"); ax.set_title("(a) Months since the previous routine inspection", loc="left", fontsize=10, color=INK)
ax.legend(ncol=5, fontsize=7.6, loc="upper center", bbox_to_anchor=(0.5, -0.24), handlelength=1.0, columnspacing=0.9, handletextpad=0.4)
ax = axes[1]; per = ["1993-2004", "2005-2014", "2015-2025"]; x = np.arange(3)
for k, lab, colr, ls, mk in (("P", "Poor", C[1], "-", "s"), ("F", "Fair", C[3], "--", "o"), ("G", "Good", C[0], "-.", "^")):
    v = [float(c[(c.period == p) & (c.prev_class == k)]["pct_<=12"].iloc[0]) for p in per]
    ax.plot(x, v, ls, color=colr, marker=mk, lw=2, ms=6)
    ax.text(2.1, v[-1] + {"P": 0, "F": 1.6, "G": -1.6}[k], f"{lab} {v[-1]:.0f}%", va="center", fontsize=8.8, color=INK)
ax.set_xticks(x); ax.set_xticklabels([p.replace("-", "–\n") for p in per], fontsize=8.6); ax.set_xlim(-0.25, 3.1); ax.set_ylim(0, 45)
ax.set_ylabel("Within 12 months (%)"); ax.set_title("(b) Inspected again within 12 months", loc="left", fontsize=10, color=INK)
fig.tight_layout(w_pad=2.0)
save(fig, "fig9_inspection_intervals")

# Fig. 10  Reported histories of two bridges
h = pd.read_csv(os.path.join(P, "case_histories.csv"))
cases = [("27:9340", "(a) I-35W bridge, Minneapolis (collapsed 1 August 2007)", 2007.58), ("42:027301000030330", "(b) Fern Hollow Bridge, Pittsburgh (collapsed 28 January 2022)", 2022.08)]
fig, axes = plt.subplots(2, 1, figsize=(7.5, 5.4), sharex=True)
for ax, (uid, title, tc) in zip(axes, cases):
    g = h[h.bridge_uid == uid].sort_values("year")
    ax.axhspan(1.5, 4.5, color="#f47230", alpha=0.10, lw=0)
    ax.text(1991.7, 2.0, "Poor condition (lowest rating 4 or less)", fontsize=8.2, color="#8f3207", va="center")
    for col, lab, colr, ls, mk, off in (("deck", "Deck", C[0], "-", "o", 0.07), ("superstructure", "Superstructure", C[1], "--", "s", 0.0), ("substructure", "Substructure", C[2], "-.", "^", -0.07)):
        ax.plot(g.year, pd.to_numeric(g[col], errors="coerce") + off, ls, color=colr, marker=mk, lw=1.8, ms=4.5, label=lab)
    ax.axvline(tc, color=INK, lw=1.2, ls=":"); ax.text(tc - 0.3, 8.25, "collapse", ha="right", va="center", fontsize=8.5, color=INK)
    if uid.startswith("42"):
        ax.annotate("bridge number changed,\nhistory joined by location", xy=(2011, 5.07), xytext=(2003.2, 7.55), fontsize=8.2, color=INK2, arrowprops=dict(arrowstyle="-", color=INK2, lw=0.8))
    else:
        ax.annotate("no ratings in the 1999 file", xy=(1999, 5.0), xytext=(1999, 7.3), fontsize=8.2, color=INK2, ha="center", arrowprops=dict(arrowstyle="-", color=INK2, lw=0.8))
    ax.set_ylim(1.5, 8.7); ax.set_yticks(range(2, 9)); ax.set_xlim(1991.4, 2023.2); ax.set_ylabel("Condition rating"); ax.set_title(title, loc="left", fontsize=10, color=INK)
axes[1].set_xlabel("Year of the inventory file")
axes[0].legend(ncol=3, fontsize=8.6, loc="upper right", bbox_to_anchor=(1.0, 0.86))
fig.tight_layout(h_pad=1.2)
save(fig, "fig10_case_histories")
print("done")
