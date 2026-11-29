"""Where will the telescope have to point? A prediction from the site and the coordinates, before it is placed.

A person setting up a tripod needs to know which way the telescope will face and how high, before the first frame
shows a tree in the way (issue #3, roadmap Phase 2.6).  This works that out for an observing window: altitude and
azimuth at the start, the middle and the end, the compass direction, whether the target is climbing or falling,
and whether the line crosses the horizon saved for the site (``core/site.py``).

* It is a **prediction** from the site, the saved horizon and the target's coordinates.  It is not a reading from the
  mount, and nothing here talks to the telescope, slews, sends anything or changes an interlock.  The horizon gate in
  ``core/interlocks.py`` is untouched.
* Altitude is geometric (no refraction), so it is a degree or so off near the horizon.  A saved horizon is whatever the
  person typed, which is also a guess (``docs/real-hardware.md``).
* Azimuth runs from north through east, the same way a horizon is typed.
* With no saved horizon the answer gives the direction and says obstacles are not known.  With no site set, or a
  window that lacks a start or an end, it says so and gives **no points**: it does not guess a time.

The result is a plain dict so the dashboard can send it as it is: ``status`` (``ok`` or why not), ``points`` (start,
middle, end), ``track`` (only when the target moves a lot), ``text`` (sentences for a person) and ``kind`` (always
``"prediction"``).
"""

from __future__ import annotations

import copy
import math
from datetime import datetime
from functools import lru_cache
from typing import Any

import numpy as np

from core.clock import parse_time
from core.site import horizon_altitude
from tools.astrometry import target_altaz_many

NOTE = (
    "A prediction from the site and the target's coordinates, not a reading from the mount. "
    "Altitude ignores refraction, so it is a degree or so off near the horizon."
)

_COMPASS = ("north", "north-east", "east", "south-east", "south", "south-west", "west", "north-west")

#: The target "moves a lot" (so the track is worth drawing) if the azimuth swings or the altitude changes this much.
MOVES_AZ_DEG = 30.0
MOVES_ALT_DEG = 15.0
#: Climbing or falling only if the height changes by more than this between the start and the end.
TREND_DEG = 2.0


