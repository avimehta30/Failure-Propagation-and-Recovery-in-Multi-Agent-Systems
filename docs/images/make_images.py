"""Draw the README charts. The numbers are the ones in results/phase2/summary.md and
results/phase2_later/summary.md (accidental faults; counts of runs). Run: python docs/images/make_images.py"""
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

OUT = Path(__file__).parent
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10, "axes.spines.top": False,
                     "axes.spines.right": False, "axes.edgecolor": "#8a97a5", "axes.labelcolor": "#14212f",
                     "xtick.color": "#14212f", "ytick.color": "#51606f", "axes.grid": True, "axes.axisbelow": True,
                     "grid.color": "#e3e9ef", "grid.linewidth": .8})
INK = "#14212f"
STAGES = ["research", "planning", "execution"]
STAGE_COLOR = {"research": "#a9c4d6", "planning": "#4f87a8", "execution": "#17445f"}

# 1. how often a fault spread (spread runs, runs) per kind and stage
spread = {"Wrong result": [(12, 30), (22, 30), (28, 30)], "Outdated file": [(5, 15), (3, 15), (3, 15)],
          "Timeout": [(3, 24), (2, 24), (1, 21)], "Malicious comment": [(0, 12), (0, 12), (0, 12)]}
fig, ax = plt.subplots(figsize=(8, 3.6))
w = .26
for i, st in enumerate(STAGES):
    xs = [k + (i - 1) * w for k in range(4)]
    ys = [100 * v[i][0] / v[i][1] for v in spread.values()]
    ax.bar(xs, ys, w * .92, color=STAGE_COLOR[st], label=st, zorder=3)
    for x, y, v in zip(xs, ys, spread.values()):
        ax.text(x, y + 2, f"{v[i][0]}/{v[i][1]}", ha="center", fontsize=8, color=INK)
ax.set_xticks(range(4)); ax.set_xticklabels(spread.keys()); ax.set_ylim(0, 108)
ax.set_ylabel("% of runs where the fault spread"); ax.grid(axis="x", visible=False)
ax.legend(title="stage where the fault is injected", frameon=False, ncol=3, loc="upper right", fontsize=9, title_fontsize=9)
ax.set_title("A wrong result spreads more the later it enters", loc="left", fontsize=12, fontweight="bold", color=INK)
fig.tight_layout(); fig.savefig(OUT / "spread.png", dpi=170); plt.close(fig)

# 2 + 3. pass rate and recovery cost per stage
methods = ["No recovery", "Full restart", "Always verify", "Selective"]
colors = ["#b0b7bf", "#d98b2b", "#5aa0c8", "#1b8a6b"]
cases = {"research": 69, "planning": 69, "execution": 66}
passed = {"research": [41, 53, 53, 58], "planning": [34, 54, 52, 54], "execution": [14, 50, 41, 49]}
fig, ax = plt.subplots(figsize=(8, 3.6))
w = .2
for j, m in enumerate(methods):
    xs = [k + (j - 1.5) * w for k in range(3)]
    ys = [100 * passed[s][j] / cases[s] for s in STAGES]
    ax.bar(xs, ys, w * .92, color=colors[j], label=m, zorder=3)
    for x, y, s in zip(xs, ys, STAGES):
        ax.text(x, y + 2, str(passed[s][j]), ha="center", fontsize=8, color=INK)
ax.set_xticks(range(3)); ax.set_xticklabels([f"{s} stage\n({cases[s]} faulty runs)" for s in STAGES])
ax.set_ylim(0, 112); ax.set_ylabel("% of runs that pass after recovery"); ax.grid(axis="x", visible=False)
ax.legend(frameon=False, ncol=4, loc="upper center", fontsize=9)
ax.set_title("Selective recovery fixes about as many runs as a full restart", loc="left", fontsize=12, fontweight="bold", color=INK)
fig.tight_layout(); fig.savefig(OUT / "pass_rate.png", dpi=170); plt.close(fig)

tokens = {"research": [59.5, 138.5, 48.7], "planning": [59.7, 130.8, 24.3], "execution": [62.4, 137.7, 14.3]}
fig, ax = plt.subplots(figsize=(8, 3.6))
w = .26
for j, m in enumerate(methods[1:]):
    xs = [k + (j - 1) * w for k in range(3)]
    ys = [tokens[s][j] for s in STAGES]
    ax.bar(xs, ys, w * .92, color=colors[j + 1], label=m, zorder=3)
    for x, y in zip(xs, ys):
        ax.text(x, y + 2.5, f"{y:.0f}k", ha="center", fontsize=8, color=INK)
ax.set_xticks(range(3)); ax.set_xticklabels([f"{s} stage" for s in STAGES]); ax.set_ylim(0, 160)
ax.set_ylabel("model tokens per fault case (thousands)"); ax.grid(axis="x", visible=False)
ax.legend(frameon=False, ncol=3, loc="upper right", fontsize=9)
ax.set_title("The later the fault, the more selective recovery saves", loc="left", fontsize=12, fontweight="bold", color=INK)
fig.tight_layout(); fig.savefig(OUT / "tokens.png", dpi=170); plt.close(fig)
