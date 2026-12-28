"""Figures for the README and the paper (PNG 300 dpi + PDF). Usage: python figures.py ROOT"""
import os, sys
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = sys.argv[1]
OUT = os.path.join(ROOT, "out"); FIG = os.path.join(ROOT, "work", "final", "figures")
os.makedirs(FIG, exist_ok=True)
C = ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac"]  # validated categorical order
INK, INK2, GRID = "#191919", "#666666", "#e6e6e6"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10, "axes.edgecolor": INK2, "axes.labelcolor": INK,
                     "xtick.color": INK2, "ytick.color": INK2, "axes.spines.top": False, "axes.spines.right": False,
                     "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.8, "axes.axisbelow": True,
                     "legend.frameon": False})
COMPS = [("deck", "Deck", "-", "o"), ("superstructure", "Superstructure", "--", "s"), ("substructure", "Substructure", "-.", "^"),
         ("culvert", "Culvert", ":", "D"), ("channel", "Channel", "-", "v")]


def save(fig, name):
    fig.tight_layout()
    for ext in ("png", "pdf"):
        fig.savefig(os.path.join(FIG, f"{name}.{ext}"), dpi=300)
    plt.close(fig)


# 1. Good / Fair / Poor share, computed the same way every year
v = pd.read_csv(os.path.join(OUT, "validation_national.csv"))
tot = v.bs_G + v.bs_F + v.bs_P
fig, ax = plt.subplots(figsize=(7.5, 4))
for k, lab, col, ls in (("bs_G", "Good", C[0], "-"), ("bs_F", "Fair", C[1], "--"), ("bs_P", "Poor", C[2], ":")):
    s = 100 * v[k] / tot
    ax.plot(v.year, s, color=col, lw=2, ls=ls)
    ax.text(v.year.iloc[-1] + 0.4, s.iloc[-1], f"{lab} {s.iloc[-1]:.1f}%", color=INK, va="center", fontsize=9)
ax.axvline(2025.5, color=INK2, lw=1, ls=(0, (2, 2)))
ax.text(2025.2, 30, "SNBI\nformat\nfrom 2026", ha="right", va="center", color=INK2, fontsize=8)
ax.set_xlim(1991.5, 2030.5); ax.set_ylim(0, 55)
ax.set_ylabel("Share of bridges (%)")
ax.set_title("U.S. highway bridges by condition class, 1992–2026", loc="left", color=INK, fontsize=11)
save(fig, "fig1_condition_class_share")

# 2. Rating changes: (a) all pairs, (b) pairs with no new inspection (format effect only)
r = pd.read_csv(os.path.join(OUT, "rating_change_by_year.csv"))
fig, axes = plt.subplots(2, 1, figsize=(7.5, 7), sharex=True)
for ax, suffix, title, ymax in ((axes[0], "", "a  All bridges", 17), (axes[1], "_same_insp", "b  Bridges with no new inspection between the two years", 10)):
    for (c, lab, ls, mk), col in zip(COMPS, C):
        ax.plot(r.year_t1, r[f"{c}_changed_pct{suffix}"], color=col, lw=2, ls=ls, marker=mk, ms=3.5, label=lab)
    ax.axvline(2025.5, color=INK2, lw=1, ls=(0, (2, 2)))
    ax.set_ylim(0, ymax); ax.set_xlim(1992, 2027.5)
    ax.set_ylabel("Bridges with a changed rating (%)")
    ax.set_title(title, loc="left", color=INK, fontsize=10.5)
axes[0].text(2025.2, 15.5, "first SNBI year", ha="right", va="center", color=INK2, fontsize=8.5)
axes[1].text(1997.5, 9.2, "California, Oklahoma", ha="left", va="center", color=INK2, fontsize=8.5)
axes[1].text(2025.2, 5.6, "channel rating\nredefined", ha="right", va="center", color=INK2, fontsize=8.5)
axes[1].set_xlabel("Second year of the pair")
axes[1].legend(ncol=5, loc="upper center", bbox_to_anchor=(0.5, -0.2), fontsize=8.5)
save(fig, "fig2_rating_change_by_year")

