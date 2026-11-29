"""The pointing prediction on a plan and on a mission overview (roadmap Phase 2.6).

The sums are tested in ``test_pointing.py``.  These tests check that the dashboard shows them for every target a plan
or a mission will visit, that a missing site or window is said and not guessed, and that asking never changes a plan.
"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone

from core.site import save_site_file
from dashboard.api.app import create_app
from db.database import Database


def _client(tmp_path):
    from fastapi.testclient import TestClient

    return TestClient(create_app(data_dir=tmp_path, serve_frontend=False))


def _seed(tmp_path):
    start = datetime.now(timezone.utc) + timedelta(hours=2)
    window = {"window_start": start.isoformat(), "window_end": (start + timedelta(hours=3)).isoformat()}
    db = Database(str(tmp_path / "astronomo.sqlite"))
    try:
        plan, _ = db.plan_observation("variable_stars", {"name": "RR Lyr", "ra_deg": 291.4, "dec_deg": 42.8, **window})
        db.create_mission("m_two", "variable_stars", True, None)
        db.save_targets("m_two", [
            {"name": "With window", "ra_deg": 291.4, "dec_deg": 42.8, **window},
            {"name": "No window", "ra_deg": 10.0, "dec_deg": 20.0},
        ])
        db.update_mission("m_two", status="COMPLETE")
    finally:
        db.dispose()
    return plan


def _plan_card(client):
    live = client.get("/api/v1/tonight").json()["plans"]["live"]
    assert len(live) == 1
    return live[0]


def test_with_no_site_set_a_plan_and_a_mission_say_so_and_give_no_points(tmp_path):
    _seed(tmp_path)  # no site file: the placeholder site
    client = _client(tmp_path)
    plan = _plan_card(client)["pointing"]
    assert plan["status"] == "no_site" and plan["points"] == [] and "No observing site is set" in plan["text"]
    targets = client.get("/api/v1/missions/m_two").json()["targets"]
    assert [t["pointing"]["status"] for t in targets] == ["no_site", "no_site"]


def test_a_plan_shows_direction_height_and_the_horizon_check(tmp_path):
    save_site_file(tmp_path, "Test yard", 40.0, -105.0, 1600.0, horizon=[[0, 5], [180, 5]])
    _seed(tmp_path)
    pointing = _plan_card(_client(tmp_path))["pointing"]
    assert pointing["status"] == "ok" and pointing["kind"] == "prediction"
    assert [p["label"] for p in pointing["points"]] == ["start", "middle", "end"]
    assert all(p["compass"] and p["alt_deg"] is not None and p["when"] for p in pointing["points"])
    assert pointing["horizon_known"] is True and "not a reading from the mount" in pointing["note"]


def test_a_plan_that_points_into_a_saved_obstruction_says_it_crosses_the_horizon(tmp_path):
    save_site_file(tmp_path, "Walled yard", 40.0, -105.0, 1600.0, horizon=[[0, 80], [180, 80]])
    _seed(tmp_path)
    pointing = _plan_card(_client(tmp_path))["pointing"]
    assert pointing["crosses_horizon"] is True and "crosses your saved horizon" in pointing["text"]


def test_with_no_horizon_saved_a_plan_gives_the_direction_and_says_obstacles_are_not_known(tmp_path):
    save_site_file(tmp_path, "Open yard", 40.0, -105.0, 1600.0)
    _seed(tmp_path)
    pointing = _plan_card(_client(tmp_path))["pointing"]
    assert pointing["status"] == "ok" and pointing["horizon_known"] is False
    assert "No horizon is saved" in pointing["text"]


def test_every_target_in_a_mission_gets_an_answer_and_one_with_no_window_draws_no_point(tmp_path):
    save_site_file(tmp_path, "Test yard", 40.0, -105.0, 1600.0)
    _seed(tmp_path)
    targets = _client(tmp_path).get("/api/v1/missions/m_two").json()["targets"]
    assert [t["name"] for t in targets] == ["With window", "No window"]
    first, second = (t["pointing"] for t in targets)
    assert first["status"] == "ok" and len(first["points"]) == 3
    assert second["status"] == "no_window" and second["points"] == []
    assert "No window" in second["text"] and "no direction is predicted" in second["text"]


def test_asking_for_a_prediction_leaves_the_plan_and_the_mission_as_they_were(tmp_path):
    save_site_file(tmp_path, "Test yard", 40.0, -105.0, 1600.0)
    plan = _seed(tmp_path)

    def snapshot():
        db = Database(str(tmp_path / "astronomo.sqlite"))
        try:
            return db.get_planned(plan["id"]), db.get_mission("m_two"), db.list_targets("m_two")
        finally:
            db.dispose()

    before = snapshot()
    client = _client(tmp_path)
    client.get("/api/v1/tonight")
    client.get("/api/v1/missions/m_two")
    assert snapshot() == before
    assert before[0]["status"] == "PLANNED"
