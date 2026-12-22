#!/usr/bin/env python3
"""
Figures for the BGA thermal cycling study.

Inputs (data/):
  <case>/<case>_{total_def,ydef,solder_stress,shear_stress,shear_strain}_time.txt
      ANSYS Mechanical tabular exports: row, time, minimum, maximum, average.
  plastic_work.csv
      Plastic work per cycle in the corner solder layer, from apdl/plastic_work.apdl.

Outputs (figures/):
  profile.png         thermal cycle
  histories.png       maximum total deformation, Y-deformation and solder stress against time
  joint_response.png  corner layer shear stress and strain against time, and the loop (baseline)
  cte_effect.png      plastic work against PCB CTE, and the cycle 3 loops of the three cases

    python scripts/make_plots.py
"""

from __future__ import annotations

import csv
import shutil
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib as mpl
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter, MultipleLocator
import numpy as np


# =====================================================================
# ▛▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▜
# ▌                   USER-EDITABLE CONFIG                             ▐
# ▙▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▟
# =====================================================================

# ---- Paths (relative to the project root) ---------------------------
ROOT        = Path(__file__).resolve().parent.parent
DATA        = ROOT / "data"
OUT_DIR     = ROOT / "figures"
BASELINE    = "18ppm"                                  # case shown in joint_response.png

# ---- Cases: folder name -> (PCB CTE in 1e-6/C, legend label) -------
CASES = {
    "14ppm": (14.0, r"A, $1.4\times10^{-5}$ $^{\circ}$C$^{-1}$"),
    "18ppm": (18.0, r"B, $1.8\times10^{-5}$ $^{\circ}$C$^{-1}$"),
    "22ppm": (22.0, r"C, $2.2\times10^{-5}$ $^{\circ}$C$^{-1}$"),
}

# ---- Thermal cycle --------------------------------------------------
CYCLE       = 4200.0                   # s: 300 heat ramp + 1800 hot dwell + 300 cool ramp + 1800 cold dwell
STEP_ENDS   = [300, 2100, 2400, 4200]  # step ends within a cycle
T_LOW, T_HIGH = -40.0, 125.0

# ---- Figure size + margins ------------------------------------------
FIG_W_IN    = 6.5       # figure width (inches) = the report's text width, so the
                        # figures print at 100% and the font sizes below are true sizes
H_PROFILE   = 2.2       # heights (inches)
H_HISTORY   = 6.2
H_JOINT     = 3.2
H_CTE       = 3.0
DPI         = 250       # export DPI

# ---- Labels ---------------------------------------------------------
XLABEL_TIME = r"Time $t$ (s)"
LBL_TEMP    = r"Temperature $T$ ($^{\circ}$C)"
LBL_TOTDEF  = r"Max.\ total def.\ (mm)"
LBL_YDEF    = r"Max.\ $Y$-def.\ (mm)"
LBL_STRESS  = r"Max.\ $\sigma_{\mathrm{eq}}$, solder (MPa)"
LBL_TAU     = r"$\tau_d$ (MPa)"
LBL_GAMMA   = r"$\gamma_d$ (\%)"
LBL_CTE     = r"PCB CTE ($10^{-5}$ $^{\circ}$C$^{-1}$)"
LBL_DW      = r"$\Delta W_{\mathrm{avg}}$, cycle 3 (MPa)"
FS_XLABEL   = 11        # = the report's 11 pt body text
FS_YLABEL   = 11
FS_TICK     = 10
FS_LEGEND   = 10
FS_PANEL    = 11        # (a), (b), (c) panel tags

# ---- Colors (the report's palette) ----------------------------------
BLUE, ORANGE, AQUA = "#2a78d6", "#eb6834", "#1baf7a"
MUTED       = "#898781"
COLOR_CASE  = {"14ppm": BLUE, "18ppm": ORANGE, "22ppm": AQUA}
COLOR_TEMP  = "k"

# ---- Line/marker styles ---------------------------------------------
# Style tuples: (color, linestyle, linewidth, marker, markersize)
STYLE_TEMP      = (COLOR_TEMP, "-",  1.2, "o", 4)
STYLE_CYCLE1    = (MUTED,      "--", 1.0, "",  0)    # baseline loop, cycle 1
STYLE_CYCLE2    = (MUTED,      "-",  1.0, "",  0)    # cycle 2
STYLE_CYCLE3    = (BLUE,       "-",  1.6, "",  0)    # cycle 3, the one used
STYLE_DW        = (BLUE,       "-",  1.2, "o", 7)

# ---- Legend placement -----------------------------------------------
LEGEND_HANDLELEN  = 2.2
LEGEND_FRAMEALPHA = 0.9

