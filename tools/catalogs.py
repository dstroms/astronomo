"""Catalogue wrappers: JPL Horizons ephemerides and Gaia DR3 cone searches.

Horizons goes through astroquery. Gaia DR3 is the same ``gaiadr3`` table, read from the
VizieR copy at the Harvard mirror. The ESA archive's job service times out often enough
that a finished night was left with no magnitude.

These are generic, reusable services.  Clients that serve a single science case (for example
the NASA Exoplanet Archive used by the transit plugin) live in that plugin instead.

Honest scope note: JPL Horizons answers "where is *this named object* at these times?",
it cannot list unknown objects inside a field.  Plugins therefore ask Horizons about the
objects they *expect* (the target and a watchlist) and treat anything unmatched as
"unidentified", never as "new".

Offline mode (``settings.offline_services``): Gaia answers from the synthetic sky the mock
telescope renders (:class:`tools.mock_sky.MockSky`, plus any extra stars the plugin's
:class:`~tools.mock_sky.SkyScene` declares) and tags every record ``source="simulated"``.
Offline queries need the target dict (``target=``) and the plugin's scene (``scene=``) so the
right synthetic sky can be rebuilt.  Horizons has no generic offline stand-in -- what a
simulated body does is science-case knowledge -- so a plugin that wants one provides it itself.
"""

from __future__ import annotations

import hashlib
import json
import logging
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Sequence

import numpy as np

from config import Settings
from tools.mock_sky import MockSky, SkyScene

log = logging.getLogger(__name__)


class CatalogError(RuntimeError):
    pass


# The Strasbourg votable endpoint currently returns 404, and the ESA TAP service times out.
# This mirror serves catalog I/355/gaiadr3, which is Gaia DR3.
VIZIER_GAIA_URL = "https://vizier.cfa.harvard.edu/viz-bin/votable"
VIZIER_GAIA_CATALOG = "I/355/gaiadr3"
VIZIER_TIMEOUT_S = 120
VIZIER_RETRY_DELAYS_S = (3.0, 10.0)  # seconds before the 2nd and 3rd try; see _worth_retrying for what is retried
# The ESA archive is the fallback when VizieR fails.  It stops any query at 60 s, so it is asked for the bright stars
# first, a step at a time: see _esa_gaia_rows.
ESA_GAIA_TAP_URL = "https://gea.esac.esa.int/tap-server/tap/sync"
ESA_TIMEOUT_S = 90
ESA_G_STEPS = (10.0, 11.0, 12.0)  # bright cuts asked for before the full one; see _esa_gaia_rows
_GAIA_COLUMNS = ("Source", "RA_ICRS", "DE_ICRS", "Gmag", "BP-RP", "pmRA", "pmDE", "Plx", "e_Plx")


def _column(table, name: str) -> str:
    if name in table.colnames:
        return name
    raise CatalogError(f"VizieR Gaia table is missing {name} (columns: {list(table.colnames)})")


def _optional_float(value):
    """A catalogue number, or ``None`` when VizieR masked the cell."""
    if value is None:
        return None
    try:
        if np.ma.is_masked(value):
            return None
    except Exception:  # noqa: BLE001 - plain Python scalars have no mask
        pass
    number = float(value)
    if not np.isfinite(number):
        return None
    return number


def _vizier_gaia_table(ra_deg: float, dec_deg: float, radius_arcsec: float, g_mag_limit: float, max_rows: int):
    """The brightest Gaia DR3 sources in the cone, from the Harvard VizieR mirror.

    ``-sort=Gmag`` matters: VizieR stops at ``max_rows``, and the callers match the first
    stars in the list against the frame. An unsorted cap misses the stars on the chip.
    """
    from io import BytesIO

    import requests
    from astropy.io.votable import parse

    payload = [
        ("-source", VIZIER_GAIA_CATALOG),
        ("-c", f"{ra_deg:.6f} {dec_deg:+.6f}"),
        ("-c.rs", f"{float(radius_arcsec):.1f}"),
        ("-out.max", str(int(max_rows))),
        ("-sort", "Gmag"),
        ("Gmag", f"<{float(g_mag_limit)}"),
    ]
    payload.extend(("-out", column) for column in _GAIA_COLUMNS)
    last: Exception | None = None
    for attempt in range(len(VIZIER_RETRY_DELAYS_S) + 1):
        if attempt:
            time.sleep(VIZIER_RETRY_DELAYS_S[attempt - 1])
        try:
            response = requests.post(VIZIER_GAIA_URL, data=payload, timeout=VIZIER_TIMEOUT_S)
            response.raise_for_status()
            return parse(BytesIO(response.content)).get_first_table().to_table()
        except Exception as exc:  # noqa: BLE001 - classified below
            last = exc
            if not _worth_retrying(exc):
                break
            log.warning("Gaia via VizieR: attempt %d failed (%s)", attempt + 1, exc)
    raise CatalogError(f"Gaia DR3 cone search via VizieR failed: {last}") from last


