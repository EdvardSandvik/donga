"""Loop-length estimation, start/finish gate detection and lap splitting."""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from .gpxio import Track


@dataclass
class Lap:
    athlete: str
    number: int
    t: np.ndarray   # seconds since lap start
    d: np.ndarray   # metres since lap start (GPS path)
    x: np.ndarray
    y: np.ndarray
    ele: np.ndarray
    closed: bool = True
    t0: float = 0.0  # track time (s) at lap start, used to place laps in the whole race

    @property
    def label(self) -> str:
        return f"{self.athlete} - {self.number}"

    @property
    def time(self) -> float:
        return float(self.t[-1])

    @property
    def length(self) -> float:
        return float(self.d[-1])


def _resample(tr: Track, step: float):
    s = np.arange(0, tr.d[-1], step)
    return s, np.interp(s, tr.d, tr.x), np.interp(s, tr.d, tr.y)


def _heading(x, y, k=2):
    """Heading (rad) of each point from neighbours k samples away."""
    xp = np.concatenate([np.full(k, x[0]), x, np.full(k, x[-1])])
    yp = np.concatenate([np.full(k, y[0]), y, np.full(k, y[-1])])
    return np.arctan2(yp[2 * k:] - yp[:-2 * k], xp[2 * k:] - xp[:-2 * k])


def _angdiff(a, b):
    return np.abs((a - b + np.pi) % (2 * np.pi) - np.pi)


def _close_pairs(s, x, y, h, radius: float, max_angle: float, min_ds: float):
    """Index pairs (i, j) with s[j] - s[i] > min_ds, closer than radius and heading within
    max_angle (rad).  Points are sorted by x so each chunk is only compared with the band of
    points whose x lies within radius, instead of with every point (O(n²))."""
    o = np.argsort(x, kind="stable")
    xs, ys, hs, ss = x[o], y[o], h[o], s[o]
    r2, n = radius * radius, len(xs)
    ii, jj = [], []
    for i0 in range(0, n, 256):
        i1 = min(i0 + 256, n)
        j0 = int(np.searchsorted(xs, xs[i0] - radius, "left"))
        j1 = int(np.searchsorted(xs, xs[i1 - 1] + radius, "right"))
        dx = xs[i0:i1, None] - xs[None, j0:j1]
        dy = ys[i0:i1, None] - ys[None, j0:j1]
        ok = (dx * dx + dy * dy < r2) & ((ss[None, j0:j1] - ss[i0:i1, None]) > min_ds)
        r, c = np.nonzero(ok)
        r += i0
        c += j0
        k = _angdiff(hs[r], hs[c]) < max_angle
        ii.append(o[r[k]])
        jj.append(o[c[k]])
    return np.concatenate(ii), np.concatenate(jj)


def estimate_loop_length(tr: Track, step: float = 10.0, min_loop: float = 500.0) -> float | None:
    """Find the loop length from places the track revisits in the same direction."""
    s, x, y = _resample(tr, step)
    h = _heading(x, y)
    i, j = _close_pairs(s, x, y, h, 10.0, np.radians(30), min_loop)
    diffs = s[j] - s[i]
    if diffs.size < 20:
        return None
    hist, edges = np.histogram(diffs, bins=np.arange(min_loop, diffs.max() + 20, 20))
    peak = np.argmax(hist >= 0.5 * hist.max())          # first strong peak
    lo, hi = edges[peak] - 40, edges[peak + 1] + 40
    return float(np.median(diffs[(diffs >= lo) & (diffs <= hi)]))


def gate_passes(tr: Track, gx: float, gy: float, gheading: float,
                radius: float = 20.0, max_angle: float = 60.0) -> list[float]:
    """Times (s, sub-sample) when the track passes the gate in the given direction."""
    dist = np.hypot(tr.x - gx, tr.y - gy)
    h = _heading(tr.x, tr.y)
    inside = (dist < radius) & (_angdiff(h, gheading) < np.radians(max_angle))
    passes = []
    i, n = 0, len(dist)
    while i < n:
        if not inside[i]:
            i += 1
            continue
        j = i
        while j + 1 < n and inside[j + 1]:
            j += 1
        k = i + int(np.argmin(dist[i:j + 1]))
        passes.append(_crossing_time(tr, k, gx, gy, gheading))
        i = j + 1
    return passes


def _crossing_time(tr, k, gx, gy, gh):
    """Interpolate when the track crosses the line through the gate, perpendicular to gh."""
    ux, uy = np.cos(gh), np.sin(gh)
    along = (tr.x - gx) * ux + (tr.y - gy) * uy
    for a, b in ((k - 1, k), (k, k + 1)):
        if 0 <= a and b < len(tr.t) and along[a] <= 0 <= along[b] and along[b] > along[a]:
            f = -along[a] / (along[b] - along[a])
            return float(tr.t[a] + f * (tr.t[b] - tr.t[a]))
    return float(tr.t[k])


def default_gate(tr: Track, at_distance: float = 0.0):
    n = len(tr.d) - 1
    i = min(int(np.searchsorted(tr.d, max(0.0, at_distance))), n)
    j = min(int(np.searchsorted(tr.d, tr.d[i] + 30)), n)
    if j == i:  # at the very end of the track: look backwards for a heading
        i = max(0, int(np.searchsorted(tr.d, tr.d[n] - 30)))
        j = n
    i0 = max(0, i - 1)
    return tr.x[i], tr.y[i], float(np.arctan2(tr.y[j] - tr.y[i0], tr.x[j] - tr.x[i0]))


