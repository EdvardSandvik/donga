"""One-call analysis used by both the CLI and the web app."""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from .align import AlignedLap, Course, Series, align
from .gpxio import Track
from .laps import Lap, auto_gate_distance, default_gate, estimate_loop_length, split_laps
from .segments import Segment, build_segments, course_elevation, segment_course


@dataclass
class Result:
    tracks: list[Track]
    loop: float | None
    laps_by: dict[str, list[Lap]]
    ref_lap: Lap
    course: Course
    aligned: dict[str, AlignedLap]
    ele: np.ndarray
    segs: list[Segment]
    log: list[str]


def detect_loop(first: Track, loop: float | None = None,
                sf_distance: float | None = None) -> tuple[float | None, float | None, list[str]]:
    """Loop length and lap-gate distance in the first file (the expensive part of analyse).

    Depends only on the first track and the user's loop / gate settings, so callers can cache
    it separately from the cheap per-setting steps (segments, reference lap, ...).
    """
    log = []
    loop = loop or estimate_loop_length(first)
    log.append(f"Rundelengde: {loop:.0f} m" if loop else "Rundelengde: ikke funnet (én runde?)")
    if sf_distance is not None and sf_distance > first.d[-1]:
        log.append(f"Rundepassering {sf_distance:.0f} m er lenger enn første fil "
                   f"({first.d[-1]:.0f} m) – finner den automatisk i stedet")
        sf_distance = None
    if sf_distance is None and loop:           # auto: first point that lies on the loop
        sf_distance = auto_gate_distance(first, loop)
        if sf_distance > 20:
            log.append(f"Rundepassering funnet automatisk {sf_distance:.0f} m inn i første fil")
    return loop, sf_distance, log


def analyse(tracks: list[Track], ref: str | None = None, loop: float | None = None,
            sf_distance: float | None = None, grade_thr: float = 0.02, min_len: float = 50.0,
            first_from_start: bool = False, max_laps: int | None = None,
            segments=None, detected=None) -> Result:
    """Find laps, align them to a reference lap and split the course into segments.

    tracks must already be projected to a common origin (see gpxio.load_all / project_all).
    sf_distance: lap gate position in the first file (m); None = detect automatically.
    segments: optional user-defined [(start_m, kind), ...] replacing the automatic split.
    detected: a precomputed detect_loop(tracks[0], loop, sf_distance) result (loop and
    sf_distance are then ignored).
    """
    first = tracks[0]
    loop, sf_distance, log = detected or detect_loop(first, loop, sf_distance)
    log = list(log)
    gate = default_gate(first, sf_distance or 0.0)

    laps_by = {}
    for tr in tracks:
        laps = split_laps(tr, gate, loop, first_from_start=first_from_start,
                          max_laps=max_laps, log=log) if loop else []
        if not laps:
            if loop:
                log.append(f"{tr.name}: fant ingen runder – hele filen brukes som én runde")
            laps = [Lap(tr.name, 1, tr.t, tr.d, tr.x, tr.y, tr.ele, True)]
        laps_by[tr.name] = laps

    all_laps = [l for ls in laps_by.values() for l in ls]
    ref_lap = next((l for l in all_laps if l.label == ref), None) if ref else None
    if ref and ref_lap is None:
        log.append(f"Løypereferansen «{ref}» finnes ikke lenger – bruker raskeste runde")
    if ref_lap is None:
        ref_lap = min((l for l in all_laps if l.closed), key=lambda l: l.time, default=all_laps[0])
    course = Course.from_lap(ref_lap)
    aligned = {l.label: align(l, course) for l in all_laps}
    step = course.s[1] - course.s[0]
    ele = course_elevation([aligned[l.label].ele for l in laps_by[ref_lap.athlete]], step)
    segs = (build_segments(course.s, ele, segments) if segments
            else segment_course(course.s, ele, grade_thr=grade_thr, min_len=min_len))
    return Result(tracks, loop, laps_by, ref_lap, course, aligned, ele, segs, log)


@dataclass
class FullRace:
    s: np.ndarray
    ele: np.ndarray
    segs: list[Segment]
    bounds: list[float]          # lap boundaries (m)
    series: dict[str, Series]    # athlete -> whole race


def full_race(res: Result) -> FullRace:
    """Each athlete's laps placed end to end by lap number on a repeated course axis.

    Laps are positioned by their real start time in the file, so a missing lap (gate pass not
    found) leaves a gap instead of shifting the following laps.
    """
    n = max(l.number for v in res.laps_by.values() for l in v)
    s0, L = res.course.s, res.course.length
    m = len(s0) - 1                              # grid points per lap (last point shared)
    s = np.concatenate([s0[:-1] + k * L for k in range(n)] + [[n * L]])
    ele = np.concatenate([res.ele[:-1]] * n + [res.ele[-1:]])
    segs, bounds = [], [k * L for k in range(1, n)]
    for k in range(n):
        for g in res.segs:
            segs.append(Segment(g.kind, g.start + k * L, g.end + k * L, g.number, g.dz))
    series = {}
    for name, laps in res.laps_by.items():
        T = np.full(len(s), np.nan)
        start = laps[0].t0
        for lap in laps:
            k = lap.number - 1
            T[k * m:(k + 1) * m + 1] = res.aligned[lap.label].T + (lap.t0 - start)
        last = laps[-1]
        complete = (last.closed and last.number == n
                    and [l.number for l in laps] == list(range(1, n + 1)))
        total = last.t0 + last.time - start
        series[name] = Series(name, T, total, complete)
    return FullRace(s, ele, segs, bounds, series)


def project_all(tracks: list[Track]) -> list[Track]:
    origin = (tracks[0].lat[0], tracks[0].lon[0])
    for tr in tracks:
        tr.project(origin)
    return tracks
