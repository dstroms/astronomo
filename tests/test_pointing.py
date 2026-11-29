"""Where will the telescope point? (``core/pointing.py``, roadmap Phase 2.6.)

The numbers are checked against a value worked out by hand: a star on the meridian is due south at an altitude of
``90 - latitude + declination`` (north of the equator).  The right ascension that puts a star on the meridian is the
local sidereal time, taken from astropy here, which is independent of the code under test.
"""
from __future__ import annotations

from dataclasses import replace
from datetime import datetime, timedelta, timezone

import pytest

from core import pointing
from core.pointing import compass_word, predict_for_settings, predict_pointing

SITE = (40.0, -105.0, 1600.0)  # latitude 40: a star at declination 0 culminates 50 deg up, due south
WHEN = datetime(2026, 10, 28, 6, 0, tzinfo=timezone.utc)


def _meridian_ra(at: datetime) -> float:
    """The right ascension (deg) on the meridian at SITE at ``at``."""
    from astropy.time import Time

    return float(Time(at).sidereal_time("apparent", longitude=SITE[1]).deg)


def _window(hours_before: float, hours_after: float):
    transit = WHEN + timedelta(hours=hours_before)  # the star crosses the meridian at this instant
    return _meridian_ra(transit), transit - timedelta(hours=hours_before), transit + timedelta(hours=hours_after)


@pytest.mark.parametrize("az, word", [
    (0, "north"), (10, "north"), (44, "north-east"), (90, "east"), (135, "south-east"), (180, "south"),
    (225, "south-west"), (270, "west"), (315, "north-west"), (350, "north"), (360, "north"),
])
def test_compass_words_run_from_north_through_east(az, word):
    assert compass_word(az) == word


def test_a_star_on_the_meridian_is_due_south_at_ninety_minus_latitude():
    ra, start, end = _window(1.0, 1.0)  # transit in the middle of a two-hour window
    out = predict_pointing(ra, 0.0, start, end, SITE)
    assert out["status"] == "ok" and out["kind"] == "prediction"
    mid = out["points"][1]
    assert mid["label"] == "middle" and mid["compass"] == "south"
    assert mid["alt_deg"] == pytest.approx(50.0, abs=0.5)  # 90 - 40 + 0
    assert mid["az_deg"] == pytest.approx(180.0, abs=1.0)
    assert [p["label"] for p in out["points"]] == ["start", "middle", "end"]


def test_a_window_either_side_of_transit_starts_south_east_and_ends_south_west():
    ra, start, end = _window(2.0, 2.0)
    out = predict_pointing(ra, 0.0, start, end, SITE)
    first, _, last = out["points"]
    assert first["az_deg"] < 180.0 < last["az_deg"]  # azimuth grows from north through east, south, west
    assert first["compass"] in ("east", "south-east") and last["compass"] in ("south-west", "west")
    assert first["alt_deg"] < out["points"][1]["alt_deg"] > last["alt_deg"]
    assert "climbs to about" in out["text"] and "then falls" in out["text"]


def test_a_target_before_transit_is_climbing_and_one_after_is_falling():
    ra, start, end = _window(3.0, 0.0)
    assert "climbing" in predict_pointing(ra, 0.0, start, end, SITE)["text"]
    ra, start, end = _window(0.0, 3.0)
    assert "falling" in predict_pointing(ra, 0.0, start, end, SITE)["text"]


def test_a_line_that_stays_below_the_saved_horizon_is_said_to_cross_it():
    ra, start, end = _window(1.0, 1.0)  # about 50 deg up the whole time
    out = predict_pointing(ra, 0.0, start, end, SITE, horizon=((0.0, 60.0), (180.0, 60.0)))  # a 60 deg wall all round
    assert out["horizon_known"] and out["crosses_horizon"]
    assert all(p["clear"] is False and p["horizon_deg"] == pytest.approx(60.0) for p in out["points"])
    assert "crosses your saved horizon" in out["text"] and "blocked for about 100%" in out["text"]


def test_a_line_above_the_saved_horizon_says_how_much_room_there_is():
    ra, start, end = _window(1.0, 1.0)
    out = predict_pointing(ra, 0.0, start, end, SITE, horizon=((0.0, 20.0), (180.0, 20.0)))
    assert out["horizon_known"] and not out["crosses_horizon"]
    assert all(p["clear"] is True for p in out["points"])
    assert "stays above your saved horizon" in out["text"]


def test_a_tree_on_one_side_blocks_only_the_part_of_the_window_pointing_at_it():
    ra, start, end = _window(2.0, 2.0)  # about azimuth 137 at the start (41 deg up), 180 in the middle, 222 at the end
    tree = ((90.0, 5.0), (120.0, 70.0), (150.0, 70.0), (179.0, 5.0), (360.0, 5.0))  # a 70 deg tree from 120 to 150
    out = predict_pointing(ra, 0.0, start, end, SITE, horizon=tree)
    first, middle, last = out["points"]
    assert first["clear"] is False and middle["clear"] is True and last["clear"] is True
    assert out["crosses_horizon"] and "at the start it is" in out["text"]


