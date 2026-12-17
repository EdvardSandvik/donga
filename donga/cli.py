"""Command line entry point.

    python -m donga FILE.gpx [FILE2.gpx ...] [--names A B] [--ref NAME:LAP]
           [--loop METRES] [--sf LAT,LON] [--out DIR]
"""
from __future__ import annotations

import argparse
import csv
from pathlib import Path

import numpy as np

from . import plots
from .analysis import analyse, project_all
from .gpxio import crop, load_all, moving_range
from .segments import segment_times


def _slug(s: str) -> str:
    return "".join(c if c.isalnum() else "_" for c in s).strip("_")


def main(argv=None):
    p = argparse.ArgumentParser(description="Lap / segment pacing analysis from GPX files")
    p.add_argument("files", nargs="+")
    p.add_argument("--names", nargs="+", help="athlete names (default: file names)")
    p.add_argument("--ref", help="reference lap as NAME:LAP (default: fastest closed lap)")
    p.add_argument("--loop", type=float, help="loop length in metres (default: auto)")
    p.add_argument("--sf", help="start/finish as LAT,LON (default: start of first file)")
    p.add_argument("--highlight", nargs="*", default=[], help="athletes to draw thicker")
    p.add_argument("--keep-standing", action="store_true",
                   help="ikke fjern stillstand i start/slutt av filene")
    p.add_argument("--out", default="output")
    a = p.parse_args(argv)

    try:
        raw = load_all(a.files, a.names)  # validates names
    except ValueError as e:
        p.error(str(e))
    tracks = []
    for tr in raw:  # same as the app: drop standing still at the start/end of each file
        t0, t1 = (0.0, float(tr.t[-1])) if a.keep_standing else moving_range(tr)
        tracks.append(crop(tr, t0, t1) if (t0 > 0 or t1 < tr.t[-1]) else tr)
    tracks = project_all(tracks)
    first = tracks[0]
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    sf = None  # auto-detect, same as the app
    if a.sf:
        lat, lon = map(float, a.sf.split(","))
        i = int(np.argmin(np.hypot(first.lat - lat, (first.lon - lon) * np.cos(np.radians(lat)))))
        sf = float(first.d[i])
    ref = None
    if a.ref:
        name, n = a.ref.rsplit(":", 1)
        ref = f"{name} - {n}"
    res = analyse(tracks, ref=ref, loop=a.loop, sf_distance=sf)
    print("\n".join(res.log))
    laps_by, aligned, course, ele, segs, ref_lap = (
        res.laps_by, res.aligned, res.course, res.ele, res.segs, res.ref_lap)
    S = course.s
    for name, laps in laps_by.items():
        print(f"{name}: " + ", ".join(
            f"L{l.number} {plots.fmt_time(l.time)} ({l.length:.0f} m){'' if l.closed else ' *open'}"
            for l in laps))
    print(f"Reference lap: {ref_lap.label} ({plots.fmt_time(ref_lap.time)}), {len(segs)} segments")

    plots.course_profile(course, ele, segs, out / "01_course_profile.png")
    plots.lap_times_bar(laps_by, out / "02_lap_times.png", a.highlight)

    # 1) each athlete: all own laps vs own fastest lap (pacing)
    for name, laps in laps_by.items():
        if len(laps) < 2:
            continue
        own = [aligned[l.label] for l in laps]
        r = min((x for x in own if x.lap.closed), key=lambda x: x.lap.time, default=own[0])
        plots.time_diff_plot(r, own, S, ele, segs,
                             f"Tidsdifferanse i forhold til {r.label} ({r.label} er null-linjen)",
                             out / f"10_pacing_{_slug(name)}.png")

    # 2) per lap number: all athletes vs fastest on that lap
    if len(laps_by) > 1:
        nmax = max(len(v) for v in laps_by.values())
        for n in range(1, nmax + 1):
            group = [aligned[l.label] for ls in laps_by.values() for l in ls if l.number == n]
            if len(group) < 2:
                continue
            closed = [x for x in group if x.lap.closed] or group
            r = min(closed, key=lambda x: np.nanmax(x.T))
            plots.time_diff_plot(r, group, S, ele, segs,
                                 f"Runde {n}: tidsdifferanse i forhold til {r.label}",
                                 out / f"20_lap{n}_all.png", highlight=a.highlight)

    # 3) everything vs the reference lap
    plots.time_diff_plot(aligned[ref_lap.label], list(aligned.values()), S, ele, segs,
                         f"Alle runder i forhold til {ref_lap.label}", out / "30_all_vs_ref.png",
                         highlight=a.highlight)

    # CSV tables
    with open(out / "segments.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["lap", "lap_time_s"] + [f"{g.label} ({g.end - g.start:.0f} m)" for g in segs])
        for lbl, al in aligned.items():
            w.writerow([lbl, f"{al.lap.time:.1f}" + ("" if al.lap.closed else "*")] +
                       [f"{v:.1f}" for v in segment_times(al.T, course.s, segs)])
    with open(out / "course_segments.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["segment", "type", "start_m", "end_m", "length_m", "dz_m"])
        for g in segs:
            w.writerow([g.label, g.kind, f"{g.start:.0f}", f"{g.end:.0f}",
                        f"{g.end - g.start:.0f}", f"{g.dz:+.1f}"])
    print(f"Wrote figures and CSVs to {out.resolve()}")


if __name__ == "__main__":
    main()
