"""A failed outside call is a named, saved, retryable state, and a retry finishes the same mission.

Gaia (through VizieR), Horizons and the forecast are outside services.  When one cannot be reached the frames are
already on disk, so the mission records what it waits on, shows it by name, and a person presses Retry (or runs
``--retry``) once the service answers.  A retry repeats only that step, never touches the telescope and never sends.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from core import outside_calls
from core.retry_mission import NoTelescope, retry_mission
from plugins import load_plugin
from dashboard.fleet import describe_state, display_state, fleet_row
from dashboard.vocab import lifecycle
from db.database import Database
from tests.conftest import run_graph
from tools.catalogs import CatalogError
from tools.weather import WeatherClient, WeatherUnavailable

MID = "m_wait"


def retry(settings, mission_id, **kwargs):
    return retry_mission(settings, mission_id, plugin_loader=load_plugin, **kwargs)


def _gaia_down(self, *args, **kwargs):
    raise CatalogError("Gaia DR3 cone search via VizieR failed: could not resolve vizier.cfa.harvard.edu")


# --------------------------------------------------------------------------- #
# The record itself
# --------------------------------------------------------------------------- #
def test_a_repeated_failure_updates_one_record_and_counts_the_tries():
    first = outside_calls.make_record("gaia", "the comparison stars", "cross_reference", "no route", observation_id=3, target="SZ Lyn")
    again = outside_calls.make_record("gaia", "the comparison stars", "cross_reference", "timed out", observation_id=3, target="SZ Lyn")
    records = outside_calls.upsert(outside_calls.upsert([], first), again)
    assert len(records) == 1
    assert records[0]["attempts"] == 2 and records[0]["error"] == "timed out" and records[0]["since"] == first["since"]
    other = outside_calls.make_record("horizons", "the ephemeris", "cross_reference", "x", observation_id=3)
    assert len(outside_calls.upsert(records, other)) == 2


def test_resolving_a_step_clears_only_that_step_and_observation():
    a = outside_calls.make_record("gaia", "p", "cross_reference", "e", observation_id=1)
    b = outside_calls.make_record("gaia", "p", "cross_reference", "e", observation_id=2)
    c = outside_calls.make_record("open_meteo", "p", "check_weather", "e")
    left = outside_calls.resolve([a, b, c], step="cross_reference", observation_id=1)
    assert [(r["step"], r["observation_id"]) for r in left] == [("cross_reference", 2), ("check_weather", None)]


def test_the_words_name_the_service_and_say_a_person_decides():
    rec = outside_calls.make_record("gaia", "the comparison stars", "cross_reference", "no route", target="SZ Lyn")
    assert outside_calls.headline(rec) == "waiting on Gaia DR3 (via VizieR)"
    text = outside_calls.sentence(rec)
    assert "Gaia DR3" in text and "SZ Lyn" in text and "Press Retry" in text and "nothing is retried on its own" in text
    assert outside_calls.summary_line([]) is None
    assert outside_calls.summary_line([rec, dict(rec, observation_id=9)]) == "waiting on Gaia DR3 (via VizieR)"
    assert outside_calls.summary_line([rec, outside_calls.make_record("open_meteo", "p", "check_weather", "e")]) == "waiting on 2 outside services"


def test_only_steps_that_work_from_saved_data_can_be_retried():
    assert outside_calls.is_retryable({"step": "cross_reference"}) and outside_calls.is_retryable({"step": "check_weather"})
    assert not outside_calls.is_retryable({"step": "execute_observation"})  # needs the mount


def test_a_plugin_notes_an_outside_failure_and_the_graph_takes_it_once(settings):
    from plugins import load_plugin

    p = load_plugin("variable_stars", settings)
    p.note_outside_failure("gaia", "the comparison stars", CatalogError("down"))
    taken = p.take_outside_failures()
    assert [t["service"] for t in taken] == ["gaia"] and taken[0]["error"] == "down"
    assert p.take_outside_failures() == []


def test_the_stand_in_telescope_refuses_every_use():
    with pytest.raises(RuntimeError, match="never touch the telescope"):
        NoTelescope().park()


# --------------------------------------------------------------------------- #
# A mission whose Gaia call fails, and its retry
# --------------------------------------------------------------------------- #
@pytest.fixture()
def waiting_mission(settings, monkeypatch):
    """A simulated variable-star night whose Gaia call failed.  Yields ``(settings, final_state)``; the harness is closed."""
    with monkeypatch.context() as mp:
        mp.setattr("tools.catalogs.CatalogClient.gaia_cone", _gaia_down)
        final, _seq, _arts, _h = run_graph(settings, "variable_stars", mid=MID)
    return settings, final


def _db(settings) -> Database:
    return Database(settings.db_path)


@pytest.mark.parametrize("plugin,services", [
    ("transit_finder", {"gaia"}),
    ("rubin_followup", {"gaia"}),
    ("asteroid_finder", {"gaia", "horizons"}),
])
def test_each_plugin_names_the_outside_call_that_failed(settings, monkeypatch, plugin, services):
    """Removing note_outside_failure from a plugin fails this: the mission never records that service."""
    if plugin == "rubin_followup":
        monkeypatch.setenv("ASTRONOMO_RUBIN_FRAMES", "8")

    def down(self, *args, **kwargs):
        raise CatalogError("could not resolve vizier.cfa.harvard.edu")

    def horizons_down(self, catalogs, designation, epochs, target):
        raise CatalogError("Horizons could not be reached")

    monkeypatch.setattr("tools.catalogs.CatalogClient.gaia_cone", down)
    if "horizons" in services:
        # A simulated night answers Horizons from its own sky. Raising here is the outage the except records.
        monkeypatch.setattr("plugins.asteroid_finder.plugin.AsteroidFinderPlugin._ephemeris", horizons_down)
    mid = f"m_{plugin}"
    final, _seq, _arts, _h = run_graph(settings, plugin, mid=mid, max_targets=1)
    db = _db(settings)
    try:
        waiting = db.get_mission(mid)["waiting_on"]
        assert final["status"] == "COMPLETE"
        assert waiting and {w["service"] for w in waiting} >= services
        assert all(w["step"] == "cross_reference" for w in waiting)
    finally:
        db.dispose()


def test_a_failed_gaia_call_ends_in_a_named_waiting_state(waiting_mission):
    settings, final = waiting_mission
    assert final["status"] == "COMPLETE"  # the data is saved and the files are written: nothing was lost
    db = _db(settings)
    try:
        mission = db.get_mission(MID)
        waiting = mission["waiting_on"]
        assert waiting and {w["service"] for w in waiting} == {"gaia"} and {w["step"] for w in waiting} == {"cross_reference"}
        assert all(w["attempts"] == 1 and w["observation_id"] and "vizier" in w["error"].lower() for w in waiting)
        row = fleet_row(mission, db.list_targets(MID))
        assert display_state(mission, "finished") == "WAITING_ON_SERVICE" and row["state"] == "WAITING_ON_SERVICE"
        assert lifecycle(row) == "attention"
        assert "Gaia DR3" in describe_state(row) and "Press Retry" in describe_state(row)
        log = Path(db.list_artifacts(MID, "mission_log")[0]["path"]).read_text()
        assert "Waiting on an outside service" in log and "Gaia DR3" in log
        assert all(a["status"] == "held" for a in db.list_artifacts(MID, "submission"))  # no magnitude, so no file
    finally:
        db.dispose()


def test_a_retry_that_fails_again_keeps_the_state_and_the_new_error(waiting_mission, monkeypatch):
    settings, _final = waiting_mission
    from tools.catalogs import CatalogClient

    monkeypatch.setattr("tools.catalogs.CatalogClient.gaia_cone", _gaia_down)
    result = retry(settings, MID, catalogs=CatalogClient(settings))
    assert not result.ok and result.still_waiting == 2 and result.finished == 0 and not result.rebuilt
    db = _db(settings)
    try:
        waiting = db.get_mission(MID)["waiting_on"]
        assert len(waiting) == 2 and all(w["attempts"] == 2 for w in waiting)
        assert any("Retried" in e["message"] and "still waiting" in e["message"] for e in db.list_logs(MID, kinds=["retry"]))
        assert all(a["status"] == "held" for a in db.list_artifacts(MID, "submission"))
    finally:
        db.dispose()


def test_a_plugin_bug_on_retry_keeps_the_waiting_state(waiting_mission, monkeypatch):
    settings, _final = waiting_mission

    def boom(self, findings, catalogs, target):
        raise RuntimeError("plugin bug")

    monkeypatch.setattr("plugins.variable_stars.plugin.VariableStarsPlugin.cross_reference", boom)
    result = retry(settings, MID)
    assert not result.ok and result.still_waiting == 2 and result.finished == 0 and not result.rebuilt
    db = _db(settings)
    try:
        waiting = db.get_mission(MID)["waiting_on"]
        assert len(waiting) == 2 and all(w["attempts"] == 1 and w["service"] == "gaia" for w in waiting)
        assert any("plugin bug" in e["message"] for e in db.list_logs(MID, kinds=["retry"]))
    finally:
        db.dispose()


def test_a_failed_rewrite_keeps_the_wait_and_the_old_file(waiting_mission, monkeypatch):
    settings, final = waiting_mission
    folder = Path(final["results_dir"])
    stale = folder / "DRAFT_keep.txt"
    stale.write_text("keep me")

    import sqlite3

    from langgraph.checkpoint.sqlite import SqliteSaver

    from core.graph import AstronomoRuntime, build_graph, mission_config
    from tools.catalogs import CatalogClient
    from tools.weather import WeatherClient
    from writer import LogWriter

    plugin = load_plugin("variable_stars", settings)
    runtime = AstronomoRuntime(
        settings=settings, plugin=plugin, telescope=NoTelescope(),  # type: ignore[arg-type]
        weather=WeatherClient(settings), catalogs=CatalogClient(settings),
        writer=LogWriter(settings), db=_db(settings), sleep_fn=lambda _s: None,
    )
    conn = sqlite3.connect(settings.checkpoint_path, check_same_thread=False)
    try:
        app = build_graph(runtime, SqliteSaver(conn))
        cfg = mission_config(MID)
        subs = list((app.get_state(cfg).values or {}).get("submissions") or [])
        subs.append({"file": stale.name, "attachments": [], "status": "draft"})
        app.update_state(cfg, {"submissions": subs}, as_node="write_log")
    finally:
        conn.close()
        runtime.db.dispose()

    def explode(rt, state):
        raise RuntimeError("disk full")

    monkeypatch.setattr("core.graph.package_submission", explode)
    result = retry(settings, MID)
    assert not result.ok and result.finished == 0 and result.still_waiting == 2 and not result.rebuilt
    assert any("could not be written again" in m for m in result.messages)
    assert stale.is_file() and stale.read_text() == "keep me"
    db = _db(settings)
    try:
        waiting = db.get_mission(MID)["waiting_on"]
        assert len(waiting) == 2 and all(w["attempts"] == 1 and w["service"] == "gaia" for w in waiting)
    finally:
        db.dispose()


def test_a_retry_that_works_finishes_the_same_mission(waiting_mission):
    settings, final = waiting_mission
    folder = Path(final["results_dir"])
    log_before = Path(final["mission_log"]["path"])
    assert not any(p.name.endswith("_AAVSO_Extended.txt") for p in folder.iterdir())

    result = retry(settings, MID)  # the service answers now (the simulated sky stands in for Gaia)
    assert result.ok and result.finished == 2 and result.still_waiting == 0 and result.rebuilt, result.messages
    assert any("Nothing was sent" in m for m in result.messages)

    db = _db(settings)
    try:
        mission = db.get_mission(MID)
        assert not mission["waiting_on"] and mission["status"] == "COMPLETE" and mission["id"] == MID
        assert display_state(mission, "finished") == "COMPLETE"
        subs = db.list_artifacts(MID, "submission")
        assert subs and all(a["status"] == "simulated" and a["path"] for a in subs)  # held before, a (simulated) file now
        assert all(Path(a["path"]).is_file() and Path(a["path"]).parent == folder for a in subs)
        assert all(o["crossref"].get("measurement", {}).get("mag") is not None for o in db.list_observations(MID))
        log_path = Path(db.list_artifacts(MID, "mission_log")[0]["path"])
        assert log_path == log_before  # the same log file, written in place (the night in its name is kept)
        text = log_path.read_text()
        assert "Retries" in text and "it worked" in text and "Waiting on an outside service" not in text
        assert any("Retried the catalogue check" in e["message"] for e in db.list_logs(MID, kinds=["retry"]))
    finally:
        db.dispose()
    assert not any(p.name.startswith("DRAFT_") for p in folder.iterdir())  # nothing stale is left behind

    again = retry(settings, MID)
    assert again.ok and "not waiting on anything" in again.messages[0]


def test_a_retry_is_refused_while_the_mission_is_running(waiting_mission):
    settings, _final = waiting_mission
    db = _db(settings)
    try:
        db.update_mission(MID, status="OBSERVING")
        assert db.claim_mission(MID, 1, "other-host", settings.lease_timeout_s)
    finally:
        db.dispose()
    result = retry(settings, MID)
    assert not result.ok and "still running" in result.messages[0]


def test_a_retry_of_an_unknown_mission_says_so(settings):
    result = retry(settings, "m_nope")
    assert not result.ok and "no mission m_nope" in result.messages[0]


def test_a_step_that_needs_the_mount_is_refused(settings):
    db = _db(settings)
    try:
        db.create_mission("m_mount", "variable_stars", True, {})
        db.update_mission("m_mount", status="COMPLETE", waiting_on=[
            outside_calls.make_record("gaia", "p", "execute_observation", "e"),
        ])
    finally:
        db.dispose()
    result = retry(settings, "m_mount")
    assert not result.ok and "needs the telescope" in result.messages[0]


# --------------------------------------------------------------------------- #
# The forecast
# --------------------------------------------------------------------------- #
def test_an_unreachable_forecast_is_named_and_a_retry_wakes_the_mission(settings, monkeypatch):
    def no_forecast(self):
        raise WeatherUnavailable("Open-Meteo could not be reached")

    with monkeypatch.context() as mp:
        mp.setattr(WeatherClient, "get_conditions", no_forecast)
        final, _seq, _arts, _h = run_graph(settings, "variable_stars", mid="m_cloud", max_targets=1)
    db = _db(settings)
    try:
        mission = db.get_mission("m_cloud")
        assert final["status"] == "SLEEP" and mission["status"] == "SLEEP"
        waiting = mission["waiting_on"]
        assert len(waiting) == 1 and waiting[0]["service"] == "open_meteo" and waiting[0]["step"] == "check_weather"
        assert display_state(mission, "idle") == "WAITING_ON_SERVICE"
    finally:
        db.dispose()

    result = retry(settings, "m_cloud")
    assert result.ok and any("--schedule" in m for m in result.messages)
    db = _db(settings)
    try:
        assert db.get_mission("m_cloud")["wake_at"] is not None
    finally:
        db.dispose()

    # The checkpoint may still name a later hour. Resume looks at the forecast, which answers, and the wait ends.
    from core.graph import run_mission
    from tests.conftest import Harness

    resumed_h = Harness(settings, load_plugin("variable_stars", settings))
    try:
        resumed = run_mission(resumed_h.app, "m_cloud", None)
    finally:
        resumed_h.close()
    db = _db(settings)
    try:
        mission = db.get_mission("m_cloud")
        assert resumed["status"] == "COMPLETE" and mission["status"] == "COMPLETE"
        assert not mission["waiting_on"]
    finally:
        db.dispose()


# --------------------------------------------------------------------------- #
# The dashboard and the command line
# --------------------------------------------------------------------------- #
def test_the_dashboard_offers_retry_and_runs_it(waiting_mission, monkeypatch):
    settings, _final = waiting_mission
    import config
    from fastapi.testclient import TestClient

    from dashboard.api.app import create_app

    # The app rebuilds settings from the environment. Keep Gaia on the simulated sky, or this test calls VizieR.
    real_get_settings = config.get_settings

    def offline_settings(**overrides):
        overrides.setdefault("offline_services", True)
        overrides.setdefault("mock_mode", True)
        return real_get_settings(**overrides)

    monkeypatch.setattr(config, "get_settings", offline_settings)
    client = TestClient(create_app(data_dir=settings.data_dir, serve_frontend=False))
    body = client.get(f"/api/v1/missions/{MID}").json()
    waiting = body["row"]["waiting_on"]
    assert waiting["headline"] == "waiting on Gaia DR3 (via VizieR)" and waiting["can_retry"]
    assert body["row"]["state"] == "WAITING_ON_SERVICE"
    done = client.post(f"/api/v1/missions/{MID}/retry").json()
    assert done["ok"] and done["finished"] == 2 and done["rebuilt"]
    assert client.get(f"/api/v1/missions/{MID}").json()["row"]["waiting_on"] is None
    assert client.post(f"/api/v1/missions/{MID}/retry").status_code == 409  # nothing is waiting any more
    assert client.post("/api/v1/missions/m_nope/retry").status_code == 404


def test_the_command_line_retries_and_reports(waiting_mission, capsys):
    settings, _final = waiting_mission
    import main

    assert main.run_retry_cli(settings, MID) == main.EXIT_OK
    out = capsys.readouterr().out
    assert "it worked" in out and "Nothing was sent" in out
    assert main.run_retry_cli(settings, "m_nope") == main.EXIT_FAILED
