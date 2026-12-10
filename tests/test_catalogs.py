"""The Gaia cone is the Harvard VizieR copy of Gaia DR3, brightest stars first."""

from dataclasses import replace
from io import BytesIO

import numpy as np
import pytest
import requests
from astropy.io.votable import from_table
from astropy.table import MaskedColumn, Table

from tools import catalogs
from tools.catalogs import ESA_GAIA_TAP_URL, VIZIER_GAIA_URL, CatalogClient, CatalogError


@pytest.fixture(autouse=True)
def _no_waiting_between_tries(monkeypatch):
    monkeypatch.setattr(catalogs, "VIZIER_RETRY_DELAYS_S", (0.0, 0.0))


_ROWS = [
    {"Source": 1, "RA_ICRS": 10.1, "DE_ICRS": -20.2, "Gmag": 11.5, "BP-RP": 0.4, "pmRA": 3.0, "pmDE": 1.0, "Plx": 8.0, "e_Plx": 0.1},
]


def _http_error(status: int) -> requests.HTTPError:
    class Resp:
        status_code = status

    return requests.HTTPError(f"{status} Server Error", response=Resp())


def _ok(content: bytes = b"", text: str = ""):
    class Response:
        def raise_for_status(self):
            return None

    r = Response()
    r.content, r.text = content, text
    return r


def _live(settings):
    return CatalogClient(replace(settings, offline_services=False))


def _votable(rows: list[dict]) -> bytes:
    table = Table()
    for name in ("Source", "RA_ICRS", "DE_ICRS", "Gmag", "BP-RP", "pmRA", "pmDE", "Plx", "e_Plx"):
        values = [row[name] for row in rows]
        if any(value is None for value in values):
            data = [np.nan if value is None else value for value in values]
            mask = [value is None for value in values]
            table[name] = MaskedColumn(data, mask=mask)
        else:
            table[name] = values
    buffer = BytesIO()
    from_table(table).to_xml(buffer)
    return buffer.getvalue()


def test_the_gaia_cone_reads_the_brightest_stars_from_the_harvard_mirror(settings, monkeypatch):
    body = _votable([
        {"Source": 2, "RA_ICRS": 10.5, "DE_ICRS": -20.25, "Gmag": 14.0, "BP-RP": None,
         "pmRA": 1.5, "pmDE": -0.5, "Plx": None, "e_Plx": 0.2},
        {"Source": 1, "RA_ICRS": 10.1, "DE_ICRS": -20.2, "Gmag": 11.5, "BP-RP": 0.4,
         "pmRA": 3.0, "pmDE": 1.0, "Plx": 8.0, "e_Plx": 0.1},
        {"Source": 3, "RA_ICRS": 10.2, "DE_ICRS": -20.1, "Gmag": 16.2, "BP-RP": 1.0,
         "pmRA": 0.0, "pmDE": 0.0, "Plx": 1.0, "e_Plx": 0.3},
    ])
    captured = {}

    def post(url, data, timeout):
        captured["url"] = url
        captured["data"] = data
        captured["timeout"] = timeout

        class Response:
            content = body

            def raise_for_status(self):
                return None

        return Response()

    monkeypatch.setattr(requests, "post", post)
    rows = CatalogClient(replace(settings, offline_services=False)).gaia_cone(10.0, -20.0, 90.0, 16.0, max_rows=10)

    assert captured["url"] == VIZIER_GAIA_URL
    sent = dict(captured["data"])
    assert sent["-source"] == "I/355/gaiadr3"
    assert sent["-c"] == "10.000000 -20.000000"
    assert sent["-c.rs"] == "90.0"
    assert sent["-out.max"] == "10"
    assert sent["-sort"] == "Gmag"
    assert sent["Gmag"] == "<16.0"
    assert [row["source_id"] for row in rows] == [1, 2]
    assert rows[0]["g_mag"] == 11.5 and rows[0]["bp_rp"] == 0.4
    assert rows[0]["parallax_mas"] == 8.0 and rows[0]["source"] == "gaia-dr3"
    assert rows[1]["bp_rp"] is None and rows[1]["parallax_mas"] is None


