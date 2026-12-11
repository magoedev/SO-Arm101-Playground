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