def _worth_retrying(exc: Exception) -> bool:
    """Whether another try of the *same* request could help.

    A dropped connection, a timeout, a 500, 502 or 503 can pass.  A 504 cannot: VizieR's gateway gives up on a
    query that is too big for it after 60 s, and it did so on 4 of 4 identical tries on 2026-12-07, a minute each.
    A 4xx is our mistake.  Either way the caller goes on to the ESA archive.
    """
    import requests

    if isinstance(exc, (requests.Timeout, requests.ConnectionError)):
        return True
    if isinstance(exc, requests.HTTPError):
        status = getattr(exc.response, "status_code", None)
        return status is None or int(status) in (500, 502, 503)
    return False


def _esa_gaia_rows(
    ra_deg: float, dec_deg: float, radius_arcsec: float, g_mag_limit: float, max_rows: int
) -> tuple[list[dict], bool]:
    """The same cone from the ESA Gaia archive (a TAP query), used only when VizieR will not answer.

    Returns ``(rows, complete)``.  The archive stops any query at 60 s, and a big cone with a faint cut does not
    fit: on 2026-12-07 a 2.9 degree-radius cone took 3 s to G < 10, 33 s to G < 11, 61 s (too long) to G < 12 and
    never finished to G < 15.5.  So it is asked for the bright stars first, a step at a time.  Rows come brightest
    first, so a step that fills ``max_rows`` is the exact answer.  If a later step times out, the stars already
    in hand are returned with ``complete=False``: they are real Gaia stars and the brightest in the cone, only
    fewer than asked for, and the caller must not keep them as the answer to this cone.
    """
    steps = [g for g in ESA_G_STEPS if g < g_mag_limit] + [float(g_mag_limit)]
    best: list[dict] = []
    for g in steps:
        try:
            rows = _esa_query(ra_deg, dec_deg, radius_arcsec, g, max_rows)
        except CatalogError as exc:
            if not best:
                raise
            log.warning(
                "Gaia: the ESA archive gave %d stars brighter than G %.1f, then stopped (%s); using those",
                len(best), steps[steps.index(g) - 1], exc,
            )
            return best, False
        best = rows
        if len(rows) >= max_rows:
            return rows[: int(max_rows)], True
    return best, True


def _esa_query(ra_deg: float, dec_deg: float, radius_arcsec: float, g_mag_limit: float, max_rows: int) -> list[dict]:
    import csv
    import requests

    query = (
        f"SELECT TOP {int(max_rows)} source_id, ra, dec, phot_g_mean_mag, bp_rp, pmra, pmdec, parallax, parallax_error "
        "FROM gaiadr3.gaia_source "
        f"WHERE 1=CONTAINS(POINT('ICRS', ra, dec), CIRCLE('ICRS', {ra_deg:.6f}, {dec_deg:.6f}, {radius_arcsec / 3600.0:.6f})) "
        f"AND phot_g_mean_mag < {float(g_mag_limit)} ORDER BY phot_g_mean_mag"
    )
    try:
        response = requests.post(
            ESA_GAIA_TAP_URL,
            data={"REQUEST": "doQuery", "LANG": "ADQL", "FORMAT": "csv", "QUERY": query},
            timeout=ESA_TIMEOUT_S,
        )
        response.raise_for_status()
        records = list(csv.DictReader(response.text.splitlines()))
    except Exception as exc:  # noqa: BLE001
        raise CatalogError(f"Gaia DR3 cone search via the ESA archive failed: {exc}") from exc

    def number(value: str | None) -> float | None:
        try:
            out = float(value) if value not in (None, "") else None
        except ValueError:
            return None
        return out if out is not None and np.isfinite(out) else None

    rows = []
    for record in records:
        g_mag, ra, dec = number(record.get("phot_g_mean_mag")), number(record.get("ra")), number(record.get("dec"))
        if g_mag is None or ra is None or dec is None or not record.get("source_id") or g_mag >= g_mag_limit:
            continue
        rows.append(
            {
                "source_id": int(record["source_id"]),
                "ra_deg": ra,
                "dec_deg": dec,
                "g_mag": g_mag,
                "bp_rp": number(record.get("bp_rp")),
                "pmra": number(record.get("pmra")),
                "pmdec": number(record.get("pmdec")),
                "parallax_mas": number(record.get("parallax")),
                "parallax_err_mas": number(record.get("parallax_error")),
                "source": "gaia-dr3",
            }
        )
    rows.sort(key=lambda r: r["g_mag"])
    return rows