def test_a_vizier_outage_is_a_catalog_error(settings, monkeypatch):
    def post(url, data, timeout):
        raise requests.ConnectionError("harvard unreachable")

    monkeypatch.setattr(requests, "post", post)
    with pytest.raises(CatalogError, match="via VizieR"):
        CatalogClient(replace(settings, offline_services=False)).gaia_cone(10.0, -20.0, 90.0, 16.0)


def test_a_vizier_503_is_tried_again_and_the_second_try_is_used(settings, monkeypatch):
    calls = []

    def post(url, data, timeout):
        calls.append(url)
        if len(calls) == 1:
            raise _http_error(503)
        return _ok(content=_votable(_ROWS))

    monkeypatch.setattr(requests, "post", post)
    rows = _live(settings).gaia_cone(10.0, -20.0, 90.0, 16.0)
    assert calls == [VIZIER_GAIA_URL, VIZIER_GAIA_URL]
    assert [r["source_id"] for r in rows] == [1]


def test_a_client_error_is_not_retried_and_goes_to_the_esa_archive(settings, monkeypatch):
    calls = []
    esa_csv = (
        "source_id,ra,dec,phot_g_mean_mag,bp_rp,pmra,pmdec,parallax,parallax_error\n"
        "7,10.2,-20.1,12.5,0.9,1.0,2.0,,0.05\n"
        "6,10.1,-20.2,10.5,,0.0,0.0,3.0,0.02\n"
    )

    def post(url, data, timeout):
        calls.append(url)
        if url == VIZIER_GAIA_URL:
            raise _http_error(404)
        return _ok(text=esa_csv)

    monkeypatch.setattr(requests, "post", post)
    rows = _live(settings).gaia_cone(10.0, -20.0, 90.0, 16.0)
    assert calls == [VIZIER_GAIA_URL] + [ESA_GAIA_TAP_URL] * 4  # one VizieR try (a 404 is not retried), then ESA's steps
    assert [r["source_id"] for r in rows] == [6, 7]  # brightest first
    assert rows[0]["bp_rp"] is None and rows[1]["parallax_mas"] is None and rows[0]["source"] == "gaia-dr3"


def test_vizier_is_tried_three_times_before_the_esa_archive(settings, monkeypatch):
    calls = []

    def post(url, data, timeout):
        calls.append(url)
        if url == VIZIER_GAIA_URL:
            raise _http_error(503)
        return _ok(text="source_id,ra,dec,phot_g_mean_mag,bp_rp,pmra,pmdec,parallax,parallax_error\n")

    monkeypatch.setattr(requests, "post", post)
    assert _live(settings).gaia_cone(10.0, -20.0, 90.0, 16.0) == []
    assert calls == [VIZIER_GAIA_URL] * 3 + [ESA_GAIA_TAP_URL] * 4


def test_a_vizier_gateway_timeout_goes_straight_to_the_esa_archive(settings, monkeypatch):
    """A 504 means the query is too big for the gateway; the same request would take another minute to fail."""
    calls = []

    def post(url, data, timeout):
        calls.append(url)
        if url == VIZIER_GAIA_URL:
            raise _http_error(504)
        return _ok(text="source_id,ra,dec,phot_g_mean_mag,bp_rp,pmra,pmdec,parallax,parallax_error\n5,10.0,-20.0,9.0,,,,,\n")

    monkeypatch.setattr(requests, "post", post)
    rows = _live(settings).gaia_cone(10.0, -20.0, 90.0, 16.0)
    assert calls[0] == VIZIER_GAIA_URL and calls[1:] == [ESA_GAIA_TAP_URL] * 4
    assert [r["source_id"] for r in rows] == [5]


