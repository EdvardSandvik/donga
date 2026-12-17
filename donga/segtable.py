"""HTML heatmap of segment times (green = best, red = worst per column) with segment thumbnails."""
from __future__ import annotations

import html
import warnings

warnings.filterwarnings("ignore", message="All-NaN")

import numpy as np

from .plots import FILL, TN
from .segments import Segment, segment_times

KIND_NAME = {"up": "Motbakke", "down": "Utfor", "flat": "Flatt"}
def _rgb(h):
    return np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)])


def _cell(color: str, txt: str) -> str:
    rgb = [int(x) for x in color[4:-1].split(",")] if color.startswith("rgb") else [26, 27, 38]
    lum = 0.299 * rgb[0] + 0.587 * rgb[1] + 0.114 * rgb[2]
    dark_bg = _rgb(TN["bg"]).mean() < 128
    cls = ' class="mid"' if (lum < 120 if dark_bg else False) else ""
    return f'<td{cls} style="background:{color}">{txt}</td>'


def _color(v, lo, mid, hi):
    GREEN, GREY, RED = _rgb(TN["heat_good"]), _rgb(TN["heat_mid"]), _rgb(TN["heat_bad"])
    if np.isnan(v):
        return TN["bg"]
    if v <= mid:
        f = 0 if mid == lo else (mid - v) / (mid - lo)
        c = GREY + (GREEN - GREY) * f
    else:
        f = 0 if hi == mid else (v - mid) / (hi - mid)
        c = GREY + (RED - GREY) * f
    return "rgb(%d,%d,%d)" % tuple(c)


def _svg_map(course, g: Segment, w=110, h=70, pad=4):
    x, y = course.x, course.y
    sx = (w - 2 * pad) / max(np.ptp(x), 1)
    sy = (h - 2 * pad) / max(np.ptp(y), 1)
    k = min(sx, sy)
    ox = pad + (w - 2 * pad - np.ptp(x) * k) / 2
    oy = pad + (h - 2 * pad - np.ptp(y) * k) / 2
    px = ox + (x - x.min()) * k
    py = h - (oy + (y - y.min()) * k)
    pts = lambda m: " ".join(f"{a:.1f},{b:.1f}" for a, b in zip(px[m], py[m]))
    m = (course.s >= g.start) & (course.s <= g.end)
    i0 = int(np.argmax(m))
    return (f'<svg width="{w}" height="{h}" viewBox="0 0 {w} {h}">'
            f'<polyline points="{pts(np.ones_like(m))}" fill="none" stroke="{TN["muted"]}" stroke-width="1.5"/>'
            f'<polyline points="{pts(m)}" fill="none" stroke="{FILL[g.kind]}" stroke-width="4" '
            f'stroke-linecap="round"/>'
            f'<circle cx="{px[i0]:.1f}" cy="{py[i0]:.1f}" r="2.5" fill="{TN["fg_hi"]}"/></svg>')


def _svg_profile(course, ele, g: Segment, w=110, h=32):
    s, e = course.s, ele - ele.min()
    X = s / s[-1] * w
    Y = h - 2 - e / max(e.max(), 1) * (h - 4)
    poly = lambda m: (f"{X[m][0]:.1f},{h} " + " ".join(f"{a:.1f},{b:.1f}" for a, b in zip(X[m], Y[m]))
                      + f" {X[m][-1]:.1f},{h}")
    m = (s >= g.start) & (s <= g.end)
    return (f'<svg width="{w}" height="{h}" viewBox="0 0 {w} {h}">'
            f'<polygon points="{poly(np.ones_like(m))}" fill="{TN["line"]}"/>'
            f'<polygon points="{poly(m)}" fill="{FILL[g.kind]}"/></svg>')


