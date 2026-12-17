"""donga? – web app.  Run:  streamlit run app.py"""
from __future__ import annotations

import hashlib
import io
import os
from pathlib import Path

import pandas as pd
import streamlit as st

from donga import plots
from donga.analysis import analyse, detect_loop, full_race, project_all
from datetime import time as dtime, timedelta

from donga.gpxio import crop, load_gpx, moving_range, speed
from donga.strava import StravaError, fetch_gpx

st.set_page_config(page_title="donga?", layout="wide")
with st.sidebar:
    dark = st.toggle("Mørk modus", value=True, key="dark")
plots.set_theme(dark)
P = plots.TN
_logo = (Path(__file__).parent / "assets" / ("logo.svg" if dark else "logo-light.svg")).read_text()
_logo = _logo[_logo.index("<svg"):]
st.markdown(f"""<style>:root {{--bg:{P['bg']}; --bg2:{P['bg_dark']}; --fg:{P['fg']}; --hi:{P['fg_hi']};
  --line:{P['line']}; --muted:{P['muted']}; --comment:{P['comment']}; --blue:{P['blue']};
  --red:{P['red']}; --green:{P['green']}; --yellow:{P['yellow']};}}</style>""",
            unsafe_allow_html=True)
if not dark:  # Streamlit's base theme is dark: repaint widgets for light mode
    st.markdown("""<style>
.stApp, .stApp p, .stApp label, .stApp li, .stMarkdown, [data-testid="stCaptionContainer"],
[data-testid="stWidgetLabel"] {color: var(--fg) !important;}
[data-testid="stCaptionContainer"] {color: var(--comment) !important;}
[data-baseweb="input"], [data-baseweb="input"] > div, [data-baseweb="base-input"],
[data-baseweb="select"] > div, [data-baseweb="textarea"], textarea, input,
[data-testid="stFileUploaderDropzone"], [data-testid="stNumberInputContainer"],
[data-testid="stNumberInput"] button, [data-baseweb="popover"] ul, [data-baseweb="popover"] li,
[data-baseweb="menu"] {background: var(--bg2) !important; color: var(--hi) !important;
  border-color: var(--muted) !important;}
[data-baseweb="tag"] {background: var(--blue) !important;}
[data-baseweb="tag"] span {color: var(--bg) !important;}
[data-testid="stDataFrame"] {filter: invert(1) hue-rotate(180deg);}
[data-testid="stCheckbox"] span, [data-baseweb="checkbox"] > div:first-child {border-color: var(--muted);}
[data-baseweb="input"], [data-baseweb="select"] > div, [data-baseweb="textarea"],
[data-testid="stFileUploaderDropzone"] {border: 1px solid var(--muted) !important;}
[data-baseweb="input"] *, [data-baseweb="select"] > div *, [data-baseweb="textarea"] * {
  border: none !important; background: transparent !important; color: var(--hi) !important;}
[data-baseweb="select"] svg, [data-baseweb="input"] svg, [data-testid="stNumberInput"] svg {
  fill: var(--hi) !important; color: var(--hi) !important;}
[data-testid="stFileUploaderDropzone"] button, [data-baseweb="input"] button {
  background: transparent !important; color: var(--hi) !important; border: 1px solid var(--muted) !important;}
[data-testid="stFileUploaderDropzone"] small, [data-testid="stFileUploaderDropzone"] span {color: var(--comment) !important;}
[data-baseweb="radio"] > div:first-child {background: var(--bg2) !important; border: 1px solid var(--muted) !important;}
[data-baseweb="radio"] input:checked + div, [data-baseweb="radio"] > div:first-child:has(+ input:checked) {background: var(--blue) !important;}
[data-baseweb="tag"] * {background: transparent !important; color: var(--bg) !important;}
::placeholder {color: var(--comment) !important; opacity: 1;}
[data-testid="stTextAreaRootElement"], [data-testid="stTextInputRootElement"],
[data-testid="stSelectbox"] > div > div, [data-testid="stMultiSelect"] > div > div,
[data-testid="stElementToolbarButtonContainer"] {background: var(--bg2) !important;}
[data-testid="stCheckbox"] label > div:first-child,
label[data-testid="stRadioOption"] > div > div:first-child {background: var(--bg2) !important;
  border: 1px solid var(--muted) !important;}
[data-testid="stCheckbox"] label:has(input:checked) > div:first-child,
label[data-testid="stRadioOption"]:has(input:checked) > div > div:first-child {background: var(--blue) !important;
  border-color: var(--blue) !important;}
</style>""", unsafe_allow_html=True)
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=JetBrains+Mono:wght@400;600;800&display=swap');

