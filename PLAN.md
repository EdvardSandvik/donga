# donga – implementation plan

Goal: take Strava/Garmin GPX exports (one or more athletes), find laps, split the course into
uphill / downhill / flat segments, and produce XCViewer-style charts plus the GPX-feasible parts of
`gps-analyse-edvards_2026-11-20.pptx`.

## Findings from exploration

- GPX from Garmin/Strava: ~1 s sampling (some 4–6 s gaps), lat/lon/ele/time + HR. No speed/cadence.
- Elevation is noisy (0.2 m steps, median 0.8 m point-to-point jitter) → must smooth by distance (30–50 m window).
- Some files have pauses (e.g. 204 s gap) → detect gaps > ~10 s.
- Some Strava "route" exports have no timestamps → usable only as course geometry.
- Lap detection prototype on `Vanta_20_ed.gpx` works: loop ≈ 3.25 km, 6 laps (503/498/503/516/520/534 s),
  lap distances vary < 1 %.
- Alignment of laps by distance-within-lap is accurate to ~4–10 m; projecting onto a reference lap
  (map-matching, monotonic + windowed) is more robust when lines differ.
- Local Python env: numpy, matplotlib, plotly work; pandas/scipy are broken (numpy 2 mismatch);
  gpxpy, kaleido, python-pptx missing → use a dedicated venv.

## Pipeline

1. **Load** (`io.py`): parse GPX → arrays t, lat, lon, ele, hr. Project to local metres (ENU).
   Cumulative distance, handle gaps/pauses.
2. **Course & laps** (`laps.py`):
   - Auto loop length via self-similarity (points revisited at same heading → histogram of Δdistance).
   - Start/finish gate: track start (or user-given lat/lon / distance). Gate passes = local minima
     within 20 m with matching heading; keep passes ≈ n × loop length. Flag unclosed last lap.
   - Optional rest detection (speed < 1 m/s) for interval sessions.
3. **Reference lap & alignment** (`align.py`):
   - Pick reference lap (fastest, or user-chosen e.g. "Edvard lap 1").
   - Map every lap (from every athlete) onto the reference arc length: distance-scaled initial guess,
     refined by windowed monotonic projection onto the reference polyline.
   - Resample time-at-distance on a common grid (e.g. every 5 m).
4. **Segmentation** (`segments.py`): on the reference lap, smooth elevation, compute gradient,
   classify uphill (> ~+2 %) / downhill (< ~-2 %) / flat; merge segments shorter than ~50 m;
   number them (Motbakke 1, Utfor 2, Flatt 3 …). Allow manual override via a YAML/JSON course file.
5. **Metrics** (`metrics.py`):
   - Δt(d) = t_lap(d) − t_ref(d)  → zero-line curve.
   - Per-segment time, time lost vs reference and vs best, per terrain type (Opp / Ned / Lettparti).
   - Lap times, average lap (mean time-at-distance across laps), per-segment avg speed.
6. **Plots** (`plots.py`, matplotlib for PNG; optional plotly HTML for interactive):
   - Course profile coloured by terrain (red/green/grey).
   - Time-difference vs zero line with terrain-shaded background + elevation panel below
     + summary table (Totalt / Opp / Ned / Lettparti) – the XCViewer view.
   - Lap-vs-lap for one athlete (pacing), athlete-vs-athlete for same lap, average-lap comparison.
   - Lap-time bar chart, segment heatmap tables (up/down/flat), stacked terrain-loss bars.
   - Map of the course coloured by terrain / by who gains time.
7. **Report** (`report.py`): write PNGs into `output/<session>/` and optionally build a .pptx
   with python-pptx mirroring the reference deck structure.
8. **CLI** (`cli.py`):
   `python -m donga run *.gpx --ref "Edvard:1" --sf auto --out output/`

## Not feasible from GPX alone
Technique shading (DP/DIA/DK), downhill entry/top/exit speeds (needs ASI/Catapult sensors),
3D ribbon is possible but low priority.

## Build order
1. io + laps + align + Δt plot for one file (Vanta) → validate against XCViewer screenshots.
2. Segments + summary table + elevation panel.
3. Multi-athlete (Beito race files) + lap-time bars + segment tables.
4. PPTX export, CLI polish.
