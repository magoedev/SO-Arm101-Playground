from pathlib import Path
HERE = Path(__file__).parent
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
for f in ["/usr/share/fonts/truetype/noto/NotoSans-Regular.ttf","/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf"]:
    fm.fontManager.addfont(f)
plt.rcParams["font.family"] = "Noto Sans"
loss = [float(l.split()[1]) for l in open(HERE / "assets" / "loss.txt")]
steps = [200 * (i + 1) for i in range(len(loss))]
fig, ax = plt.subplots(figsize=(6.4, 3.6), dpi=250)
ax.plot(steps, loss, color="#257de0", lw=2, solid_capstyle="round")
ax.set_yscale("log")
ax.set_xlim(0, 41000)
ax.set_xticks([0, 10000, 20000, 30000, 40000]); ax.set_xticklabels(["0", "10k", "20k", "30k", "40k"])
ax.set_yticks([0.1, 0.3, 1, 3]); ax.set_yticklabels(["0,1", "0,3", "1", "3"])
ax.minorticks_off()
ax.grid(axis="y", color="#e7e7e7", lw=0.8); ax.set_axisbelow(True)
for s in ["top", "right", "left"]: ax.spines[s].set_visible(False)
ax.spines["bottom"].set_color("#bdbdbd")
ax.tick_params(colors="#5c5c5c", labelsize=9, length=0)
ax.set_xlabel("Trainings-Step", color="#5c5c5c", fontsize=9)
ax.set_ylabel("Loss (log)", color="#5c5c5c", fontsize=9)
ax.plot(steps[0], loss[0], "o", ms=6, color="#257de0", mec="white", mew=1.5)
ax.plot(steps[-1], loss[-1], "o", ms=6, color="#257de0", mec="white", mew=1.5)
ax.annotate(f"{loss[0]:.2f}".replace(".", ","), (steps[0], loss[0]), xytext=(8, -2), textcoords="offset points", fontsize=9, color="#1a1a1a", va="center")
ax.annotate(f"{loss[-1]:.2f}".replace(".", ","), (steps[-1], loss[-1]), xytext=(0, 10), textcoords="offset points", fontsize=9, color="#1a1a1a", ha="center")
fig.tight_layout()
fig.savefig(HERE / "assets" / "loss.png", facecolor="white")

# --- schematic: what the loss measures (illustrative, not real data) ---
import numpy as np

t = np.linspace(0, 1, 100)
human = 0.55 * np.sin(2.2 * t + 0.3) + 0.25 * t
rng = np.random.default_rng(3)
early = 0.1 + 0.35 * np.sin(9 * t + 1.0) + 0.15 * np.cumsum(rng.normal(0, 0.12, 100)) / 3
late = human + 0.03 * np.sin(14 * t)
fig, axes = plt.subplots(1, 2, figsize=(6.4, 2.5), dpi=250, sharey=True)
for ax, pred, title in [(axes[0], early, "Anfang: Modell rät"), (axes[1], late, "Nach 40.000 Schritten")]:
    ax.fill_between(t, human, pred, color="#257de0", alpha=0.15, lw=0)
    ax.plot(t, human, color="#1a1a1a", lw=2)
    ax.plot(t, pred, color="#257de0", lw=2)
    ax.set_title(title, fontsize=10, color="#1a1a1a", loc="left", fontweight="bold")
    ax.set_xticks([]); ax.set_yticks([])
    for s in ["top", "right"]: ax.spines[s].set_visible(False)
    for s in ["left", "bottom"]: ax.spines[s].set_color("#bdbdbd")
    ax.set_xlabel("die nächsten 100 Bewegungen", fontsize=8.5, color="#5c5c5c")
axes[0].set_ylabel("Gelenkwinkel", fontsize=8.5, color="#5c5c5c")
axes[0].text(0.28, human[28] + 0.1, "Mensch", fontsize=9, color="#1a1a1a", fontweight="bold", ha="right")
axes[0].text(0.97, early[97] - 0.08, "Modell", fontsize=9, color="#257de0", fontweight="bold", ha="right", va="top")
axes[0].annotate("Fläche = Fehler\n(Loss groß)", xy=(0.88, (human[88] + early[88]) / 2), xytext=(0.62, 1.05),
                 fontsize=8.5, color="#5c5c5c", ha="center", arrowprops=dict(arrowstyle="-", color="#9e9e9e", lw=0.8))
axes[1].text(0.5, -0.25, "Linien fast deckungsgleich\n(Loss klein)", fontsize=8.5, color="#5c5c5c", ha="center")
for ax in axes: ax.set_ylim(-0.75, 1.3)
fig.tight_layout()
fig.savefig(HERE / "assets" / "loss_explained.png", facecolor="white")