#MainMenu, footer, header [data-testid="stToolbar"], [data-testid="stDecoration"] {display:none !important;}
header {background: transparent !important;}
html, body, .stApp, p, label, input, textarea, button, td, th, h1, h2, h3, li,
.stMarkdown, [data-baseweb] {font-family: 'JetBrains Mono', 'JetBrainsMono Nerd Font', Menlo, monospace !important;}
[data-testid="stIconMaterial"], .material-symbols-rounded {font-family: 'Material Symbols Rounded' !important;}
* {border-radius: 0 !important; box-shadow: none !important;}
.stApp {background: var(--bg);}
.block-container {padding-top: 1.2rem; padding-bottom: 1rem; max-width: 100%;}
section[data-testid="stSidebar"] {background: var(--bg2); border-right: 1px solid var(--line);
    min-width: 300px !important;}
hr {border: none !important; border-top: 1px solid var(--line) !important; margin: .5rem 0 !important;}
h2, h3 {font-size: .78rem !important; font-weight: 600 !important; text-transform: lowercase;
    letter-spacing: .04em; padding: .2rem 0 !important; color: var(--blue) !important;}
h2::before, h3::before {content: "# "; color: var(--comment);}
.stButton button, .stDownloadButton button {border: 1px solid var(--muted) !important;
    background: transparent !important; color: var(--hi) !important; padding: .1rem .6rem !important;
    min-height: 0 !important;}
.stButton button:hover, .stDownloadButton button:hover {border-color: var(--blue) !important;
    color: var(--blue) !important;}
.stTabs [data-baseweb="tab-list"] {border-bottom: 1px solid var(--line); gap: 0;}
.stTabs [data-baseweb="tab"] {border: 1px solid var(--line); border-bottom: none; margin-right: -1px;
    padding: .2rem .9rem; height: auto; color: var(--comment);}
.stTabs [aria-selected="true"] {background: var(--blue); color: var(--bg) !important;}
.stTabs [aria-selected="true"] p {color: var(--bg) !important;}
.stTabs [data-baseweb="tab-highlight"], .stTabs [data-baseweb="tab-border"] {display: none;}
div[data-testid="stCheckbox"] label {min-height: 0; padding: 0;}
table {border-collapse: collapse; width: 100%; font-variant-numeric: tabular-nums;}
th, td {border: none !important; border-bottom: 1px solid var(--line) !important;
    padding: .15rem .5rem !important; text-align: right !important; font-size: .82rem;}
th {color: var(--blue) !important; font-weight: 600 !important;}
th:first-child, td:first-child {text-align: left !important;}
.logo {display: flex; align-items: flex-end; gap: 1.2rem; border-bottom: 1px solid var(--line);
    padding-bottom: .5rem; margin-bottom: .6rem;}
