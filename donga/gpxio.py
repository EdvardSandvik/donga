"""Load GPX files into numpy arrays in a shared local metric frame."""
from __future__ import annotations

import xml.etree.ElementTree as ET
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path

import numpy as np

R_EARTH = 6_371_000.0


@dataclass
class Track:
    name: str
    t: np.ndarray        # seconds since first point
    lat: np.ndarray
    lon: np.ndarray
    ele: np.ndarray
    hr: np.ndarray       # nan where missing
    start: datetime | None
    x: np.ndarray = field(default=None)  # metres east of origin
    y: np.ndarray = field(default=None)  # metres north of origin
    d: np.ndarray = field(default=None)  # cumulative distance (m)

    def project(self, origin: tuple[float, float]) -> None:
        lat0, lon0 = origin
        self.x = np.radians(self.lon - lon0) * R_EARTH * np.cos(np.radians(lat0))
        self.y = np.radians(self.lat - lat0) * R_EARTH
        step = np.hypot(np.diff(self.x), np.diff(self.y))
        self.d = np.concatenate([[0.0], np.cumsum(step)])


def crop(tr: "Track", t0: float, t1: float) -> "Track":
    """Keep [t0, t1] seconds of a (not yet projected) track; time restarts at 0."""
    m = (tr.t >= t0) & (tr.t <= t1)
    if m.sum() < 10:
        raise ValueError(f"{tr.name}: beskjæringen etterlater for få punkter")
    from datetime import timedelta
    start = tr.start + timedelta(seconds=float(tr.t[m][0])) if tr.start else None
    return Track(tr.name, tr.t[m] - tr.t[m][0], tr.lat[m], tr.lon[m], tr.ele[m], tr.hr[m], start)


def speed(tr: "Track", window: float = 5.0) -> np.ndarray:
    """Speed (m/s) at each point, averaged over ±window/2 seconds."""
    lat0 = np.radians(tr.lat[0])
    x = np.radians(tr.lon) * R_EARTH * np.cos(lat0)
    y = np.radians(tr.lat) * R_EARTH
    d = np.concatenate([[0.0], np.cumsum(np.hypot(np.diff(x), np.diff(y)))])
    lo = np.interp(tr.t - window / 2, tr.t, d)
    hi = np.interp(tr.t + window / 2, tr.t, d)
    return (hi - lo) / window


def moving_range(tr: "Track", min_speed: float = 1.5, hold: float = 5.0) -> tuple[float, float]:
    """First/last time the athlete is moving (speed > min_speed for at least `hold` s)."""
    v = speed(tr)
    mv = v > min_speed
    t = tr.t
    idx = np.flatnonzero(mv)
    if idx.size == 0:
        return float(t[0]), float(t[-1])
    # first index where moving continues for `hold` seconds
    t0 = t[idx[0]]
    for i in idx:
        j = np.searchsorted(t, t[i] + hold)
        if mv[i:min(j, len(t))].all():
            t0 = t[i]
            break
    t1 = t[idx[-1]]
    for i in idx[::-1]:
        j = np.searchsorted(t, t[i] - hold)
        if mv[j:i + 1].all():
            t1 = t[i]
            break
    # step back half the window so the very first metres are kept
    return max(float(t[0]), float(t0) - 2.5), min(float(t[-1]), float(t1) + 2.5)


def _local(tag: str) -> str:
    return tag.rsplit("}", 1)[-1]


def _parse_time(s: str) -> datetime:
    return datetime.fromisoformat(s.strip().replace("Z", "+00:00"))


def load_gpx(src, name: str | None = None) -> Track:
    """src: path, bytes or file-like object."""
    if isinstance(src, (bytes, bytearray)):
        import io
        src = io.BytesIO(src)
    label = Path(src).stem if isinstance(src, (str, Path)) else (name or "track")
    root = ET.parse(src).getroot()
    rows = []
    for el in root.iter():
        if _local(el.tag) != "trkpt":
            continue
        lat, lon = float(el.get("lat")), float(el.get("lon"))
        ele, tm, hr = np.nan, None, np.nan
        for ch in el.iter():
            tag = _local(ch.tag)
            if tag == "ele" and ch.text:
                ele = float(ch.text)
            elif tag == "time" and ch.text:
                tm = _parse_time(ch.text)
            elif tag == "hr" and ch.text:
                hr = float(ch.text)
        rows.append((lat, lon, ele, tm, hr))
    if not rows:
        raise ValueError(f"{label}: no track points")
    if any(r[3] is None for r in rows):
        raise ValueError(f"{label}: track has no timestamps (route export?) – cannot compute times")

    start = rows[0][3]
    t = np.array([(r[3] - start).total_seconds() for r in rows])
    keep = np.concatenate([[True], np.diff(t) > 0])  # drop duplicate/backwards timestamps
    arr = lambda i: np.array([r[i] for r in rows], dtype=float)[keep]
    tr = Track(
        name=name or label,
        t=t[keep], lat=arr(0), lon=arr(1), ele=arr(2), hr=arr(4), start=start,
    )
    if np.isnan(tr.ele).all():
        tr.ele = np.zeros_like(tr.t)
    else:  # fill missing elevations
        ok = ~np.isnan(tr.ele)
        tr.ele = np.interp(tr.t, tr.t[ok], tr.ele[ok])
    return tr


def load_all(paths, names=None) -> list[Track]:
    if names and len(names) != len(paths):
        raise ValueError(f"{len(paths)} filer men {len(names)} navn – oppgi ett navn per fil")
    names = names or [None] * len(paths)
    if len(set(n or Path(p).stem for p, n in zip(paths, names))) != len(paths):
        raise ValueError("Navnene må være unike (bruk --names)")
    tracks = [load_gpx(p, n) for p, n in zip(paths, names)]
    origin = (tracks[0].lat[0], tracks[0].lon[0])
    for tr in tracks:
        tr.project(origin)
    return tracks


def write_gpx(name: str, t, lat, lon, ele=None, start: datetime | None = None) -> str:
    """Minimal GPX 1.1 text. t = seconds since start."""
    from datetime import timedelta, timezone
    start = start or datetime(2000, 1, 1, tzinfo=timezone.utc)
    pts = []
    for i in range(len(t)):
        tm = (start + timedelta(seconds=float(t[i]))).strftime("%Y-%m-%dT%H:%M:%SZ")
        e = f"<ele>{ele[i]:.1f}</ele>" if ele is not None and ele[i] is not None else ""
        pts.append(f'<trkpt lat="{lat[i]:.7f}" lon="{lon[i]:.7f}">{e}<time>{tm}</time></trkpt>')
    from xml.sax.saxutils import escape
    return ('<?xml version="1.0" encoding="UTF-8"?>\n'
            '<gpx version="1.1" creator="donga" xmlns="http://www.topografix.com/GPX/1/1">'
            f"<trk><name>{escape(name)}</name><trkseg>" + "".join(pts) + "</trkseg></trk></gpx>\n")