# 3. Linking: previous year's bridges not found under the same number, and how they were recovered
l = pd.read_csv(os.path.join(ROOT, "work", "release", "link_summary.csv"))
l = l[l.year > 1992].copy()
prev = l.previous_year_bridges.values
l["loc"] = l.location + l.location_lookback
l["snbi"] = l.leading_zeros + l.previous_id
fig, ax = plt.subplots(figsize=(7.5, 3.8))
bottom = 0
for k, lab, col in (("loc", "Recovered by location", C[1]), ("snbi", "Recovered by SNBI rules (2026)", C[2]),
                    ("previous_year_bridges_not_found", "Not found (removed or renumbered)", C[0])):
    h = 100 * l[k].values / prev
    ax.bar(l.year, h, bottom=bottom, color=col, width=0.8, label=lab, edgecolor="white", linewidth=1)
    bottom = bottom + h
ax.set_ylim(0, 12); ax.set_ylabel("Share of previous year's bridges (%)")
ax.set_title("Bridges whose structure number changed or disappeared", loc="left", color=INK, fontsize=11)
ax.legend(ncol=3, loc="upper center", bbox_to_anchor=(0.5, -0.1), fontsize=8.5)
save(fig, "fig3_linking")

# 4. FHWA's 2025 SNBI conversion: load rating factor vs the factor computed from Items 63-66
g = pd.read_csv(os.path.join(OUT, "load_rating_check_2025.csv"))
g["group"] = g.rating_method_cg.astype(str).map(lambda m: "Rating-factor methods\n(6, 7, 8, D, E, F)" if m in list("678DEF") else "Tonnage methods\n(0-5, A, B, C)")
w = g.groupby("group").apply(lambda d: (d.median_ratio * d.bridges).sum() / d.bridges.sum(), include_groups=False)
n = g.groupby("group").bridges.sum()
fig, ax = plt.subplots(figsize=(6.5, 3.4))
ax.barh(range(len(w)), w.values, color=C[0], height=0.5)
for i, (val, cnt) in enumerate(zip(w.values, n.values)):
    ax.text(val + 0.02, i, f"{val:.2f}× ({cnt:,} bridges)", va="center", color=INK, fontsize=9)
ax.axvline(1, color=INK, lw=1.2)
ax.text(1.02, 0.5, "1.0 =\nagreement", color=INK2, fontsize=8, ha="left", va="center")
ax.set_yticks(range(len(w))); ax.set_yticklabels(w.index)
ax.set_xlim(0, 1.25); ax.grid(axis="y", visible=False)
ax.set_xlabel("FHWA's B.LR.05 ÷ factor computed from Items 65-66 (median)")
ax.set_title("Inventory load rating in FHWA's 2025 SNBI conversion", loc="left", color=INK, fontsize=11)
save(fig, "fig4_load_rating_check")

# 5. Validation: bridge count against FHWA's published totals
fig, ax = plt.subplots(figsize=(7.5, 3.4))
ax.bar(v.year, v.diff_pct, color=C[0], width=0.8, edgecolor="white", linewidth=1)
ax.axhline(0, color=INK2, lw=1)
ax.set_ylim(-0.05, 0.2); ax.set_ylabel("BridgeSpan − FHWA (% of FHWA count)")
ax.annotate("2010–2025: identical counts", xy=(2017.5, 0.004), xytext=(2017.5, 0.07), ha="center", color=INK, fontsize=9,
            arrowprops=dict(arrowstyle="-", color=INK2, lw=0.8))
ax.set_title("Bridge count compared with FHWA's published totals", loc="left", color=INK, fontsize=11)
save(fig, "fig5_validation_counts")
print(sorted(os.listdir(FIG)))