.logo svg {height: 54px; width: auto;}
.logo .tag {color: var(--comment); font-size: .8rem; padding-bottom: .55rem;}
</style>""", unsafe_allow_html=True)
st.markdown(f'<div class="logo">{_logo}</div>', unsafe_allow_html=True)


def unique_name(base: str, taken) -> str:
    base = base.strip() or "utøver"
    name, i = base, 2
    while name in taken:
        name, i = f"{base} ({i})", i + 1
    return name


def add_file(name: str, data: bytes) -> None:
    files = st.session_state.files
    if any(data == v for v in files.values()):  # same file already loaded
        return
    files[unique_name(name, files)] = data


MD_SPECIAL = str.maketrans({c: "\\" + c for c in "\\`*_{}[]()<>#+-.!|~:$"})


def md(text: str) -> str:
    """Escape user / Strava text before it is shown in markdown-rendered labels."""
    return str(text).translate(MD_SPECIAL)


st.session_state.setdefault("seen_uploads", set())
if "files" not in st.session_state:
    st.session_state.files = {}  # name -> gpx bytes
    # files given on the command line:  streamlit run app.py -- a.gpx b.gpx
    import sys
    for arg in sys.argv[1:]:
        if arg.lower().endswith(".gpx") and Path(arg).is_file():
            st.session_state.files[Path(arg).stem] = Path(arg).read_bytes()

# ---------------------------------------------------------------- data input (sidebar)
with st.sidebar:
    st.subheader("Filer")
    for up in st.file_uploader("GPX", type="gpx", accept_multiple_files=True,
                               label_visibility="collapsed") or []:
        if up.file_id not in st.session_state.seen_uploads:  # each upload is added once
            st.session_state.seen_uploads.add(up.file_id)
            add_file(up.name.rsplit(".", 1)[0], up.getvalue())

    st.divider()
    st.subheader("Strava-lenker")
    links = st.text_area("Én lenke per linje", placeholder="https://www.strava.com/activities/…",
                         label_visibility="collapsed")
    cookie = st.text_input("_strava4_session", type="password",
                           help="Chrome → DevTools → Application → Cookies → strava.com. Kun lokalt. "
                                "Tomt felt = bruk miljøvariabelen STRAVA_SESSION.")
    if st.button("Hent") and links.strip():
        for link in links.split():
            try:
                name, gpx = fetch_gpx(link, cookie or os.environ.get("STRAVA_SESSION", ""))
                add_file(name, gpx.encode())
                st.text(f"✓ {name}")
            except (StravaError, Exception) as e:  # noqa: BLE001
                st.error(f"{link}: {e}")

    names = {}
    if st.session_state.files:
        st.divider()
        st.subheader("Utøvere")
        for key in list(st.session_state.files):
            c1, c2, c3 = st.columns([3.2, 1.6, 1], vertical_alignment="center")
            nm = c1.text_input("Navn", key, key=f"name_{key}", label_visibility="collapsed")
            nm = nm.strip() or key
            if nm in names.values():
                st.caption(f"«{nm}» er allerede brukt – gis et nytt navn")
                nm = unique_name(nm, set(names.values()))
            names[key] = nm
            c2.download_button("↓", st.session_state.files[key], f"{key}.gpx", key=f"dl_{key}")
            if c3.button("x", key=f"rm_{key}"):
                del st.session_state.files[key]
                st.rerun()

        st.divider()
        st.subheader("Rundedefinisjon")
        loop = st.number_input("Rundelengde (m, 0 = auto)", 0, 50000, 0, 10)
        sf = st.number_input("Rundepassering ved distanse i første fil (m, -1 = auto)", -1, 50000,
                             -1, 10,
                             help="Punktet der en runde starter/slutter, målt fra starten av den "
                                  "(beskjærte) første filen. -1 = finn automatisk første punkt "
                                  "på runden (hopper over oppvarming), 0 = der filen starter.")
        first_from_start = st.checkbox("Runde 1 starter ved løpsstart", False,
                                       help="Bruk når startstreken ikke er på samme sted som "
                                            "rundepasseringen. Runde 1 regnes da fra der filen "
                                            "(etter beskjæring) starter.")
        max_laps = st.number_input("Maks antall runder (0 = alle)", 0, 50, 0, 1)
        st.divider()
        st.subheader("Segmenter")
        grade = st.number_input("Stigningsgrense (%)", 0.5, 6.0, 2.0, 0.5)
        min_len = st.number_input("Min. segmentlengde (m)", 10, 300, 50, 10)

if not st.session_state.files:
    st.write("Last opp GPX-filer eller hent fra Strava-lenker i menyen til venstre. "
             "Første fil bestemmer start/mål og løypa.")
    st.stop()


# ---------------------------------------------------------------- analysis
@st.cache_data
def load_raw(name, data):
    tr = load_gpx(data, name)
    return tr, speed(tr), moving_range(tr)


def crop_settings(key, tr, mv):
    """(start, end, trim_standing) for a file, from session state (defaults: whole file)."""
    rng = st.session_state.get(f"crop_{key}")
    end = float(tr.t[-1])
    t0, t1 = (float(_secs(rng[0])), float(_secs(rng[1]))) if rng else (0.0, end)
    # the slider works in whole seconds: at the file's end it means the end, not a crop (else
    # the second run would crop a fraction of a second and redo the whole analysis)
    if rng and rng[1] == _tod(end):
        t1 = end
    return t0, t1, st.session_state.get(f"still_{key}", True)


def _secs(v: dtime) -> float:
    return v.hour * 3600 + v.minute * 60 + v.second


def _tod(sec: float) -> dtime:
    sec = int(round(sec))
    return dtime(sec // 3600, sec % 3600 // 60, sec % 60)


def _parse_time(text: str) -> int | None:
    """'1:02:30', '62:30', '3750' (or with '.' instead of ':') -> seconds; None if invalid."""
    parts = text.strip().replace(".", ":").split(":")
    if not 1 <= len(parts) <= 3 or not all(p.strip().isdigit() for p in parts):
        return None
    sec = 0
    for p in parts:
        sec = sec * 60 + int(p)
    return sec


def _crop_text_changed(key: str, end: dtime) -> None:
    """Typed start/end -> crop slider (runs before the rerun, so it may set the slider)."""
    lo, hi = st.session_state[f"crop_{key}"]
    a, b = _parse_time(st.session_state[f"cs_{key}"]), _parse_time(st.session_state[f"ce_{key}"])
    if a is None or b is None:
        st.toast("Ugyldig tid – skriv f.eks. 1:02:30, 62:30 eller 3750")
        return
    a, b = min(a, _secs(end)), min(b, _secs(end))
    if a >= b:
        st.toast("Start må være før slutt")
        return
    st.session_state[f"crop_{key}"] = (_tod(a), _tod(b))


# The analysis is cached in stages so that changing a cheap setting (segments, grade, course
# reference, ...) does not redo the expensive loop / gate detection.
@st.cache_data(show_spinner=False)
def prepare(files: tuple):
    """Cropped tracks projected to a common origin."""
    tracks = []
    for name, data, (t0, t1, still) in files:
        tr, _, mv = load_raw(name, data)
        if still:
            t0, t1 = max(t0, mv[0]), min(t1, mv[1])
        tracks.append(crop(tr, t0, t1) if (t0 > 0 or t1 < tr.t[-1]) else tr)
    return project_all(tracks)


@st.cache_data(show_spinner="Finner runder…")
def detect(files: tuple, loop, sf):
    return detect_loop(prepare(files)[0], loop or None, None if sf < 0 else float(sf))


@st.cache_data(show_spinner="Analyserer…")
def run(files: tuple, loop, sf, grade, min_len, ref, first_from_start, max_laps, segments):
    res = analyse(prepare(files), ref=ref, grade_thr=grade / 100, min_len=min_len,
                  first_from_start=first_from_start, max_laps=max_laps or None,
                  segments=segments, detected=detect(files, loop, sf))
    return res, full_race(res)


# Figures and HTML tables are cached by a key describing their inputs, so a click in one tab
# does not redraw and re-encode the figures in all the other tabs.
@st.cache_data(max_entries=100, show_spinner=False)
def _memo(key, _make):
    return _make()


def _png(fig) -> bytes:
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=200, bbox_inches="tight")
    plots.plt.close(fig)  # free the figure: pyplot keeps every open figure alive
    return buf.getvalue()


def show_fig(key: tuple, make, where=st):
    where.image(_memo(("png", dark) + key, lambda: _png(make())), width="stretch")


raw = {k: load_raw(names[k], v) for k, v in st.session_state.files.items()}
digest = {k: hashlib.md5(v).hexdigest() for k, v in st.session_state.files.items()}
files = tuple((names[k], v, crop_settings(k, raw[k][0], raw[k][2]))
              for k, v in st.session_state.files.items())
run_args = (loop, sf, grade, min_len, st.session_state.get("course_ref"), first_from_start,
            max_laps, (st.session_state.get("custom_segs") or {}).get("spec"))
run_key = repr((tuple((n, digest[k], c) for k, (n, _, c) in zip(st.session_state.files, files)),
                run_args))
try:
    res, race = run(files, *run_args)
except Exception as e:  # noqa: BLE001
    st.error(f"Analysen feilet: {type(e).__name__}: {e}")
    if st.button("Nullstill løypereferanse og segmenter"):
        for k in ("course_ref", "custom_segs"):
            st.session_state.pop(k, None)
        st.rerun()
    st.stop()

# a chosen course reference that no longer exists (renamed / cropped away) is dropped
if st.session_state.get("course_ref") and st.session_state.course_ref != res.ref_lap.label:
    st.session_state.pop("course_ref")
# custom segments belong to one course: drop them if the course changed
_cs = st.session_state.get("custom_segs")
if _cs and abs(res.course.length - _cs["len"]) > 0.03 * _cs["len"]:
    st.session_state.pop("custom_segs")
    st.toast("Løypa er endret – egendefinerte segmenter er nullstilt")
    st.rerun()
for line in res.log[1:]:
    st.caption(f"⚠ {line}")

athletes = list(res.laps_by)
labels = list(res.aligned)


def summary_table(ref, others, s, segs):
    rows = plots.summary(ref, others, s, segs)
    if not rows:
        return
    df = pd.DataFrame([(r[0], *[f"{v:+.1f}" for v in r[1:]]) for r in rows],
                      columns=["", "Totalt (s)", "Opp (s)", "Ned (s)", "Lettparti (s)"])
    st.table(df.set_index(""))


def set_all(keys, value):
    for k in keys:
        st.session_state[k] = value


def select_best(keys):
    set_all(keys, False)
    for ls in res.laps_by.values():
        best = min((l for l in ls if l.closed), key=lambda l: l.time, default=ls[0])
        st.session_state[f"sel_{best.label}"] = True


tab_cmp, tab_seg, tab_laps, tab_crop, tab_course = st.tabs(
    ["Tidsdifferanse", "Segmenter", "Rundetider", "Beskjæring", "Løype"])

# ---------------------------------------------------------------- cropping
with tab_crop:
    st.caption("Fjern oppvarming / nedjogg ved å flytte start og slutt. Grått = fjernet, "
               "skravert = stillstand som fjernes automatisk, røde streker = det som analyseres.")
    for key in st.session_state.files:
        tr, v, mv = raw[key]
        t0, t1, still = crop_settings(key, tr, mv)
        st.divider()
        c1, c2 = st.columns([1, 3], vertical_alignment="center")
        with c1:
            st.markdown(f"**{md(names[key])}**")
            laps = res.laps_by.get(names[key], [])
            st.caption(f"Fil: {plots.fmt_time(tr.t[-1])} · {len(laps)} runder funnet")
            st.checkbox("Fjern stillstand i start/slutt", True, key=f"still_{key}")
            end = _tod(tr.t[-1])
            ck = f"crop_{key}"
            st.session_state.setdefault(ck, (_tod(t0), _tod(t1)))
            st.slider("Start – slutt", dtime(0, 0, 0), end, step=timedelta(seconds=1),
                      format="HH:mm:ss", key=ck)
            # typed times, kept in step with the slider (for small, exact changes)
            lo, hi = st.session_state[ck]
            st.session_state[f"cs_{key}"] = lo.strftime("%H:%M:%S")
            st.session_state[f"ce_{key}"] = hi.strftime("%H:%M:%S")
            i1, i2 = st.columns(2)
            i1.text_input("Start", key=f"cs_{key}", on_change=_crop_text_changed, args=(key, end),
                          help="Skriv tid: 1:02:30, 62:30 eller 3750 (sekunder)")
            i2.text_input("Slutt", key=f"ce_{key}", on_change=_crop_text_changed, args=(key, end),
                          help="Skriv tid: 1:02:30, 62:30 eller 3750 (sekunder)")
            if st.button("Nullstill", key=f"reset_{key}"):
                st.session_state.pop(ck, None)
                st.rerun()
        a0, a1 = (max(t0, mv[0]), min(t1, mv[1])) if still else (t0, t1)
        m0, m1 = (a0, a1) if still else (t0, t1)
        show_fig(("crop", digest[key], t0, t1, m0, m1),
                 lambda: plots.crop_plot(tr.t, v, t0, t1, m0, m1), where=c2)

# ---------------------------------------------------------------- time-difference view
with tab_cmp:
    nmax = max(len(v) for v in res.laps_by.values())
    sel_col, opt_col = st.columns([3, 1.1], gap="large")

    with opt_col:
        mode = st.radio("Visning", ["Hele løpet", "Per runde"], horizontal=True,
                        help="Hele løpet: alle runder etter hverandre. Per runde: rundene oppå "
                             "hverandre for å sammenligne samme parti.")

    with sel_col:
        if mode == "Per runde":
            keys = [f"sel_{l}" for l in labels]
            for k in keys:
                st.session_state.setdefault(k, True)
            widths = [2.2] + [1] * nmax + [max(0.1, 6 - nmax)]
            hdr = st.columns(widths, vertical_alignment="center")
            hdr[0].caption("Utøver / runde")
            for n in range(1, nmax + 1):
                ks = [f"sel_{l.label}" for ls in res.laps_by.values() for l in ls if l.number == n]
                hdr[n].button(f"Runde {n}", key=f"col_{n}", on_click=set_all,
                              args=(ks, not all(st.session_state[k] for k in ks)), width="stretch",
                              help=f"Slå runde {n} av/på for alle")
            for name, laps in res.laps_by.items():
                row = st.columns(widths, vertical_alignment="center")
                ks = [f"sel_{l.label}" for l in laps]
                row[0].button(md(name), key=f"ath_{name}", on_click=set_all,
                              args=(ks, not all(st.session_state[k] for k in ks)), width="stretch",
                              help=f"Slå alle runder for {name} av/på")
                for l in laps:
                    row[l.number].checkbox(plots.fmt_time(l.time) + ("" if l.closed else "*"),
                                           key=f"sel_{l.label}")
            chosen = [l for l in labels if st.session_state[f"sel_{l}"]]
            pool = {l: res.aligned[l] for l in labels}
            s, ele, segs, bounds = res.course.s, res.ele, res.segs, ()
        else:
            keys = [f"selr_{a}" for a in athletes]
            for k in keys:
                st.session_state.setdefault(k, True)
            row = st.columns(min(len(athletes), 6))
            for i, a in enumerate(athletes):
                srs = race.series[a]
                row[i % len(row)].checkbox(f"{md(a)}  {plots.fmt_time(srs.time)}"
                                           + ("" if srs.closed else "*"), key=f"selr_{a}")
            chosen = [a for a in athletes if st.session_state[f"selr_{a}"]]
            pool = race.series
            s, ele, segs, bounds = race.s, race.ele, race.segs, race.bounds

    with opt_col:
        b1, b2, b3 = st.columns(3)
        b1.button("Alle", on_click=set_all, args=(keys, True), width="stretch")
        b2.button("Ingen", on_click=set_all, args=(keys, False), width="stretch")
        if mode == "Per runde":
            b3.button("Beste", width="stretch", help="Kun beste runde per utøver",
                      on_click=select_best, args=(keys,))
        opts = chosen or list(pool)
        done = [k for k in opts if pool[k].closed]
        fastest = min(done or opts, key=lambda k: pool[k].time)
        ref_label = st.selectbox("Null-linje", opts, index=opts.index(fastest))
        highlight = st.multiselect("Uthev", athletes)

    ref = pool[ref_label]
    group = [pool[k] for k in chosen if k != ref_label]
    st.divider()
    hl = set(highlight) | {f"{h} - {n}" for h in highlight for n in range(1, 50)}
    title = f"Tidsdifferanse i forhold til {ref.label} (null-linjen)"
    show_fig(("diff", run_key, mode, tuple(chosen), ref_label, tuple(highlight)),
             lambda: plots.time_diff_plot(ref, group + [ref], s, ele, segs, title, table=False,
                                          highlight=hl, bounds=bounds, figsize=(15, 7.5)))
    st.divider()
    st.subheader("Tid tapt i forhold til null-linjen")
    summary_table(ref, group, s, segs)

# ---------------------------------------------------------------- course
def show_course_profile():
    show_fig(("course", run_key), lambda: plots.course_profile(res.course, res.ele, res.segs,
                                                               title=""))


with tab_course:
    show_course_profile()
    st.divider()
    c1, c2 = st.columns([1, 3])
    new = c1.selectbox("Løypereferanse (runde som definerer løypa)", labels,
                       index=labels.index(res.ref_lap.label))
    if new != res.ref_lap.label:
        st.session_state.course_ref = new
        st.rerun()
    c1.caption(res.log[0] if res.log else "")
    c2.table(pd.DataFrame([{"Segment": g.label, "Start (m)": f"{g.start:.0f}",
                            "Lengde (m)": f"{g.end - g.start:.0f}",
                            "Høydeendring (m)": f"{g.dz:+.1f}"} for g in res.segs]).set_index("Segment"))

# ---------------------------------------------------------------- lap times
with tab_laps:
    show_fig(("laps", run_key), lambda: plots.lap_times_bar(res.laps_by))
    st.divider()
    nmax = max(len(v) for v in res.laps_by.values())
    rows = []
    for name, laps in res.laps_by.items():
        r = {"Utøver": name}
        for l in laps:
            r[f"Runde {l.number}"] = plots.fmt_time(l.time) + ("" if l.closed else "*")
        r["Totalt"] = plots.fmt_time(sum(l.time for l in laps))
        rows.append(r)
    st.table(pd.DataFrame(rows).set_index("Utøver").fillna(""))
    st.caption("* = runden er ikke lukket (opptaket stoppet før streken)")

# ---------------------------------------------------------------- segments
with tab_seg:
    KIND_NO = {"up": "Motbakke", "down": "Utfor", "flat": "Flatt"}
    NO_KIND = {v: k for k, v in KIND_NO.items()}
    c1, c2, c3 = st.columns([2, 1.3, 1.2], vertical_alignment="bottom")
    shown = c1.multiselect("Partier", ["Utfor", "Motbakke", "Flatt"], ["Utfor", "Motbakke", "Flatt"])
    rows_mode = c2.radio("Rader", ["Utøvere (sum av runder)", "Runder"], horizontal=False)
    seg_hl = c3.multiselect("Uthev", athletes, key="seg_hl")
    st.divider()
    from donga.segtable import html_table
    kinds, rmode = {NO_KIND[k] for k in shown}, "athletes" if rows_mode.startswith("Utøvere") else "laps"
    st.markdown(_memo(("segtable", dark, run_key, tuple(sorted(kinds)), rmode, tuple(seg_hl)),
                      lambda: html_table(res, kinds, rmode, seg_hl)),
                unsafe_allow_html=True)
    st.caption("Tidstap = tid bak beste på partiet (per runde, summert over rundene). "
               "(#plass runde 1, runde 2 …). Grønn = best, rød = svakest i hver kolonne. "
               "Kart: prikk = start av partiet.")

    st.divider()
    st.subheader("Rediger segmenter")
    st.caption("Segmentene foreslås automatisk fra høydeprofilen. Endre start (m) eller type, "
               "legg til rad for å dele et segment, slett rad for å slå sammen med forrige.")
    e1, e2 = st.columns([1, 2])
    with e1:
        spec_df = pd.DataFrame([{"Start (m)": round(g.start), "Type": KIND_NO[g.kind]}
                                for g in res.segs])
        edited = st.data_editor(
            spec_df, num_rows="dynamic", hide_index=True,
            key="seg_editor_" + str(abs(hash((res.ref_lap.label, round(res.course.length),
                                              str((st.session_state.get("custom_segs") or {})
                                                  .get("spec")))))),
            column_config={
                "Start (m)": st.column_config.NumberColumn(min_value=0,
                                                           max_value=int(res.course.length), step=5),
                "Type": st.column_config.SelectboxColumn(options=list(NO_KIND), required=True)})
        b1, b2 = st.columns(2)
        if b1.button("Bruk endringer", width="stretch"):
            spec = [(float(r["Start (m)"]), NO_KIND[r["Type"]]) for _, r in edited.iterrows()
                    if pd.notna(r["Start (m)"]) and r["Type"] in NO_KIND]
            st.session_state.custom_segs = {"len": float(res.course.length), "spec": tuple(spec)}
            st.rerun()
        if b2.button("Automatisk", width="stretch", disabled=not st.session_state.get("custom_segs")):
            st.session_state.pop("custom_segs", None)
            st.rerun()
        st.caption("Egendefinerte segmenter er i bruk." if st.session_state.get("custom_segs")
                   else "Automatiske segmenter er i bruk.")
    with e2:
        show_course_profile()
