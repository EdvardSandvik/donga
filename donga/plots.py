"""Matplotlib figures in the style of XCViewer / the GPS-analysis deck."""
from __future__ import annotations

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from .align import AlignedLap, Course
from .segments import Segment, segment_times


# Tokyo Night (Omarchy) – dark, and Tokyo Night Day – light
DARK = dict(bg="#1a1b26", bg_dark="#16161e", fg="#a9b1d6", fg_hi="#c0caf5", line="#32344a",
            muted="#444b6a", comment="#565f89", blue="#7aa2f7", red="#f7768e", green="#9ece6a",
            yellow="#e0af68", purple="#bb9af7", cyan="#7dcfff", orange="#ff9e64", teal="#73daca",
            magenta="#ff007c", sky="#2ac3de",
            bg_up="#2b2433", bg_down="#232b2c", bg_flat="#1f2130",
            heat_good="#9ece6a", heat_mid="#32344a", heat_bad="#f7768e")
LIGHT = dict(bg="#e1e2e7", bg_dark="#d0d5e3", fg="#3760bf", fg_hi="#1a1b26", line="#c4c8da",
             muted="#a8aecb", comment="#848cb5", blue="#2e7de9", red="#f52a65", green="#587539",
             yellow="#8c6c3e", purple="#9854f1", cyan="#007197", orange="#b15c00", teal="#118c74",
             magenta="#d20065", sky="#188092",
             bg_up="#ecd7de", bg_down="#d7e2d4", bg_flat="#d6d9e4",
             heat_good="#9fcf7f", heat_mid="#d0d5e3", heat_bad="#f58ea6")
from matplotlib import font_manager as _fm

_have = {f.name for f in _fm.fontManager.ttflist}
_MONO = [f for f in ("JetBrains Mono", "JetBrainsMono Nerd Font", "Menlo", "DejaVu Sans Mono")
         if f in _have] or ["monospace"]
TN: dict = {}
BG: dict = {}
FILL: dict = {}
PALETTE: list = []


def set_theme(dark: bool = True) -> None:
    """Switch every colour used by plots / tables (mutates the module-level dicts in place)."""
    TN.clear()
    TN.update(DARK if dark else LIGHT)
    BG.update(up=TN["bg_up"], down=TN["bg_down"], flat=TN["bg_flat"])
    FILL.update(up=TN["red"], down=TN["green"], flat=TN["muted"])
    PALETTE[:] = [TN[k] for k in ("blue", "red", "green", "yellow", "purple", "cyan", "orange",
                                  "teal", "sky", "magenta")]
    plt.rcParams.update({
        "font.family": _MONO,
        "font.size": 10, "figure.facecolor": TN["bg"], "axes.facecolor": TN["bg"],
        "savefig.facecolor": TN["bg"], "axes.edgecolor": TN["muted"], "axes.labelcolor": TN["fg"],
        "text.color": TN["fg"], "xtick.color": TN["comment"], "ytick.color": TN["comment"],
        "axes.linewidth": 0.8, "axes.spines.top": False, "axes.spines.right": False,
        "axes.titleweight": "normal", "axes.titlelocation": "left", "axes.titlesize": 12,
        "axes.titlecolor": TN["fg_hi"], "legend.frameon": False, "grid.color": TN["line"],
    })


set_theme(True)


def _finish(fig, path):
    if path is not None:
        fig.savefig(path, dpi=130, bbox_inches="tight")
        plt.close(fig)
    return fig


def fmt_time(sec: float) -> str:
    m, s = divmod(int(round(sec)), 60)
    return f"{m}:{s:02d}"


def lap_time_str(a) -> str:
    return fmt_time(a.time) + ("" if a.closed else "*")