# ---- Grid + font ----------------------------------------------------
GRID_ON        = False
GRID_LINESTYLE = ":"
GRID_LINEWIDTH = 0.6
GRID_ALPHA     = 0.7
FONT_FAMILY    = "serif"
FONT_SERIF     = ["Computer Modern", "DejaVu Serif"]
MATHTEXT_FONT  = "cm"

# =====================================================================
# ▛▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▜
# ▌                   END CONFIG — implementation below                ▐
# ▙▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▟
# =====================================================================


# --------------------------------------------------------------------
# LaTeX auto-detect + style setup
# --------------------------------------------------------------------
def _latex_available() -> bool:
    return shutil.which("latex") is not None and shutil.which("dvipng") is not None


USETEX = _latex_available()
plt.style.use("classic")
mpl.rcParams["font.family"]      = FONT_FAMILY
mpl.rcParams["font.serif"]       = FONT_SERIF
mpl.rcParams["text.usetex"]      = USETEX
mpl.rcParams["mathtext.fontset"] = MATHTEXT_FONT
mpl.rcParams["savefig.facecolor"] = "white"
mpl.rcParams["figure.facecolor"]  = "white"
if not USETEX:                       # mathtext cannot read LaTeX spacing/escape commands
    for name in [k for k in globals() if k.startswith(("LBL_", "XLABEL_"))]:
        globals()[name] = globals()[name].replace(r"\ ", " ").replace(r"\%", "%")


# --------------------------------------------------------------------
# Data readers
# --------------------------------------------------------------------
def read_export(case: str, quantity: str) -> dict[str, np.ndarray]:
    """Columns of a Mechanical Tabular Data export: t, min, max, avg."""
    rows = []
    for line in (DATA / case / f"{case}_{quantity}_time.txt").read_text(encoding="utf-8-sig").splitlines()[1:]:
        cols = [c for c in line.strip().split("\t") if c != ""]
        if len(cols) >= 5:
            rows.append([float(c) for c in cols[1:5]])
    a = np.asarray(rows)
    return {"t": a[:, 0], "min": a[:, 1], "max": a[:, 2], "avg": a[:, 3]}


def read_solves() -> dict[float, dict[str, float]]:
    """PCB CTE (ppm/C) -> plastic work per cycle (MPa) and layer volume (mm^3)."""
    with open(DATA / "plastic_work.csv", newline="") as f:
        return {float(r["pcb_cte_ppm_per_C"]): {k: float(v) for k, v in r.items()}
                for r in csv.DictReader(f)}


def cycle_slice(t: np.ndarray, k: int) -> np.ndarray:
    """Indices of cycle k (1-based), from the end of cycle k-1 to the end of cycle k."""
    lo, hi = (k - 1) * CYCLE, k * CYCLE
    return np.where((t >= lo - 1e-6) & (t <= hi + 1e-6))[0]


# --------------------------------------------------------------------
# Plot helpers — pull all style from a style tuple
# --------------------------------------------------------------------
def plot_series(ax, x, y, style, label=None, **kw):
    color, ls, lw, mk, ms = style
    return ax.plot(x, y, color=color, linestyle=ls if ls else "None", linewidth=lw,
                   marker=mk if mk else "None", markersize=ms,
                   markerfacecolor=color, markeredgecolor=color, label=label, **kw)


def tick_fmt(fmt):
    """printf-style tick labels, in math mode so negative values get a real minus sign."""
    return FuncFormatter(lambda v, _: "$" + fmt % (0.0 if abs(v) < 1e-12 else v) + "$")


def style_axes(ax, xlabel=None, ylabel=None, xstep=None, ystep=None, yfmt=None):
    if xlabel:
        ax.set_xlabel(xlabel, fontsize=FS_XLABEL)
    if ylabel:
        ax.set_ylabel(ylabel, fontsize=FS_YLABEL)
    if xstep is not None:
        ax.xaxis.set_major_locator(MultipleLocator(xstep))
    if ystep is not None:
        ax.yaxis.set_major_locator(MultipleLocator(ystep))
    if yfmt:
        ax.yaxis.set_major_formatter(tick_fmt(yfmt))
    ax.tick_params(axis="both", labelsize=FS_TICK)
    if GRID_ON:
        ax.grid(True, linestyle=GRID_LINESTYLE, linewidth=GRID_LINEWIDTH, alpha=GRID_ALPHA)
    else:
        ax.grid(False)


def legend(ax, **kw):
    kw.setdefault("loc", "best")
    kw.setdefault("handlelength", LEGEND_HANDLELEN)
    return ax.legend(fontsize=FS_LEGEND, numpoints=1, frameon=True,
                     framealpha=LEGEND_FRAMEALPHA, **kw)