def test_the_esa_archive_is_asked_for_bright_stars_first_and_stops_when_that_fills_the_cap(settings, monkeypatch):
    queries = []

    def post(url, data, timeout):
        if url == VIZIER_GAIA_URL:
            raise _http_error(504)
        queries.append(data["QUERY"])
        header = "source_id,ra,dec,phot_g_mean_mag,bp_rp,pmra,pmdec,parallax,parallax_error\n"
        body = "".join(f"{i},10.0,-20.0,{9.0 + i / 10},,,,,\n" for i in range(3))
        return _ok(text=header + body)

    monkeypatch.setattr(requests, "post", post)
    rows = _live(settings).gaia_cone(10.0, -20.0, 90.0, 15.5, max_rows=3)
    assert len(queries) == 1 and "phot_g_mean_mag < 10.0" in queries[0] and "TOP 3 " in queries[0]
    assert [r["source_id"] for r in rows] == [0, 1, 2]


def test_when_both_services_fail_the_error_names_both(settings, monkeypatch):
    def post(url, data, timeout):
        raise _http_error(504)

    monkeypatch.setattr(requests, "post", post)
    with pytest.raises(CatalogError) as err:
        _live(settings).gaia_cone(10.0, -20.0, 90.0, 16.0)
    assert "via VizieR" in str(err.value) and "ESA archive" in str(err.value)


def test_a_cone_that_was_fetched_once_is_read_from_disk_next_time(settings, monkeypatch):
    calls = []

    def post(url, data, timeout):
        calls.append(url)
        return _ok(content=_votable(_ROWS))

    monkeypatch.setattr(requests, "post", post)
    first = _live(settings).gaia_cone(10.0, -20.0, 90.0, 16.0)

    def down(url, data, timeout):
        raise requests.ConnectionError("no network")

    monkeypatch.setattr(requests, "post", down)
    again = _live(settings).gaia_cone(10.0, -20.0, 90.0, 16.0)  # a new client, so only the file can answer
    assert again == first and len(calls) == 1
    with pytest.raises(CatalogError):  # a different cone is not in the cache
        _live(settings).gaia_cone(10.0, -20.0, 120.0, 16.0)


def test_an_empty_answer_and_a_damaged_cache_file_are_not_trusted(settings, monkeypatch):
    monkeypatch.setattr(requests, "post", lambda url, data, timeout: _ok(content=_votable(_ROWS)))
    client = _live(settings)
    path = client._gaia_cache_path(10.0, -20.0, 90.0, 16.0, 3000)
    path.parent.mkdir(parents=True)
    path.write_text("{not json", encoding="utf-8")
    assert [r["source_id"] for r in client.gaia_cone(10.0, -20.0, 90.0, 16.0)] == [1]  # the bad file was a miss, then replaced
    assert catalogs._read_gaia_cache(path) is not None
    catalogs._write_gaia_cache(path.with_name("empty.json"), [])
    assert not path.with_name("empty.json").exists()


def test_when_esa_times_out_on_a_fainter_step_the_bright_stars_are_used_but_not_kept(settings, monkeypatch):
    steps = []

    def post(url, data, timeout):
        if url == VIZIER_GAIA_URL:
            raise _http_error(504)
        steps.append(data["QUERY"])
        if len(steps) >= 3:  # the G < 12 step: the archive's own 60 s limit
            raise requests.HTTPError("408 Client Error", response=type("R", (), {"status_code": 408})())
        header = "source_id,ra,dec,phot_g_mean_mag,bp_rp,pmra,pmdec,parallax,parallax_error\n"
        n = len(steps)
        return _ok(text=header + "".join(f"{n}{i},10.0,-20.0,{8.0 + i / 10},,,,,\n" for i in range(n)))

    monkeypatch.setattr(requests, "post", post)
    client = _live(settings)
    rows = client.gaia_cone(10.0, -20.0, 90.0, 15.5, max_rows=100)
    assert len(rows) == 2 and len(steps) == 3  # the G < 11 step's rows; G < 10 gave 1, G < 11 gave 2
    assert not client._gaia_cache_path(10.0, -20.0, 90.0, 15.5, 100).exists()  # a short answer is not kept for next time
