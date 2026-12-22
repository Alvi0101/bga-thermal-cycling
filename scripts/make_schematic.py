"""
Schematic of the BGA package, drawn to scale from the model dimensions (mm).

Output: figures/schematic.png

    python scripts/make_schematic.py
"""

import math
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Circle, Polygon, Rectangle

OUT = Path(__file__).resolve().parent.parent / "figures" / "schematic.png"

# ---- Model dimensions (mm), heights measured from the bottom of the board
T_PCB, T_LAYER, BALL_H = 0.72, 0.02, 0.21
Y_MASK = T_PCB
Y_BALL = Y_MASK + T_LAYER
Y_PKG = Y_BALL + BALL_H
Y_DIE = Y_PKG + T_LAYER
R_PAD, SLICE = 0.07, 0.025
R_BALL = math.hypot(R_PAD, BALL_H / 2)      # sphere cut flat where it meets the pads
BALLS = (-0.675, -0.225, 0.225, 0.675)      # 4 x 4 grid, 0.45 pitch

PCB, MASK, PAD, SOLDER = "#c9ced3", "#7fae8d", "#e8b923", "#9aa7b5"
LAYER, POLY, DIE, MOLD = "#d1495b", "#b98b5e", "#5b8db8", "#4a5058"
INK, ACCENT = "#22262a", "#d1495b"
EDGE = dict(edgecolor=INK, linewidth=0.6)


def ball(x, y0, y1):
    """Outline of the ball between two heights."""
    mid = Y_BALL + BALL_H / 2
    ys = [y0 + (y1 - y0) * i / 60 for i in range(61)]
    r = [math.sqrt(R_BALL**2 - (y - mid) ** 2) for y in ys]
    return [(x + a, y) for a, y in zip(r, ys)] + [(x - a, y) for a, y in zip(r[::-1], ys[::-1])]


def section(ax, x0, x1):
    """Cut through the outer row of balls."""
    ax.add_patch(Rectangle((x0, 0), x1 - x0, T_PCB, facecolor=PCB, **EDGE))
    ax.add_patch(Rectangle((x0, Y_MASK), x1 - x0, T_LAYER, facecolor=MASK, **EDGE))
    ax.add_patch(Rectangle((-1, Y_PKG), 2, 0.4, facecolor=MOLD, **EDGE))
    ax.add_patch(Rectangle((-0.9, Y_DIE), 1.8, 0.25, facecolor=DIE, **EDGE))
    ax.add_patch(Rectangle((-0.9, Y_PKG), 1.8, T_LAYER, facecolor=POLY, **EDGE))
    for x in BALLS:
        for y in (Y_MASK, Y_PKG):
            ax.add_patch(Rectangle((x - R_PAD, y), 2 * R_PAD, T_LAYER, facecolor=PAD, **EDGE))
        ax.add_patch(Polygon(ball(x, Y_BALL, Y_PKG), facecolor=SOLDER, **EDGE))
    ax.add_patch(Polygon(ball(BALLS[-1], Y_PKG - SLICE, Y_PKG), facecolor=LAYER, **EDGE))


def label(ax, text, xy, xytext, **kw):
    ax.annotate(text, xy, xytext=xytext, fontsize=9.5, color=INK, va="center",
                arrowprops=dict(arrowstyle="-", color=INK, lw=0.7, shrinkA=2, shrinkB=0), **kw)
    ax.plot(*xy, "o", ms=2.6, color=INK, zorder=10)


def dimension(ax, x0, x1, y, text, below=True, color=INK):
    ax.annotate("", (x0, y), (x1, y), arrowprops=dict(arrowstyle="<->", color=color, lw=0.9,
                                                     shrinkA=0, shrinkB=0))
    ax.text((x0 + x1) / 2, y + (-0.042 if below else 0.03) * abs(ax.get_ylim()[1] - ax.get_ylim()[0]),
            text, ha="center", va="center", fontsize=9, color=color)


fig = plt.figure(figsize=(10, 7.6), layout="constrained")
grid = fig.add_gridspec(2, 2, height_ratios=[1.05, 1])
title = dict(loc="left", fontsize=11, fontweight="bold", color=INK)