def _elevation_panel(ax, s, ele, segs: list[Segment], bounds=()):
    km = s / 1000
    for g in segs:
        m = (s >= g.start) & (s <= g.end)
        ax.fill_between(km[m], 0, ele[m] - ele.min(), color=FILL[g.kind], lw=0)
    ax.plot(km, ele - ele.min(), color=TN["fg"], lw=0.8)
    ax.set_ylabel("Høyde (m)")
    ax.set_ylim(0, None)
    ax.margins(x=0)
    for b in bounds:
        ax.axvline(b / 1000, color=TN["fg_hi"], lw=1)


def _bg(ax, segs):
    for g in segs:
        ax.axvspan(g.start / 1000, g.end / 1000, color=BG[g.kind], lw=0, zorder=0)


def _smooth(v, s, window=20.0):
    from .segments import smooth
    ok = ~np.isnan(v)
    out = np.full_like(v, np.nan)
    out[ok] = smooth(v[ok], max(1, int(window / (s[1] - s[0]))))
    return out


def summary(ref, others, s, segs) -> list[tuple]:
    """(label, total, up, down, flat) time lost vs reference, positive = slower."""
    st_ref = segment_times(ref.T, s, segs)
    rows = []
    for a in others:
        d = segment_times(a.T, s, segs) - st_ref
        by = {k: np.nansum(d[[g.kind == k for g in segs]]) for k in ("up", "down", "flat")}
        rows.append((a.label, np.nansum(d), by["up"], by["down"], by["flat"]))
    return rows


def time_diff_plot(ref, laps, s, ele, segs: list[Segment], title: str, path=None,
                   colors=None, highlight=None, table=True, bounds=(), figsize=(16, 9)):
    """ref/laps: objects with .label .T .time .closed on the distance grid s."""
    fig, (ax, axe) = plt.subplots(2, 1, figsize=figsize, sharex=True,
                                  gridspec_kw={"height_ratios": [3.2, 1], "hspace": 0.08})
    _bg(ax, segs)
    km = s / 1000
    for b in bounds:
        ax.axvline(b / 1000, color=TN["comment"], lw=1, zorder=1)
    ax.axhline(0, color=TN["fg_hi"], lw=1.4, zorder=2)
    others = [a for a in laps if a is not ref]
    for i, a in enumerate(others):
        c = (colors or {}).get(a.label, PALETTE[i % len(PALETTE)])
        lw = 3 if highlight and a.label in highlight else 1.6
        ax.plot(km, _smooth(ref.T - a.T, s),  color=c, lw=lw, zorder=3,
                label=f"{a.label}  {lap_time_str(a)}")
    ax.plot([], [], color=TN["fg_hi"], lw=1.4, label=f"{ref.label}  {lap_time_str(ref)} (null-linje)")
    ax.set_ylabel("Tidsdifferanse (s)")
    ax.set_title(title)
    ax.legend(loc="upper right", fontsize=10, ncol=2, frameon=True, framealpha=0.9, facecolor=TN["bg_dark"],
              edgecolor=TN["muted"], fancybox=False).set_zorder(5)
    ax.grid(axis="y", color=TN["line"], lw=0.5)
    if not bounds:
        for g in segs:  # segment labels along the top
            ax.text((g.start + g.end) / 2000, 1.0, str(g.number), transform=ax.get_xaxis_transform(),
                    ha="center", va="bottom", fontsize=7, color=TN["comment"])

    rows = summary(ref, others, s, segs) if table else []
    if rows:
        cell = [[r[0]] + [f"{v:+.0f} s" for v in r[1:]] for r in rows]
        tab = ax.table(cellText=cell, colLabels=["", "Totalt", "Opp", "Ned", "Lettparti"],
                       loc="lower left", cellLoc="right", colLoc="right",
                       bbox=[0.01, 0.02, 0.30, 0.06 * (len(rows) + 1)])
        tab.auto_set_font_size(False)
        tab.set_fontsize(8)
        for (r, c), cl in tab.get_celld().items():
            cl.set_facecolor(TN["bg_dark"])
            cl.set_edgecolor("none")
            if r > 0 and c > 0:
                v = float(cl.get_text().get_text().split()[0])
                cl.get_text().set_color(TN["red"] if v > 0.5 else TN["green"] if v < -0.5
                                        else TN["fg"])

    _elevation_panel(axe, s, ele, segs, bounds)
    axe.set_xlabel("Distanse (km)")
    return _finish(fig, path)