def test_with_no_horizon_saved_it_gives_the_direction_and_says_obstacles_are_not_known():
    ra, start, end = _window(1.0, 1.0)
    out = predict_pointing(ra, 0.0, start, end, SITE)
    assert out["status"] == "ok" and not out["horizon_known"] and not out["crosses_horizon"]
    assert all(p["clear"] is None and p["horizon_deg"] is None for p in out["points"])
    assert "No horizon is saved" in out["text"] and "south" in out["text"]


@pytest.mark.parametrize("start, end, status", [
    (None, None, "no_window"), (None, "2026-10-28T08:00:00+00:00", "no_start"),
    ("2026-10-28T06:00:00+00:00", None, "no_end"), ("2026-10-28T08:00:00+00:00", "2026-10-28T06:00:00+00:00", "bad_window"),
    ("", "", "no_window"), ("not a time", "2026-10-28T08:00:00+00:00", "no_start"),
])
def test_a_missing_or_wrong_time_says_so_and_draws_no_point(start, end, status):
    out = predict_pointing(150.0, 10.0, start, end, SITE, name="Star")
    assert out["status"] == status and out["points"] == [] and out["track"] == []
    assert "Star" in out["text"] and "no direction is predicted" in out["text"]


def test_no_site_and_no_coordinates_give_no_points():
    assert predict_pointing(150.0, 10.0, "2026-10-28T06:00:00+00:00", "2026-10-28T08:00:00+00:00", None)["status"] == "no_site"
    out = predict_pointing(None, 10.0, "2026-10-28T06:00:00+00:00", "2026-10-28T08:00:00+00:00", SITE)
    assert out["status"] == "no_target" and out["points"] == []
    assert predict_pointing(float("nan"), 10.0, "2026-10-28T06:00:00+00:00", "2026-10-28T08:00:00+00:00", SITE)["status"] == "no_target"


def test_the_track_is_given_only_when_the_target_moves_a_lot():
    ra, start, end = _window(3.0, 3.0)
    long = predict_pointing(ra, 0.0, start, end, SITE)
    assert long["moves_a_lot"] and len(long["track"]) > 3
    assert long["track"][0]["at"] == long["points"][0]["at"] and long["track"][-1]["at"] == long["points"][2]["at"]
    ra, start, end = _window(0.1, 0.1)  # twelve minutes round the meridian
    short = predict_pointing(ra, 0.0, start, end, SITE)
    assert not short["moves_a_lot"] and short["track"] == []
    assert "barely changes" in short["text"]


def test_a_target_that_is_not_up_is_said_to_be_below_the_horizon():
    ra, start, end = _window(1.0, 1.0)
    out = predict_pointing((ra + 180.0) % 360.0, 0.0, start, end, SITE)  # on the other side of the sky
    assert out["points"][1]["alt_deg"] < 0 and "below the horizon" in out["text"]


def test_a_repeat_call_is_cached_but_a_caller_cannot_change_what_the_next_one_gets():
    ra, start, end = _window(1.0, 1.0)
    first = predict_pointing(ra, 0.0, start, end, SITE)
    first["points"][0]["when"] = "changed"
    first["points"].clear()
    again = predict_pointing(ra, 0.0, start, end, SITE)
    assert len(again["points"]) == 3 and "when" not in again["points"][0]


def test_the_prediction_says_what_it_is():
    ra, start, end = _window(1.0, 1.0)
    out = predict_pointing(ra, 0.0, start, end, SITE)
    assert "not a reading from the mount" in out["note"] and out["kind"] == "prediction"


def test_a_placeholder_site_counts_as_no_site_and_a_real_one_uses_its_saved_horizon(settings):
    ra, start, end = _window(1.0, 1.0)
    args = (ra, 0.0, start.isoformat(), end.isoformat())
    assert predict_for_settings(settings, *args)["status"] == "no_site"  # test settings are the placeholder
    real = replace(
        settings, site_source="file", site_latitude_deg=SITE[0], site_longitude_deg=SITE[1], site_elevation_m=SITE[2],
        site_horizon=((0.0, 60.0), (180.0, 60.0)),
    )
    out = predict_for_settings(real, *args)
    assert out["status"] == "ok" and out["crosses_horizon"]


def test_it_does_not_reach_for_the_telescope_or_a_plugin():
    import importlib

    source = importlib.import_module("core.pointing").__dict__
    assert not any(name in source for name in ("Telescope", "slew", "plugins"))
    assert pointing.NOTE