# ---- (a) cross-section
ax = fig.add_subplot(grid[0, :])
ax.set_xlim(-2.45, 2.45)
ax.set_ylim(-0.05, 1.6)
section(ax, -1.4, 1.4)
label(ax, "Mold compound\n2 × 2 × 0.4 mm", (-0.5, 1.29), (-1.55, 1.48), ha="right")
label(ax, "Copper pads\nradius 0.07 mm, 0.02 mm thick", (-0.675, Y_PKG + 0.01), (-1.55, 1.12), ha="right")
label(ax, "Solder balls\n0.21 mm tall", (-0.76, 0.84), (-1.55, 0.80), ha="right")
label(ax, "Silicon die\n1.8 × 1.8 × 0.25 mm", (0.5, 1.12), (1.55, 1.48), ha="left")
label(ax, "Polyimide layer\n1.8 × 1.8 × 0.02 mm", (0.45, Y_PKG + 0.01), (1.55, 1.18), ha="left")
label(ax, "Solder mask\n16 × 16 × 0.02 mm", (1.15, Y_MASK + 0.01), (1.55, 0.86), ha="left")
label(ax, "Circuit board (PCB)\n16 × 16 × 0.72 mm", (1.2, 0.35), (1.55, 0.35), ha="left")
for x in BALLS[:2]:
    ax.plot([x, x], [0.5, Y_MASK], color=INK, lw=0.6, ls=":")
dimension(ax, BALLS[0], BALLS[1], 0.54, "0.45 mm pitch")
ax.set_title("(a) Cross-section through the outer row of solder balls (board edges cut off)", **title)

# ---- (b) board from above
ax = fig.add_subplot(grid[1, 0])
ax.set_xlim(-10.5, 10.5)
ax.set_ylim(-9.6, 9.4)
ax.add_patch(Rectangle((-8, -8), 16, 16, facecolor=MASK, alpha=0.45, **EDGE))
ax.add_patch(Rectangle((0, 0), 8, 8, facecolor=ACCENT, alpha=0.22, edgecolor=ACCENT, linewidth=1.4))
ax.add_patch(Rectangle((-1, -1), 2, 2, facecolor=MOLD, **EDGE))
ax.plot([-8.8, 8.8], [0, 0], color=INK, lw=0.8, ls="-.")
ax.plot([0, 0], [-8.8, 8.8], color=INK, lw=0.8, ls="-.")
ax.text(4.3, 5.2, "Modeled quarter\n8 × 8 mm", ha="center", va="center", fontsize=9.5, color="#9c2f3f")
label(ax, "Package\n2 × 2 mm", (-0.7, 0.7), (-4.4, 4.6), ha="center")
ax.text(-4.4, -4.6, "Symmetry planes\n(dash-dot lines)", ha="center", va="center", fontsize=9, color=INK)
dimension(ax, -8, 8, -8.75, "")
ax.text(4.6, -8.75, "16 mm", ha="center", va="center", fontsize=9, color=INK,
        bbox=dict(facecolor="white", edgecolor="none", pad=1.5))
ax.set_title("(b) Board from above", **title)

# ---- (c) corner ball
ax = fig.add_subplot(grid[1, 1])
ax.set_xlim(0.40, 1.22)
ax.set_ylim(0.655, 1.035)
section(ax, -1.4, 1.4)
label(ax, "25 µm layer where\ndamage is measured", (0.735, Y_PKG - SLICE / 2), (0.93, 0.895), ha="left")
label(ax, "Corner solder ball", (0.76, 0.82), (0.93, 0.82), ha="left")
label(ax, "Copper pad", (0.72, Y_MASK + 0.01), (0.93, 0.775), ha="left")
ax.text(0.675, 0.688, "Board", ha="center", va="center", fontsize=9.5, color=INK)
ax.text(0.60, 1.003, "Die", ha="center", va="center", fontsize=9.5, color="white")
ax.text(0.95, 1.003, "Mold", ha="center", va="center", fontsize=9.5, color="white")
ax.set_title("(c) Critical corner ball", **title)

for ax in fig.axes:
    ax.set_aspect("equal")
    ax.axis("off")
fig.savefig(OUT, dpi=200, facecolor="white")
print("Saved", OUT)
