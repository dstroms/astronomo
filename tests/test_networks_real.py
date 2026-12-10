"""Cached downloads against a blocked page, and the real NEOCP sample.

The exoplanet list parsers left with the transit plugin. What stays is the shared download
gate and the NEO Confirmation Page sample.
"""

from pathlib import Path

import pytest

from core import networks
from plugins.asteroid_finder import mpc

DATA = Path(__file__).parent / "data"


def test_fetch_text_validate_only_gates_fresh_downloads(tmp_path, monkeypatch):
    calls = []
    monkeypatch.setattr(networks, "_http_get_text", lambda url, params, timeout: "payload")

    def validate(text):
        calls.append(text)
        if text != "payload":
            raise ValueError("bad")

    path = tmp_path / "x.txt"
    text, meta = networks.fetch_text("http://x", path, ttl_s=3600, validate=validate)
    assert text == "payload" and calls == ["payload"] and not meta["from_cache"]
    networks.fetch_text("http://x", path, ttl_s=3600, validate=validate)  # fresh cache: no download, no re-validation
    assert calls == ["payload"]


def test_the_real_neocp_feed_parses_with_ra_in_hours():
    """Eight rows copied unchanged from https://minorplanetcenter.net/Extended_Files/neocp.json (2026-10-28)."""
    import json

    text = (DATA / "neocp_real.json").read_text()
    rows = mpc.parse_neocp(text)
    assert len(rows) == 8
    for raw, row in zip(json.loads(text), rows):
        assert row["temp_desig"] == raw["Temp_Desig"]
        assert row["ra_deg"] == pytest.approx(raw["R.A."] * 15.0)  # the feed's RA is decimal hours
        assert 0 <= row["ra_deg"] < 360 and -90 <= row["dec_deg"] <= 90
        assert row["v_mag"] is None or row["v_mag"] < 30
