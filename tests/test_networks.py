"""Cached downloads and the MPC NEO Confirmation Page.

The network is never used. ``core.networks._http_get_text`` is replaced (the conftest already makes it an outage).
The NEOCP sample uses 99.9 for an unknown magnitude and decimal hours for RA.
"""

import json
import os
import time

import pytest

from core import networks
from core.networks import NetworkError, check_network_block, fetch_text, network_block, normalize_name
from plugins.asteroid_finder import mpc

LIST_URL = "http://lists.example/planets"
LIST_BODY = "the list\n"

NEOCP = json.dumps([
    {"Temp_Desig": "P22abcd", "R.A.": 6.5, "Decl.": 12.0, "V": 14.2, "Score": 80, "NObs": 12, "Arc": 1.2,
     "Not_Seen_dys": 0.4, "H": 22.0, "Updated": "2026 Oct 21.1"},
    {"Temp_Desig": "P22faint", "R.A.": 7.0, "Decl.": 10.0, "V": 21.5, "Score": 90, "NObs": 5, "Arc": 0.3,
     "Not_Seen_dys": 0.2, "H": 25.0},
    {"Temp_Desig": "P22old", "R.A.": 8.0, "Decl.": 5.0, "V": 15.0, "Score": 70, "NObs": 9, "Arc": 2.0,
     "Not_Seen_dys": 6.0, "H": 21.0},
    {"Temp_Desig": "P22nomag", "R.A.": 9.0, "Decl.": 5.0, "V": 99.9, "Score": 70, "NObs": 9, "Arc": 2.0,
     "Not_Seen_dys": 0.1, "H": 21.0},
    {"Temp_Desig": "P22lowscore", "R.A.": 10.0, "Decl.": 5.0, "V": 14.0, "Score": 10, "NObs": 9, "Arc": 2.0,
     "Not_Seen_dys": 0.1, "H": 21.0},
    {"Temp_Desig": "bad", "R.A.": 99.0, "Decl.": 5.0},  # RA out of range: skipped
])


@pytest.fixture()
def served(monkeypatch):
    """Serve the samples by URL; ``served`` records what was requested."""
    calls = []

    def get(url, params, timeout):
        calls.append(url)
        if url == LIST_URL:
            return LIST_BODY
        if url == mpc.NEOCP_URL:
            return NEOCP
        raise NetworkError(f"unexpected URL {url}")

    monkeypatch.setattr(networks, "_http_get_text", get)
    return calls


# --------------------------------------------------------------------------- #
# core.networks
# --------------------------------------------------------------------------- #
def test_fetch_text_caches_and_reuses_a_fresh_copy(tmp_path, served):
    path = tmp_path / "c" / "list.json"
    text, meta = fetch_text(LIST_URL, path, ttl_s=3600)
    assert text == LIST_BODY and meta["from_cache"] is False and meta["stale"] is False and path.is_file()
    text2, meta2 = fetch_text(LIST_URL, path, ttl_s=3600)
    assert text2 == LIST_BODY and meta2["from_cache"] is True and meta2["stale"] is False
    assert served == [LIST_URL]  # the second call never touched the network


def test_fetch_text_falls_back_to_a_stale_copy_and_says_so(tmp_path, monkeypatch):
    path = tmp_path / "list.json"
    path.write_text("yesterday's list")
    old = time.time() - 3 * 86400
    os.utime(path, (old, old))  # expired for a 1 h ttl
    text, meta = fetch_text(LIST_URL, path, ttl_s=3600)  # the conftest default is an outage
    assert text == "yesterday's list" and meta["stale"] is True and meta["from_cache"] is True
    assert meta["retrieved_utc"].startswith(time.strftime("%Y", time.gmtime(old)))


def test_fetch_text_with_no_cache_and_an_outage_raises(tmp_path):
    with pytest.raises(NetworkError, match="blocked"):
        fetch_text(LIST_URL, tmp_path / "none.json", ttl_s=3600)
    assert not (tmp_path / "none.json").exists()


def test_fetch_text_never_leaves_a_half_written_file(tmp_path, served):
    path = tmp_path / "list.json"
    fetch_text(LIST_URL, path, ttl_s=0)
    assert sorted(p.name for p in tmp_path.iterdir()) == ["list.json"]


def test_normalize_name_makes_the_lists_agree():
    assert normalize_name("WASP-12b") == normalize_name("WASP-12 b") == normalize_name("wasp_12 B")


def test_network_block_validation():
    block = network_block(["exoclock"], networks.TASK_EPHEMERIS, "why", score=1.5, terms={"staleness": 1.5})
    assert check_network_block("T", block)["task"] == "ephemeris_refinement"
    with pytest.raises(ValueError):
        network_block(["exoclock"], "not a task", "why")
    for bad in (None, {}, {**block, "sources": []}, {**block, "task": "x"}, {**block, "reason": ""}):
        with pytest.raises(Exception):
            check_network_block("T", bad)


# --------------------------------------------------------------------------- #
# MPC NEOCP
# --------------------------------------------------------------------------- #
def test_parse_neocp_converts_units_and_skips_bad_entries():
    rows = {r["temp_desig"]: r for r in mpc.parse_neocp(NEOCP)}
    assert "bad" not in rows and len(rows) == 5
    assert rows["P22abcd"]["ra_deg"] == pytest.approx(97.5)  # hours -> degrees
    assert rows["P22nomag"]["v_mag"] is None  # 99.9 means "unknown"
    with pytest.raises(NetworkError):
        mpc.parse_neocp("{}")
    with pytest.raises(NetworkError, match="not JSON"):
        mpc.parse_neocp("nope")


def test_usable_neocp_entries_are_bright_recent_and_likely():
    rows = mpc.parse_neocp(NEOCP)
    assert [r["temp_desig"] for r in mpc.usable(rows, max_v=15.0, max_not_seen_d=1.5)] == ["P22lowscore", "P22abcd"]
    assert [r["temp_desig"] for r in mpc.usable(rows, max_v=15.0, max_not_seen_d=1.5, min_score=50)] == ["P22abcd"]
    assert mpc.usable(rows, max_v=10.0, max_not_seen_d=1.5) == []  # the usual night: nothing within reach
    text = mpc.reason(mpc.usable(rows, max_v=15.0, max_not_seen_d=1.5)[1], 1.5)
    assert "P22abcd" in text and "NEO Confirmation Page" in text


def test_fetch_neocp_caps_the_cache_lifetime_at_an_hour(tmp_path, served):
    path = tmp_path / "networks" / "neocp.json"
    mpc.fetch_neocp(tmp_path, ttl_s=30 * 3600.0)
    old = time.time() - 2 * 3600  # two hours old: expired for the NEOCP even though the global ttl is 30 h
    os.utime(path, (old, old))
    mpc.fetch_neocp(tmp_path, ttl_s=30 * 3600.0)
    assert served.count(mpc.NEOCP_URL) == 2