def _rows_from_vizier(table, g_mag_limit: float, max_rows: int) -> list[dict[str, Any]]:
    columns = {name: _column(table, name) for name in _GAIA_COLUMNS}
    rows = []
    for record in table:
        g_mag = _optional_float(record[columns["Gmag"]])
        ra = _optional_float(record[columns["RA_ICRS"]])
        dec = _optional_float(record[columns["DE_ICRS"]])
        source_id = record[columns["Source"]]
        if g_mag is None or ra is None or dec is None or np.ma.is_masked(source_id):
            continue
        if g_mag >= g_mag_limit:
            continue
        rows.append(
            {
                "source_id": int(source_id),
                "ra_deg": ra,
                "dec_deg": dec,
                "g_mag": g_mag,
                "bp_rp": _optional_float(record[columns["BP-RP"]]),  # colour: red stars are larger
                "pmra": _optional_float(record[columns["pmRA"]]),
                "pmdec": _optional_float(record[columns["pmDE"]]),
                "parallax_mas": _optional_float(record[columns["Plx"]]),
                "parallax_err_mas": _optional_float(record[columns["e_Plx"]]),
                "source": "gaia-dr3",
            }
        )
    rows.sort(key=lambda r: r["g_mag"])
    return rows[: int(max_rows)]


def _read_gaia_cache(path: Path) -> list[dict[str, Any]] | None:
    """The cached rows, or ``None`` when there is no usable file (a damaged file is just a miss)."""
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        rows = data["rows"]
        return rows if isinstance(rows, list) and rows else None
    except (OSError, ValueError, KeyError, TypeError):
        return None


def _write_gaia_cache(path: Path, rows: list[dict[str, Any]]) -> None:
    """Keep a cone for next time.  An empty answer is not kept (it may be a half-served page); a write error is not fatal."""
    if not rows:
        return
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_suffix(".json.tmp")
        tmp.write_text(json.dumps({"fetched_at": datetime.now(timezone.utc).isoformat(), "rows": rows}), encoding="utf-8")
        tmp.replace(path)
    except OSError as exc:
        log.warning("Gaia: could not save the cone to the cache (%s)", exc)


def _as_utc(dt: datetime) -> datetime:
    return dt.replace(tzinfo=timezone.utc) if dt.tzinfo is None else dt.astimezone(timezone.utc)