def segment_matrix(res, rows: str, idx: list[int]):
    """Loss vs best per (row, segment), counted fairly when some laps/segments are missing.

    rows = "athletes": loss per lap number vs the best athlete on that lap, summed over the lap
    numbers that *every* athlete has for that segment (so a missing lap is never a 0 s loss).
    rows = "laps": each lap is a row, loss vs the best lap on that segment.
    Returns labels, loss[n_rows, len(idx)], rank text, total, avg_rank (or None), incomplete flags.
    """
    s, segs = res.course.s, res.segs
    lap_times = {lbl: segment_times(a.T, s, segs)[idx] for lbl, a in res.aligned.items()}
    if rows == "laps":
        labels = list(lap_times)
        tab = np.array([lap_times[l] for l in labels]).reshape(len(labels), len(idx))
        loss = tab - np.nanmin(tab, axis=0) if len(labels) else tab
        rank = np.argsort(np.argsort(np.where(np.isnan(tab), np.inf, tab), axis=0), axis=0) + 1
        rtxt = np.where(np.isnan(tab), "", np.vectorize(lambda r: f"#{r}")(rank)).astype(object)
        full = ~np.isnan(loss).any(axis=0)            # segments every lap has
        total = loss[:, full].sum(axis=1)
        incomplete = np.isnan(loss).any(axis=1)
        return labels, loss, rtxt, total, None, incomplete
    names = list(res.laps_by)
    numbers = sorted({l.number for v in res.laps_by.values() for l in v})
    # cell[i][j][lap_number] = (loss, rank)
    cell = [[{} for _ in idx] for _ in names]
    for n in numbers:
        who = [(i, l) for i, nm in enumerate(names) for l in res.laps_by[nm] if l.number == n]
        tab = np.array([lap_times[l.label] for _, l in who]).reshape(len(who), len(idx))
        best = np.nanmin(tab, axis=0)
        order = np.argsort(np.argsort(np.where(np.isnan(tab), np.inf, tab), axis=0), axis=0) + 1
        for row, (i, _) in enumerate(who):
            for j in range(len(idx)):
                if not np.isnan(tab[row, j]):
                    cell[i][j][n] = (tab[row, j] - best[j], int(order[row, j]))
    loss = np.full((len(names), len(idx)), np.nan)
    rtxt = np.empty((len(names), len(idx)), dtype=object)
    total, ranks_common = np.zeros(len(names)), [[] for _ in names]
    incomplete = np.zeros(len(names), dtype=bool)
    for j in range(len(idx)):
        common = set.intersection(*[set(cell[i][j]) for i in range(len(names))]) if names else set()
        for i in range(len(names)):
            c = cell[i][j]
            use = common or set(c)
            if c:
                loss[i, j] = sum(c[n][0] for n in use if n in c)
            if common:
                total[i] += loss[i, j]
                ranks_common[i] += [c[n][1] for n in common]
            if set(c) != common:
                incomplete[i] = True
            rtxt[i, j] = ("(" + ", ".join(f"#{c[n][1]}" for n in sorted(c)) + ")"
                          + ("*" if set(c) != common else "")) if c else ""
    avg_rank = np.array([np.mean(r) if r else np.nan for r in ranks_common])
    return names, loss, rtxt, total, avg_rank, incomplete


def html_table(res, kinds: set[str], rows: str = "athletes", highlight=()) -> str:
    segs = [g for g in res.segs if g.kind in kinds]
    idx = [res.segs.index(g) for g in segs]
    labels, loss, rtxt, total, avg_rank, incomplete = segment_matrix(res, rows, idx)
    order = np.argsort(total)

    def col_colors(v):
        ok = v[~np.isnan(v)]
        if ok.size == 0:
            return [TN["bg"]] * len(v)
        return [_color(x, ok.min(), np.median(ok), ok.max()) for x in v]

    head_name = "Utøver" if rows == "athletes" else "Runde"
    th = [f'<th class="nm">{head_name}</th>',
          '<th class="sm">Tidstap<br><small>sum</small></th>']
    if avg_rank is not None:
        th.append('<th class="sm">Plass<br><small>snitt</small></th>')
    for g in segs:
        th.append(f'<th>{KIND_NAME[g.kind]} {g.number}<br><small>{g.end - g.start:.0f} m · '
                  f'{g.dz:+.0f} m</small><br>{_svg_map(res.course, g)}<br>'
                  f'{_svg_profile(res.course, res.ele, g)}</th>')
    cols = [col_colors(total)] + ([col_colors(avg_rank)] if avg_rank is not None else []) + \
           [col_colors(loss[:, j]) for j in range(len(segs))]
    body = []
    for i in order:
        hl = ' class="hl"' if labels[i] in highlight or any(
            labels[i].startswith(h + " - ") for h in highlight) else ""
        star = "*" if incomplete[i] else ""
        tds = [f'<td class="nm">{html.escape(labels[i])}</td>',
               _cell(cols[0][i], f"+{total[i]:.1f} s{star}")]
        c = 1
        if avg_rank is not None:
            tds.append(_cell(cols[1][i], "–" if np.isnan(avg_rank[i]) else f"#{avg_rank[i]:.1f}"))
            c = 2
        for j in range(len(segs)):
            v = loss[i, j]
            txt = "" if np.isnan(v) else f"+{v:.1f} s <small>{html.escape(rtxt[i, j] or '')}</small>"
            tds.append(_cell(cols[c + j][i], txt))
        body.append(f"<tr{hl}>" + "".join(tds) + "</tr>")
    style = f"""<style>
    .segt {{border-collapse: separate; border-spacing: 3px; font-size: 13px; width: 100%;}}
    .segt th {{font-weight: 600; text-align: center !important; vertical-align: bottom;
              border: none !important; padding: 2px 4px !important;}}
    .segt th {{min-width: 116px;}} .segt th.sm, .segt th.nm {{min-width: 0; white-space: nowrap;}}
    .segt th small, .segt td small {{font-weight: 400; color: inherit; opacity: .75; font-size: 11px;}}
    .segt td {{text-align: center !important; padding: 6px 6px !important; border: none !important;
              white-space: nowrap; font-variant-numeric: tabular-nums;}}
    .segt th {{color: {TN['fg_hi']};}}
    .segt td {{color: #1a1b26;}}
    .segt td.mid {{color: {TN['fg_hi']};}}
    .segt td.nm, .segt th.nm {{text-align: left !important; font-weight: 600; background: transparent;
                              color: {TN['fg_hi']};}}
    .segt tr.hl td {{outline: 2px solid {TN['blue']};}}
    .segt tr.hl td.nm {{color: {TN['blue']};}}
    </style>"""
    return (style + '<div style="overflow-x:auto"><table class="segt"><thead><tr>' + "".join(th)
            + "</tr></thead><tbody>" + "".join(body) + "</tbody></table></div>")