def split_laps(tr: Track, gate, loop_length: float | None, tol: float = 0.12,
               min_last: float = 0.9, first_from_start: bool = False,
               max_laps: int | None = None, log: list | None = None) -> list[Lap]:
    """Split a track into laps at the gate.

    Lap numbers are the real lap numbers: if a gate pass is missed (GPS dropout) the interval
    covers several loop lengths, no lap is produced for it and the numbering skips ahead.
    first_from_start: lap 1 starts at the start of the (cropped) track even if the start line
    is not at the lap gate (lap 1 may then be shorter/longer than the others).
    """
    say = log.append if log is not None else print
    gx, gy, gh = gate
    pts = gate_passes(tr, gx, gy, gh)
    if first_from_start:
        pts = [0.0] + [p for p in pts if p > 5]
    # the track may start exactly on the gate
    elif not pts or (pts[0] > 5 and np.hypot(tr.x[0] - gx, tr.y[0] - gy) < 25):
        pts = [0.0] + pts
    dist_at = lambda tt: float(np.interp(tt, tr.t, tr.d))

    if loop_length is None:
        bounds = [(a, b, True, n) for n, (a, b) in enumerate(zip(pts[:-1], pts[1:]), 1)]
    else:
        # drop spurious passes (e.g. turning around near the gate): less than half a loop apart
        min_gap = (0.25 if first_from_start else 0.5) * loop_length
        kept = [pts[0]]
        for p in pts[1:]:
            if dist_at(p) - dist_at(kept[-1]) >= min_gap:
                kept.append(p)
            min_gap = 0.5 * loop_length
        bounds, n = [], 1
        for i, (a, b) in enumerate(zip(kept[:-1], kept[1:])):
            L = dist_at(b) - dist_at(a)
            k = L / loop_length
            t_ok = 0.5 if (first_from_start and i == 0) else tol
            if abs(L - loop_length) < t_ok * loop_length:
                bounds.append((a, b, True, n))
                n += 1
            elif round(k) >= 2 and abs(k - round(k)) < tol * round(k):
                say(f"{tr.name}: {round(k) - 1} rundepassering(er) ikke funnet mellom "
                    f"{dist_at(a):.0f} og {dist_at(b):.0f} m – runde {n}"
                    + (f"–{n + round(k) - 1}" if round(k) > 1 else "") + " mangler")
                n += round(k)
            else:
                say(f"{tr.name}: {L:.0f} m mellom to passeringer er ikke en runde – hoppet over")
                n += max(1, round(k))
        # unclosed final lap (track stopped just before the line)
        tail = tr.d[-1] - dist_at(kept[-1])
        if min_last * loop_length < tail < (1 + tol) * loop_length:
            bounds.append((kept[-1], float(tr.t[-1]), False, n))

    if max_laps:
        bounds = [x for x in bounds if x[3] <= max_laps]
    laps = []
    for a, b, closed, n in bounds:
        a, b = _trim_stationary(tr, a, b, trim_start=(a == 0.0), trim_end=not closed, say=say)
        tt = np.concatenate([[a], tr.t[(tr.t > a) & (tr.t < b)], [b]])
        interp = lambda arr: np.interp(tt, tr.t, arr)
        dd = interp(tr.d)
        laps.append(Lap(tr.name, n, tt - a, dd - dd[0], interp(tr.x), interp(tr.y),
                        interp(tr.ele), closed, float(a)))
    return laps


def _trim_stationary(tr: Track, a: float, b: float, trim_start: bool, trim_end: bool, eps=2.0,
                     say=print):
    """Drop standing time before the first movement / after the last movement."""
    da, db = np.interp(a, tr.t, tr.d), np.interp(b, tr.t, tr.d)
    if trim_start:
        i = int(np.searchsorted(tr.d, da + eps))
        a = max(a, float(tr.t[max(i - 1, 0)]))
    if trim_end:
        m = (tr.t > a) & (tr.t <= b)
        gaps = np.flatnonzero(m[1:] & (np.diff(tr.t) > 30))
        if gaps.size:  # recording paused near the end: stop the lap before the gap
            g = gaps[0]
            say(f"{tr.name}: {tr.t[g + 1] - tr.t[g]:.0f} s opphold i opptaket ved "
                f"{tr.d[g]:.0f} m – runden avsluttes der")
            b = float(tr.t[g])
            db = tr.d[g]
        j = int(np.searchsorted(tr.d, db - eps))
        b = min(b, float(tr.t[min(j, len(tr.t) - 1)]))
    return a, b


def auto_gate_distance(tr: Track, loop_length: float, step: float = 10.0) -> float:
    """Distance (m) of the first point that lies on the repeated loop.

    Warm-up / approach points are never revisited; points on the lap circuit are revisited on
    every later lap. Returns the first point revisited (almost) as often as the most-revisited one.
    """
    s, x, y = _resample(tr, step)
    h = _heading(x, y)
    i, j = _close_pairs(s, x, y, h, 15.0, np.radians(45), 0.5 * loop_length)
    if i.size == 0:
        return 0.0
    # count distinct later laps (pass number) that revisit each point
    lap = np.rint((s[j] - s[i]) / loop_length).astype(np.int64)
    key = np.unique(i * (int(lap.max()) + 1) + lap)
    counts = np.bincount(key // (int(lap.max()) + 1), minlength=len(s))
    return float(s[np.argmax(counts >= counts.max())])
