"""Map laps onto a reference lap's distance axis and compute time-at-distance."""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from .laps import Lap


@dataclass
class Course:
    s: np.ndarray      # reference distance grid (m)
    x: np.ndarray
    y: np.ndarray
    length: float
    ref: Lap

    @classmethod
    def from_lap(cls, lap: Lap, step: float = 2.0) -> "Course":
        s = np.arange(0, lap.length, step)
        s = np.append(s, lap.length) if s[-1] < lap.length else s
        return cls(s, np.interp(s, lap.d, lap.x), np.interp(s, lap.d, lap.y), lap.length, lap)


@dataclass
class AlignedLap:
    lap: Lap
    T: np.ndarray     # time (s) at each course.s
    ele: np.ndarray   # elevation at each course.s

    @property
    def label(self):
        return self.lap.label

    @property
    def time(self):
        return self.lap.time

    @property
    def closed(self):
        return self.lap.closed


@dataclass
class Series:
    """A whole race (laps joined end to end) on a common distance grid."""
    label: str
    T: np.ndarray
    time: float
    closed: bool


def align(lap: Lap, course: Course, window: float = 40.0) -> AlignedLap:
    """Distance-scaled guess, refined by nearest point on the reference within ±window."""
    step = course.s[1] - course.s[0]
    # unclosed laps stop short of the line: don't stretch them to full length
    scale = course.length / lap.length if lap.closed else 1.0
    guess = lap.d * scale
    offs = np.arange(-window, window + step, step)
    cand = np.clip(np.rint((guess[:, None] + offs[None, :]) / step).astype(int), 0, len(course.s) - 1)
    dist = np.hypot(course.x[cand] - lap.x[:, None], course.y[cand] - lap.y[:, None])
    s_match = course.s[cand[np.arange(len(cand)), np.argmin(dist, axis=1)]]
    s_match[0] = 0.0
    if lap.closed:
        s_match[-1] = course.length
    s_match = np.maximum.accumulate(s_match)
    s_u, idx = np.unique(s_match, return_index=True)
    T = np.interp(course.s, s_u, lap.t[idx], right=np.nan)
    ele = np.interp(course.s, s_u, lap.ele[idx], right=np.nan)
    return AlignedLap(lap, T, ele)