def course_profile(course: Course, ele, segs, path=None, title="Løypeprofil"):
    fig, (axe, axm) = plt.subplots(1, 2, figsize=(16, 5), gridspec_kw={"width_ratios": [2.4, 1]})
    _elevation_panel(axe, course.s, ele, segs)
    for g in segs:
        axe.text((g.start + g.end) / 2000, 0.98, g.label, transform=axe.get_xaxis_transform(),
                 rotation=90, ha="center", va="top", fontsize=7)
    axe.set_xlabel("Distanse (km)")
    axe.set_title(title)
    for g in segs:
        m = (course.s >= g.start) & (course.s <= g.end)
        axm.plot(course.x[m], course.y[m], color=FILL[g.kind], lw=3)
    axm.plot(course.x[0], course.y[0], "o", color=TN["fg_hi"])
    axm.set_aspect("equal")
    axm.axis("off")
    return _finish(fig, path)


def lap_times_bar(laps_by_athlete: dict, path=None, highlight=None):
    names = sorted(laps_by_athlete, key=lambda n: sum(l.time for l in laps_by_athlete[n]))
    nmax = max(len(v) for v in laps_by_athlete.values())
    fig, ax = plt.subplots(figsize=(max(8, 1.3 * len(names) * max(1, nmax / 2)), 6))
    w = 0.8 / nmax
    all_t = []
    for j in range(nmax):
        xs, ts = [], []
        for i, n in enumerate(names):
            laps = laps_by_athlete[n]
            if j < len(laps):
                xs.append(i + (j - (nmax - 1) / 2) * w)
                ts.append(laps[j].time)
        all_t += ts
        bars = ax.bar(xs, ts, w * 0.95, color=PALETTE[j % len(PALETTE)], label=f"Runde {j + 1}")
        for b, t in zip(bars, ts):
            ax.text(b.get_x() + b.get_width() / 2, t, fmt_time(t), ha="center", va="bottom",
                    fontsize=8, color=TN["fg_hi"])
    ax.set_ylim(min(all_t) * 0.97, max(all_t) * 1.02)
    ax.set_xticks(range(len(names)))
    ax.set_xticklabels(names, rotation=30, ha="right")
    for lbl in ax.get_xticklabels():
        if highlight and lbl.get_text() in highlight:
            lbl.set_color(TN["red"])
            lbl.set_fontweight("bold")
    ax.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: fmt_time(v)))
    ax.set_ylabel("Rundetid")
    ax.legend()
    ax.grid(axis="y", color=TN["line"])
    return _finish(fig, path)


def crop_plot(t, v, t0, t1, m0, m1, figsize=(15, 1.6)):
    """Speed vs time with cropped parts greyed and standing-still parts hatched."""
    fig, ax = plt.subplots(figsize=figsize)
    mins = t / 60
    ax.plot(mins, v * 3.6, color=TN["blue"], lw=0.8)
    ax.axvspan(mins[0], t0 / 60, color=TN["bg_dark"], lw=0)
    ax.axvspan(t1 / 60, mins[-1], color=TN["bg_dark"], lw=0)
    if m0 > t0:
        ax.axvspan(t0 / 60, m0 / 60, facecolor="none", edgecolor=TN["muted"], hatch="///", lw=0)
    if m1 < t1:
        ax.axvspan(m1 / 60, t1 / 60, facecolor="none", edgecolor=TN["muted"], hatch="///", lw=0)
    for x in (max(t0, m0), min(t1, m1)):
        ax.axvline(x / 60, color=TN["yellow"], lw=1.2)
    ax.set_xlim(mins[0], mins[-1])
    ax.set_ylim(0, None)
    ax.set_ylabel("km/t", fontsize=8)
    ax.set_xlabel("min", fontsize=8)
    ax.tick_params(labelsize=8)
    return fig
