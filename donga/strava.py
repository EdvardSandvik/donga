"""Fetch a Strava activity (that your account can see) as GPX, using your own browser session.

This mirrors what browser extensions such as Sauce for Strava do: it reads the activity's data
streams through strava.com with your logged-in session cookie. It is an undocumented endpoint,
can break without notice, and is for personal analysis only – respect the athletes' privacy
settings and Strava's terms. Run the app locally; never paste your cookie into a hosted app.

Cookie: in Chrome, DevTools → Application → Cookies → https://www.strava.com →
copy the value of `_strava4_session`.
"""
from __future__ import annotations

import html
import re
from datetime import datetime, timezone

import requests

from .gpxio import write_gpx

ACTIVITY_RE = re.compile(r"strava\.com/activities/(\d+)")
BASE = "https://www.strava.com"
UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko)"


class StravaError(RuntimeError):
    pass


def parse_activity_id(text: str) -> str:
    text = text.strip()
    if text.isdigit():
        return text
    m = ACTIVITY_RE.search(text)
    if not m:
        raise StravaError(f"Fant ingen aktivitets-ID i «{text}»")
    return m.group(1)


def _session(cookie: str) -> requests.Session:
    s = requests.Session()
    s.headers.update({"User-Agent": UA})
    s.cookies.set("_strava4_session", cookie.strip(), domain=".strava.com")
    return s


def _page_info(s: requests.Session, aid: str) -> tuple[str, datetime | None]:
    """Activity title / athlete name and start time from the activity page (best effort)."""
    r = s.get(f"{BASE}/activities/{aid}", timeout=20)
    if r.status_code != 200 or "/login" in r.url:
        raise StravaError("Ikke innlogget – sjekk at _strava4_session-cookien er gyldig")
    title = aid
    m = re.search(r"<title>(.*?)</title>", r.text, re.S)
    if m:
        title = html.unescape(m.group(1)).split("|")[0].strip() or aid
    start = None
    m = re.search(r'"start_date(?:_local)?"\s*:\s*"([^"]+)"', r.text) or \
        re.search(r'datetime="([0-9T:\-+Z]+)"', r.text)
    if m:
        try:
            start = datetime.fromisoformat(m.group(1).replace("Z", "+00:00"))
            if start.tzinfo is None:
                start = start.replace(tzinfo=timezone.utc)
        except ValueError:
            pass
    return title, start


def fetch_streams(s: requests.Session, aid: str) -> dict:
    r = s.get(
        f"{BASE}/activities/{aid}/streams",
        params=[("stream_types[]", k) for k in ("time", "latlng", "altitude", "distance")],
        headers={"Accept": "application/json, text/javascript", "X-Requested-With": "XMLHttpRequest"},
        timeout=30,
    )
    if r.status_code in (401, 403):
        raise StravaError(f"Ingen tilgang til aktivitet {aid} (privat, eller du følger ikke utøveren?)")
    if r.status_code == 429:
        raise StravaError("Strava rate-limit – vent litt og prøv igjen")
    r.raise_for_status()
    try:
        data = r.json()
    except ValueError:
        raise StravaError("Uventet svar fra Strava (ikke JSON) – endepunktet kan ha endret seg")
    if not data.get("latlng") or not data.get("time"):
        raise StravaError(f"Aktivitet {aid} mangler posisjon eller tid (skjult kart?)")
    return data


def fetch_gpx(link: str, cookie: str) -> tuple[str, str]:
    """Return (name, gpx_text) for a Strava activity link or id."""
    aid = parse_activity_id(link)
    s = _session(cookie)
    name, start = _page_info(s, aid)
    st = fetch_streams(s, aid)
    lat = [p[0] for p in st["latlng"]]
    lon = [p[1] for p in st["latlng"]]
    alt = st.get("altitude")
    return name, write_gpx(name, st["time"], lat, lon, alt, start)