def compass_word(azimuth_deg: float) -> str:
    """The eight-point compass word for an azimuth (north through east): 0 north, 90 east, 135 south-east."""
    return _COMPASS[int(((float(azimuth_deg) % 360.0) + 22.5) // 45.0) % 8]


def _swing(az: np.ndarray) -> float:
    """How far the azimuth turns over the samples, going the short way round at north."""
    if len(az) < 2:
        return 0.0
    steps = (np.diff(az) + 180.0) % 360.0 - 180.0
    path = np.concatenate([[0.0], np.cumsum(steps)])
    return float(np.max(path) - np.min(path))


def _result(status: str, text: str, **extra: Any) -> dict[str, Any]:
    return {"kind": "prediction", "status": status, "points": [], "track": [], "moves_a_lot": False,
            "horizon_known": False, "crosses_horizon": False, "text": text, "note": NOTE, **extra}


def _time(value: Any) -> datetime | None:
    if value is None or value == "":
        return None
    try:
        return parse_time(value) if isinstance(value, str) else value
    except (TypeError, ValueError):
        return None


def _finite(value: Any) -> float | None:
    try:
        x = float(value)
    except (TypeError, ValueError):
        return None
    return x if math.isfinite(x) else None


def _sample_count(hours: float) -> int:
    """An odd number of samples (so there is a middle one): about one every 30 minutes, 3 to 49."""
    half = min(24, max(1, math.ceil(hours * 2.0)))
    return 2 * half + 1


def predict_pointing(
    ra_deg: Any, dec_deg: Any, start: Any, end: Any, site: tuple[float, float, float] | None,
    horizon: tuple = (), *, name: str = "the target",
) -> dict[str, Any]:
    """The altitude, azimuth and horizon check for ``ra_deg``/``dec_deg`` across ``start`` to ``end`` from ``site``.

    ``site`` is ``(latitude, longitude, elevation_m)`` or ``None`` when no real site is set.  ``start`` and ``end``
    are ISO-8601 strings or aware datetimes.  ``horizon`` is ``((azimuth, altitude), ...)`` as saved for the site.
    The result is cached for the same inputs (the Mission page asks again every few seconds) and returned as a copy.
    """
    try:
        key = (ra_deg, dec_deg, start, end, site, tuple(horizon or ()), name)
        hash(key)
    except TypeError:
        return _predict(ra_deg, dec_deg, start, end, site, horizon, name)
    return copy.deepcopy(_predict_cached(*key))


@lru_cache(maxsize=256)
def _predict_cached(ra_deg, dec_deg, start, end, site, horizon, name) -> dict[str, Any]:
    return _predict(ra_deg, dec_deg, start, end, site, horizon, name)


def _predict(ra_deg, dec_deg, start, end, site, horizon, name) -> dict[str, Any]:
    if site is None:
        return _result("no_site", "No observing site is set, so the direction cannot be worked out. Set the site first.")
    ra, dec = _finite(ra_deg), _finite(dec_deg)
    if ra is None or dec is None:
        return _result("no_target", f"{name} has no usable coordinates, so no direction is predicted.")
    t0, t1 = _time(start), _time(end)
    if t0 is None and t1 is None:
        return _result("no_window", f"No observing window is set for {name}, so no direction is predicted.")
    if t0 is None:
        return _result("no_start", f"The window for {name} has no start time, so no direction is predicted.")
    if t1 is None:
        return _result("no_end", f"The window for {name} has no end time, so no direction is predicted.")
    if t1 <= t0:
        return _result("bad_window", f"The window for {name} ends before it starts, so no direction is predicted.")

    n = _sample_count((t1 - t0).total_seconds() / 3600.0)
    times = [t0 + (t1 - t0) * (i / (n - 1)) for i in range(n)]
    lat, lon, elev = site
    alt, az = target_altaz_many([ra] * n, [dec] * n, lat, lon, elev, times)
    horizon = tuple(horizon or ())
    floor = np.asarray(horizon_altitude(horizon, az), dtype=float) if horizon else np.zeros(n)
    clear = alt >= floor
    # ``up`` is above the true horizon; the saved horizon only matters where something is saved.
    blocked = ~clear if horizon else np.zeros(n, dtype=bool)
    swing, rise = _swing(az), float(np.max(alt) - np.min(alt))
    moves = swing > MOVES_AZ_DEG or rise > MOVES_ALT_DEG

    def sample(i: int) -> dict[str, Any]:
        return {"at": times[i].isoformat(), "alt_deg": round(float(alt[i]), 1), "az_deg": round(float(az[i]), 1),
                "compass": compass_word(az[i]), "horizon_deg": round(float(floor[i]), 1) if horizon else None,
                "clear": bool(clear[i]) if horizon else None}

    labelled = (("start", 0), ("middle", n // 2), ("end", n - 1))
    points = [{"label": label, **sample(i)} for label, i in labelled]
    return {
        "kind": "prediction", "status": "ok", "points": points,
        "track": [sample(i) for i in range(n)] if moves else [],
        "moves_a_lot": moves, "horizon_known": bool(horizon), "crosses_horizon": bool(blocked.any()),
        "text": _sentences(name, points, alt, horizon, blocked, clear, floor), "note": NOTE,
    }


def _where(p: dict[str, Any]) -> str:
    if p["alt_deg"] < 0:
        return f"{p['compass']} (azimuth {p['az_deg']:.0f} deg), below the horizon"
    return f"{p['compass']} (azimuth {p['az_deg']:.0f} deg), {p['alt_deg']:.0f} deg up"


def _sentences(name, points, alt, horizon, blocked, clear, floor) -> str:
    start, middle, end = points
    parts = [f"{name}: at the start, {_where(start)}; in the middle, {_where(middle)}; at the end, {_where(end)}."]

    first, last, peak = float(alt[0]), float(alt[-1]), float(np.max(alt))
    if peak - max(first, last) > TREND_DEG and peak - min(first, last) > TREND_DEG:
        parts.append(f"It climbs to about {peak:.0f} deg and then falls.")
    elif last - first > TREND_DEG:
        parts.append("It is climbing through the window.")
    elif first - last > TREND_DEG:
        parts.append("It is falling through the window.")
    else:
        parts.append("Its height barely changes through the window.")

    if not horizon:
        parts.append("No horizon is saved for this site, so trees and buildings are not known. Check the line of sight by eye.")
    elif blocked.any():
        share = 100.0 * float(np.mean(blocked))
        hit = [f"at the {p['label']} it is {p['alt_deg']:.0f} deg up and the horizon there is {p['horizon_deg']:.0f} deg"
               for p in points if p["clear"] is False]
        extra = f" ({'; '.join(hit)})" if hit else ""
        parts.append(f"The line crosses your saved horizon: it is blocked for about {share:.0f}% of the window{extra}.")
    else:
        margin = float(np.min(alt - floor))
        parts.append(f"The line stays above your saved horizon the whole window (at least {margin:.0f} deg clear).")
    return " ".join(parts)


def predict_for_settings(
    settings, ra_deg: Any, dec_deg: Any, start: Any, end: Any, *, name: str = "the target",
) -> dict[str, Any]:
    """:func:`predict_pointing` for the site in ``settings``; a placeholder site counts as no site."""
    site = None
    if getattr(settings, "site_source", "default") != "default":
        site = (float(settings.site_latitude_deg), float(settings.site_longitude_deg), float(settings.site_elevation_m))
    return predict_pointing(ra_deg, dec_deg, start, end, site, tuple(getattr(settings, "site_horizon", ()) or ()), name=name)