def panel_tag(ax, tag, x=0.02, y=0.96):
    ax.text(x, y, tag, transform=ax.transAxes, fontsize=FS_PANEL, va="top", ha="left")


def save(fig, name):
    out = OUT_DIR / name
    fig.savefig(str(out), dpi=DPI)          # constrained layout keeps the exact print size
    plt.close(fig)
    print(f"Saved plot -> {out}")


# --------------------------------------------------------------------
# Figures
# --------------------------------------------------------------------
def fig_profile():
    t = np.array([0.0] + [c * CYCLE + e for c in range(3) for e in STEP_ENDS])
    T = np.array([T_LOW] + [T_HIGH, T_HIGH, T_LOW, T_LOW] * 3)
    fig, ax = plt.subplots(figsize=(FIG_W_IN, H_PROFILE), layout="constrained")
    plot_series(ax, t, T, STYLE_TEMP)
    ax.set_xlim(0, 3 * CYCLE)
    ax.set_ylim(-60, 145)
    ax.set_xticks(np.arange(0, 3 * CYCLE + 1, CYCLE / 2))
    ax.set_yticks([-40, 0, 40, 80, 125])
    style_axes(ax, XLABEL_TIME, LBL_TEMP)
    save(fig, "profile.png")


def fig_histories(data):
    fig, axes = plt.subplots(3, 1, figsize=(FIG_W_IN, H_HISTORY), sharex=True,
                             layout="constrained")
    fig.get_layout_engine().set(h_pad=0.02, hspace=0.0)
    specs = [("total_def", LBL_TOTDEF, "%.3f"), ("ydef", LBL_YDEF, "%.3f"),
             ("solder_stress", LBL_STRESS, "%.0f")]
    for ax, (q, ylabel, fmt), tag in zip(axes, specs, ["(a)", "(b)", "(c)"]):
        for case, (_, label) in CASES.items():
            d = data[case][q]
            ax.plot(d["t"], d["max"], color=COLOR_CASE[case], lw=1.2, label=label)
        style_axes(ax, ylabel=ylabel, yfmt=fmt)
        ax.set_xlim(0, 3 * CYCLE)
        ax.set_xticks(np.arange(0, 3 * CYCLE + 1, CYCLE / 2))
        panel_tag(ax, tag, x=0.015, y=0.93)
        ax.margins(y=0.08)
    axes[0].set_ylim(-0.004, 0.068)
    axes[1].set_ylim(-0.004, 0.056)
    axes[2].set_ylim(-8, 160)
    legend(axes[0], loc="lower center", bbox_to_anchor=(0.5, 1.02), ncol=3)
    style_axes(axes[2], xlabel=XLABEL_TIME)
    fig.align_ylabels(axes)
    save(fig, "histories.png")


def fig_joint(case, d):
    t, tau, gam = d["shear_stress"]["t"], d["shear_stress"]["avg"], d["shear_strain"]["avg"] * 100
    fig = plt.figure(figsize=(FIG_W_IN, H_JOINT), layout="constrained")
    fig.get_layout_engine().set(h_pad=0.02, hspace=0.0, wspace=0.04)
    gs = fig.add_gridspec(2, 2, width_ratios=[1.15, 1])
    a1 = fig.add_subplot(gs[0, 0])
    a2 = fig.add_subplot(gs[1, 0], sharex=a1)
    a3 = fig.add_subplot(gs[:, 1])
    a1.plot(t, tau, color=BLUE, lw=1.2)
    a1.axhline(0, color=MUTED, lw=0.6)
    a2.plot(t, gam, color=BLUE, lw=1.2)
    for ax in (a1, a2):
        ax.set_xlim(0, 3 * CYCLE)
        ax.set_xticks([0, CYCLE, 2 * CYCLE, 3 * CYCLE])
    plt.setp(a1.get_xticklabels(), visible=False)
    a1.set_ylim(-8, 28)
    a1.set_yticks([0, 10, 20])
    style_axes(a1, ylabel=LBL_TAU)
    style_axes(a2, XLABEL_TIME, LBL_GAMMA, yfmt="%.1f")
    panel_tag(a1, "(a)", x=0.9, y=0.95)
    fig.align_ylabels([a1, a2])

    for k, style in zip((1, 2, 3), (STYLE_CYCLE1, STYLE_CYCLE2, STYLE_CYCLE3)):
        i = cycle_slice(t, k)
        plot_series(a3, gam[i], tau[i], style, label=f"Cycle {k}", zorder=2 + k)
    # ends of cycle 3's four steps: 1 heating ramp, 2 hot dwell, 3 cooling ramp, 4 cold dwell
    offsets = [(5, 2), (-12, -4), (-4, 7), (6, -5)]
    for n, (end, off) in enumerate(zip(STEP_ENDS, offsets), start=1):
        j = np.argmin(np.abs(t - (2 * CYCLE + end)))
        a3.plot(gam[j], tau[j], "o", ms=6, mfc=BLUE, mec="white", mew=1.0, zorder=10)
        a3.annotate(str(n), (gam[j], tau[j]), xytext=off, textcoords="offset points",
                    fontsize=FS_TICK, zorder=11)
    i3 = cycle_slice(t, 3)
    j = i3[np.argmin(np.abs(t[i3] - (2 * CYCLE + STEP_ENDS[2] - 150)))]   # mid cooling ramp
    a3.annotate("", xy=(gam[j + 1], tau[j + 1]), xytext=(gam[j], tau[j]),
                arrowprops=dict(arrowstyle="-|>", color=BLUE, lw=0, mutation_scale=14), zorder=12)
    a3.axhline(0, color=MUTED, lw=0.6)
    a3.set_xlim(gam.min() - 0.15, gam.max() + 0.3)
    a3.set_ylim(min(-6, tau.min() - 1.5), tau.max() * 1.12)
    style_axes(a3, LBL_GAMMA, LBL_TAU, yfmt="%.0f")
    a3.xaxis.set_major_formatter(tick_fmt("%.1f"))
    legend(a3, loc="lower center", bbox_to_anchor=(0.5, 1.01), ncol=3, handlelength=1.3,
           columnspacing=0.8)                    # above the axes: the loops fill them
    panel_tag(a3, "(b)", x=0.04, y=0.96)
    save(fig, "joint_response.png")