class CatalogClient:
    def __init__(self, settings: Settings):
        self.settings = settings
        self.offline = settings.offline_services
        self._horizons_cache: dict[tuple, list[dict]] = {}

    # ------------------------------------------------------------------ #
    # JPL Horizons
    # ------------------------------------------------------------------ #
    def horizons_ephemeris(
        self,
        designation: str,
        epochs: Sequence[datetime],
        location: str | None = None,
    ) -> list[dict[str, Any]]:
        """Topocentric ephemeris of a small body for the configured site.

        ``location`` is an MPC observatory code (e.g. ``"I41"`` = Palomar/ZTF) for archive data
        taken elsewhere; ``None`` uses the configured site.  Matters: a main-belt asteroid's
        parallax between sites is arcminutes.

        Returns one dict per epoch with ``ra_deg``, ``dec_deg``, ``rate_arcsec_per_min``,
        ``pa_deg``, ``v_mag``, ``delta_au`` (distance from the observer), ``r_au`` (distance
        from the Sun) and ``source``.
        """
        epochs = [_as_utc(e) for e in epochs]
        if self.offline:
            raise CatalogError(
                "JPL Horizons has no generic offline stand-in; a plugin that simulates "
                "bodies must supply its own ephemeris"
            )

        key = (designation, tuple(e.isoformat() for e in epochs), location)
        if key in self._horizons_cache:
            return self._horizons_cache[key]

        from astropy.time import Time
        from astroquery.jplhorizons import Horizons

        site: Any = location or {
            "lon": self.settings.site_longitude_deg,
            "lat": self.settings.site_latitude_deg,
            "elevation": self.settings.site_elevation_m / 1000.0,  # km
        }
        jd = [Time(e).jd for e in epochs]
        try:
            table = Horizons(id=designation, id_type="smallbody", location=site, epochs=jd).ephemerides(
                quantities="1,3,4,9,19,20"  # astrometric RA/DEC, rates, AZ/EL, V mag, r, delta
            )
        except Exception as exc:  # astroquery raises many unrelated types
            raise CatalogError(f"Horizons query for '{designation}' failed: {exc}") from exc

        out: list[dict[str, Any]] = []
        for row, epoch in zip(table, epochs):
            ra_rate = float(row["RA_rate"])  # arcsec/hr, already * cos(dec)
            dec_rate = float(row["DEC_rate"])  # arcsec/hr
            out.append(
                {
                    "designation": designation,
                    "epoch_iso": epoch.isoformat(),
                    "ra_deg": float(row["RA"]),
                    "dec_deg": float(row["DEC"]),
                    "rate_arcsec_per_min": float(np.hypot(ra_rate, dec_rate)) / 60.0,
                    "pa_deg": float(np.degrees(np.arctan2(ra_rate, dec_rate)) % 360.0),
                    "v_mag": float(row["V"]) if "V" in table.colnames and row["V"] is not None else None,
                    "delta_au": float(row["delta"]) if "delta" in table.colnames else None,  # distance from the observer
                    "r_au": float(row["r"]) if "r" in table.colnames else None,  # distance from the Sun
                    "elevation_deg": float(row["EL"]) if "EL" in table.colnames else None,
                    "source": "jpl-horizons",
                }
            )
        self._horizons_cache[key] = out
        return out

    # ------------------------------------------------------------------ #
    # Gaia DR3
    # ------------------------------------------------------------------ #
    def gaia_cone(
        self,
        ra_deg: float,
        dec_deg: float,
        radius_arcsec: float,
        g_mag_limit: float = 17.0,
        max_rows: int = 3000,
        *,
        target: dict | None = None,
        scene: SkyScene | None = None,
    ) -> list[dict[str, Any]]:
        """Gaia DR3 sources brighter than ``g_mag_limit`` inside the cone, brightest first.

        The rows are the VizieR copy of Gaia DR3 (Harvard mirror), tried up to three times; if VizieR still
        fails, the ESA archive answers the same cone.  A cone that was fetched once is kept on disk
        (``data/catalog_cache/gaia``): the sky around a target does not change, so a later plan or a later
        night reads the file instead of the network.
        ``target`` / ``scene`` are only used offline, to rebuild the synthetic sky.
        """
        if self.offline:
            return self._simulated_gaia(ra_deg, dec_deg, radius_arcsec, g_mag_limit, target, scene)

        cache = self._gaia_cache_path(ra_deg, dec_deg, radius_arcsec, g_mag_limit, max_rows)
        cached = _read_gaia_cache(cache)
        if cached is not None:
            log.info("Gaia: %d stars read from the local cache (%s)", len(cached), cache.name)
            return cached
        try:
            rows = _rows_from_vizier(
                _vizier_gaia_table(ra_deg, dec_deg, radius_arcsec, g_mag_limit, max_rows), g_mag_limit, max_rows
            )
        except CatalogError as vizier_error:
            log.warning("Gaia: VizieR failed (%s); asking the ESA archive", vizier_error)
            try:
                rows, complete = _esa_gaia_rows(ra_deg, dec_deg, radius_arcsec, g_mag_limit, max_rows)
            except CatalogError as esa_error:
                raise CatalogError(f"{vizier_error}; {esa_error}") from esa_error
            if not complete:
                return rows  # fewer stars than asked for: usable now, not kept as the answer to this cone
        _write_gaia_cache(cache, rows)
        return rows

    def _gaia_cache_path(self, ra_deg: float, dec_deg: float, radius_arcsec: float, g_mag_limit: float, max_rows: int) -> Path:
        key = f"{ra_deg:.6f}|{dec_deg:+.6f}|{float(radius_arcsec):.1f}|{float(g_mag_limit)}|{int(max_rows)}"
        digest = hashlib.sha1(key.encode()).hexdigest()[:16]
        return Path(self.settings.data_dir) / "catalog_cache" / "gaia" / f"{digest}.json"

    def _simulated_gaia(
        self, ra: float, dec: float, radius_arcsec: float, g_limit: float, target: dict | None,
        scene: SkyScene | None,
    ) -> list[dict]:
        if target is None:
            raise CatalogError("offline Gaia needs target= to rebuild the synthetic sky")
        from astropy import units as u
        from astropy.coordinates import SkyCoord

        cat = MockSky.from_target(target, scene=scene).star_catalog()
        idx = np.flatnonzero(cat["mag"] < g_limit)
        stars = SkyCoord(cat["ra"][idx] * u.deg, cat["dec"][idx] * u.deg)
        sep = SkyCoord(ra * u.deg, dec * u.deg).separation(stars).arcsec
        rows = [
            {
                "source_id": 9_000_000_000_000_000_000 + int(i),
                "ra_deg": float(cat["ra"][i]),
                "dec_deg": float(cat["dec"][i]),
                "g_mag": float(cat["mag"][i]),
                "pmra": 0.0,
                "pmdec": 0.0,
                "parallax_mas": None,
                "parallax_err_mas": None,
                "source": "simulated",
            }
            for i, s in zip(idx, sep)
            if s <= radius_arcsec
        ]
        rows.sort(key=lambda r: r["g_mag"])
        return rows
