"""Split the course into uphill / downhill / flat segments from smoothed elevation."""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np

KINDS = {"up": "Motbakke", "down": "Utfor", "flat": "Flatt"}


@dataclass
class Segment:
    kind: str        # up / down / flat
    start: float     # m
    end: float       # m
    number: int
    dz: float

    @property
    def label(self):
        return f"{KINDS[self.kind]} {self.number}"


def smooth(v: np.ndarray, n: int) -> np.ndarray:
    if n < 2:
        return v
    k = np.ones(n) / n
    pad = np.concatenate([np.full(n, v[0]), v, np.full(n, v[-1])])
    return np.convolve(pad, k, mode="same")[n:-n]


def course_elevation(eles: list[np.ndarray], step: float, window: float = 40.0) -> np.ndarray:
    """Average several laps' elevation (same athlete/device) and smooth by distance."""
    e = np.nanmean(eles, axis=0)
    n = max(1, int(window / step))
    return smooth(smooth(e, n), n)


def segment_course(s: np.ndarray, ele: np.ndarray, grade_thr: float = 0.02,
                   min_len: float = 50.0, min_dz: float = 3.0) -> list[Segment]:
    step = s[1] - s[0]
    grade = np.gradient(ele, step)
    lab = np.where(grade > grade_thr, 1, np.where(grade < -grade_thr, -1, 0))

    def runs(lab):
        edges = np.flatnonzero(np.diff(lab)) + 1
        starts = np.concatenate([[0], edges])
        ends = np.concatenate([edges, [len(lab)]])
        return list(zip(starts, ends))

    def merge_short(lab, test):
        while True:
            rs = runs(lab)
            bad = [(b - a, a, b) for a, b in rs if test(lab, a, b)]
            if not bad or len(rs) == 1:
                return lab
            _, a, b = min(bad)
            left = lab[a - 1] if a > 0 else None
            right = lab[b] if b < len(lab) else None
            # absorb into the longer neighbour
            if left is None:
                lab[a:b] = right
            elif right is None:
                lab[a:b] = left
            else:
                la = next(r for r in rs if r[1] == a)
                rb = next(r for r in rs if r[0] == b)
                lab[a:b] = left if (la[1] - la[0]) >= (rb[1] - rb[0]) else right

    lab = merge_short(lab, lambda l, a, b: (b - a) * step < min_len)
    # climbs/descents with too little height change become flat
    for a, b in runs(lab):
        if lab[a] != 0 and abs(ele[min(b, len(ele) - 1)] - ele[a]) < min_dz:
            lab[a:b] = 0
    lab = merge_short(lab, lambda l, a, b: (b - a) * step < min_len)

    segs = []
    for i, (a, b) in enumerate(runs(lab), 1):
        kind = {1: "up", -1: "down", 0: "flat"}[int(lab[a])]
        e = min(b, len(s) - 1)
        segs.append(Segment(kind, float(s[a]), float(s[e]), i, float(ele[e] - ele[a])))
    segs[-1].end = float(s[-1])
    return segs


def segment_times(T: np.ndarray, s: np.ndarray, segs: list[Segment]) -> np.ndarray:
    """Time per segment; nan where the lap has no data (unclosed lap)."""
    ok = ~np.isnan(T)
    end = s[ok][-1]
    f = lambda x: np.interp(x, s[ok], T[ok]) if x <= end + 1e-6 else np.nan
    return np.array([f(g.end) - f(g.start) for g in segs])


def build_segments(s: np.ndarray, ele: np.ndarray, spec) -> list[Segment]:
    """Segments from a user spec: [(start_m, kind), ...]; each ends where the next starts.

    Starts are clamped to the course, unknown kinds are ignored, for duplicate starts the first
    row (in the user's order) wins, and segments shorter than 1 m are dropped.
    """
    rows = [(max(0.0, min(float(a), float(s[-1]))), k) for a, k in spec if k in KINDS]
    rows = sorted(rows, key=lambda r: r[0])           # stable: keeps user order on ties
    clean = []
    for a, k in rows:
        if clean and a - clean[-1][0] < 1.0:          # duplicate / zero-length
            continue
        clean.append((a, k))
    if not clean:
        clean = [(0.0, "flat")]
    if clean[0][0] > 0:                               # course must start with a segment
        clean[0] = (0.0, clean[0][1])
    if s[-1] - clean[-1][0] < 1.0 and len(clean) > 1:  # nothing left after the last start
        clean.pop()
    z = lambda x: float(np.interp(x, s, ele))
    segs = []
    for i, (a, k) in enumerate(clean):
        b = clean[i + 1][0] if i + 1 < len(clean) else float(s[-1])
        segs.append(Segment(k, a, b, i + 1, z(b) - z(a)))
    return segs