def fig_cte(data, solves):
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(FIG_W_IN, H_CTE), layout="constrained",
                                 gridspec_kw=dict(width_ratios=[1, 1.15]))
    fig.get_layout_engine().set(wspace=0.04)
    ppm = np.array(list(solves)) / 10.0             # 1e-6 /C -> 1e-5 /C
    dw3 = np.array([p["dW_cycle3_MPa"] for p in solves.values()])
    plot_series(a1, ppm, dw3, STYLE_DW)
    for x, y, name in zip(ppm, dw3, "ABC"):
        last = x == ppm.max()
        a1.annotate(f"{name}: {y:.3f}", (x, y), xytext=(-8, 9) if last else (8, -16),
                    textcoords="offset points", fontsize=FS_TICK, ha="right" if last else "left")
    a1.set_xlim(ppm.min() - 0.2, ppm.max() + 0.2)
    a1.set_ylim(0, 0.7)
    a1.set_xticks(ppm)
    style_axes(a1, LBL_CTE, LBL_DW, ystep=0.1, yfmt="%.1f")
    a1.xaxis.set_major_formatter(tick_fmt("%.1f"))
    panel_tag(a1, "(a)", x=0.04, y=0.95)

    for case, (_, label) in CASES.items():
        t = data[case]["shear_stress"]["t"]
        i = cycle_slice(t, 3)
        a2.plot(data[case]["shear_strain"]["avg"][i] * 100, data[case]["shear_stress"]["avg"][i],
                color=COLOR_CASE[case], lw=1.4, label=label.split(",")[0])
    a2.axhline(0, color=MUTED, lw=0.6)
    a2.set_ylim(-6, 24)
    style_axes(a2, LBL_GAMMA, LBL_TAU, xstep=0.5, yfmt="%.0f")
    a2.xaxis.set_major_formatter(tick_fmt("%.1f"))
    legend(a2, loc="upper left", ncol=3, handlelength=1.4, columnspacing=1.0)
    panel_tag(a2, "(b)", x=0.9, y=0.08)
    save(fig, "cte_effect.png")


# --------------------------------------------------------------------
# Main
# --------------------------------------------------------------------
def main() -> int:
    print(f"LaTeX labels: {USETEX}")
    data = {case: {q: read_export(case, q) for q in
                   ("total_def", "ydef", "solder_stress", "shear_stress", "shear_strain")}
            for case in CASES}
    solves = read_solves()
    for ppm, p in solves.items():
        print(f"PCB {ppm:g} ppm/C: dW = {p['dW_cycle1_MPa']:.4f}, {p['dW_cycle2_MPa']:.4f}, {p['dW_cycle3_MPa']:.4f} MPa "
              f"(cycle 2->3 {100 * (p['dW_cycle3_MPa'] / p['dW_cycle2_MPa'] - 1):+.2f}%), layer volume {p['layer_volume_mm3']:.4e} mm^3")
    assert sorted(solves) == sorted(v[0] for v in CASES.values()), "solves and CASES differ"

    fig_profile()
    fig_histories(data)
    fig_joint(BASELINE, data[BASELINE])
    fig_cte(data, solves)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
