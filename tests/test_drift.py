"""Keeping the field on the target through a sequence (issue 19): when to act, what is refused, and the whole loop."""

import math
from dataclasses import replace
from types import SimpleNamespace

import numpy as np
import pytest

from core import drift
from core.drift import DriftGuard, follow_drift
from tools.telescope import StopRequested, TelescopeError

SCALE = 2.245


class _Telescope:
    def __init__(self, error=None):
        self.moves, self.error = [], error

    def recentre(self, ra, dec):
        if self.error:
            raise self.error
        self.moves.append((ra, dec))


class _Watcher:
    def __init__(self):
        self.reset = 0

    def expect_reference(self):
        self.reset += 1


class _Db:
    def __init__(self):
        self.logs = []

    def add_log(self, mission_id, message, **kw):
        self.logs.append((message, kw.get("level")))


def _row(dx, dy=0.0, **extra):
    return {"index": 5, "dx_px": dx, "dy_px": dy, **extra}


def _point(miss_px, **extra):
    return {"status": "matched", "target_offset_arcsec": miss_px * SCALE, "next_ra_deg": 330.1, "next_dec_deg": 44.9, **extra}


@pytest.fixture()
def run(monkeypatch):
    """``run(row, point, ...)`` -> (slewed, guard, rt, watcher, row): follow_drift with the solve replaced by ``point``."""

    def go(row, point, guard=None, telescope=None, index=5):
        monkeypatch.setattr(drift, "load_image", lambda path: (np.zeros((60, 40)), {"PIXSCALE": SCALE}))
        monkeypatch.setattr(drift.setup_checks, "locate_frame", lambda *a, **k: point)
        rt = SimpleNamespace(settings=SimpleNamespace(), telescope=telescope or _Telescope(), catalogs=None, db=_Db())
        guard = guard or DriftGuard(threshold_px=150.0)
        watcher = _Watcher()
        slewed = follow_drift(rt, {"mission_id": "m1"}, {"name": "T", "ra_deg": 330.0, "dec_deg": 45.0}, guard, watcher, row, index, "f.fits")
        return slewed, guard, rt, watcher, row

    return go


# --------------------------------------------------------------------------- #
# When to act
# --------------------------------------------------------------------------- #
def test_it_acts_only_past_the_threshold():
    g = DriftGuard(threshold_px=150.0)
    assert not g.due(3, _row(100.0, 90.0))  # 134 px
    assert g.due(3, _row(100.0, 120.0))  # 156 px


def test_it_never_acts_on_frame_one_or_when_switched_off():
    assert not DriftGuard(threshold_px=150.0).due(0, _row(900.0))
    assert not DriftGuard(threshold_px=150.0).due(0, {"index": 0, "error": "only 1 of the followed stars were found"})
    assert not DriftGuard(threshold_px=150.0).due(4, {"index": 4})  # nothing measured and no error
    assert not DriftGuard(threshold_px=0.0).due(4, {"index": 4, "error": "only 1 of the followed stars were found"})


def test_a_lost_follow_is_acted_on_even_when_the_drift_is_small_or_missing():
    g = DriftGuard(threshold_px=150.0)
    assert g.due(4, {"index": 4, "error": "only 1 of the followed stars were found"})
    assert g.due(4, _row(2.0, flux_rel=0.01, sky_rel=1.01)), "a match that keeps the place but not the light"
    assert not g.due(4, _row(2.0, flux_rel=0.9, sky_rel=1.01))


def test_it_waits_between_tries_and_stops_at_the_cap():
    g = DriftGuard(threshold_px=150.0, max_recentres=2, min_gap_frames=3)
    assert g.due(4, _row(400.0))
    g.attempts, g.last_try = 1, 4
    assert not g.due(5, _row(400.0)) and not g.due(6, _row(400.0)) and g.due(7, _row(400.0))
    g.attempts, g.last_try = 2, 7
    assert not g.due(20, _row(400.0)), "the cap is per sequence"


def test_the_guard_comes_from_the_settings(settings):
    g = DriftGuard.from_settings(replace(settings, field_recentre_px=80.0, field_recentre_max=3, field_recentre_min_gap=1))
    assert (g.threshold_px, g.max_recentres, g.min_gap_frames) == (80.0, 3, 1)
    assert settings.field_recentre_px == 150.0 and settings.field_recentre_max == 12


# --------------------------------------------------------------------------- #
# What it does
# --------------------------------------------------------------------------- #
def test_a_drifted_frame_is_solved_and_the_mount_slewed_to_the_command_that_centres_it(run):
    slewed, guard, rt, watcher, row = run(_row(300.0, 40.0), _point(miss_px=300.0))
    assert slewed and rt.telescope.moves == [(330.1, 44.9)]
    assert watcher.reset == 1, "the watcher is told to look for the stars back near frame 1"
    assert row["recentred"] is True and "slewed to RA 330.1000" in row["drift_note"]
    assert guard.slews == 1 and guard.attempts == 1 and guard.events[0]["frame"] == 6
    message, level = rt.db.logs[0]
    assert message.startswith("Re-centring 1/12 after frame 6:") and level == "INFO"


@pytest.mark.parametrize("point, why", [
    ({"status": "unmatched", "detail": "the stars do not match"}, "could not be solved (the stars do not match)"),
    (_point(miss_px=60.0), "no slew"),
    (_point(miss_px=30 * 60 / SCALE + 50), "bad solve"),
])
def test_no_slew_when_the_solve_is_missing_negligible_or_absurd(run, point, why):
    slewed, guard, rt, watcher, row = run(_row(300.0), point)
    assert not slewed and rt.telescope.moves == [] and watcher.reset == 0 and "recentred" not in row
    assert why in row["drift_note"] and guard.attempts == 1, "a try that did not slew still counts, so a bad solve cannot loop"


def test_a_solve_that_raises_is_a_log_line_not_an_error(monkeypatch):
    def boom(*a, **k):
        raise RuntimeError("catalogue fell over")

    monkeypatch.setattr(drift, "load_image", lambda path: (np.zeros((60, 40)), {"PIXSCALE": SCALE}))
    monkeypatch.setattr(drift.setup_checks, "locate_frame", boom)
    rt = SimpleNamespace(settings=SimpleNamespace(), telescope=_Telescope(), catalogs=None, db=_Db())
    row = _row(300.0)
    assert follow_drift(rt, {"mission_id": "m1"}, {"name": "T"}, DriftGuard(threshold_px=150.0), _Watcher(), row, 5, "f.fits") is False
    assert "RuntimeError: catalogue fell over" in row["drift_note"] and rt.db.logs[-1][1] == "WARNING" and rt.telescope.moves == []


def test_a_slew_that_fails_leaves_the_field_alone_and_the_sequence_going(run):
    slewed, guard, rt, watcher, row = run(_row(300.0), _point(300.0), telescope=_Telescope(TelescopeError("mount busy")))
    assert not slewed and watcher.reset == 0 and "mount busy" in row["drift_note"] and guard.slews == 0


def test_a_stop_request_is_not_swallowed(run):
    with pytest.raises(StopRequested):
        run(_row(300.0), _point(300.0), telescope=_Telescope(StopRequested("stopped by the operator")))


def test_a_frame_under_the_threshold_costs_nothing(run):
    slewed, guard, rt, watcher, row = run(_row(20.0, flux_rel=1.0), _point(300.0))
    assert not slewed and guard.attempts == 0 and "drift_note" not in row and rt.db.logs == []


def test_a_lost_follow_is_solved_and_slewed_without_a_drift_number(run):
    row = {"index": 3, "error": "only 1 of the followed stars were found"}
    slewed, guard, rt, watcher, row = run(row, _point(miss_px=200.0), index=3)
    assert slewed and watcher.reset == 1 and "lost the stars" in row["drift_note"]
    assert guard.events[0]["drift_px"] is None and guard.events[0]["frame"] == 4


def test_the_watcher_looks_for_the_stars_near_frame_one_after_a_slew():
    from core.frame_watch import FrameWatcher

    w = FrameWatcher()
    w.expect_reference()  # nothing measured yet: harmless
    w._ref_xy = np.array([[10.0, 20.0], [30.0, 40.0]])
    w._xy = np.array([[210.0, 20.0], [230.0, 40.0]])
    w.expect_reference()
    assert np.allclose(w._xy, w._ref_xy) and w._xy is not w._ref_xy


# --------------------------------------------------------------------------- #
# The whole loop on the simulated sky
# --------------------------------------------------------------------------- #
@pytest.mark.slow
def test_a_drifting_simulated_sequence_stays_near_its_target(settings):
    """A field that moves 30 px a frame is brought back each time it passes the threshold, and the frames say so."""
    from astropy.io import fits

    from core.frame_watch import FrameWatcher
    from plugins.variable_stars.plugin import VariableStarsPlugin
    from tools.catalogs import CatalogClient
    from tools.telescope import SeestarController

    s = replace(settings, field_recentre_px=100.0, field_recentre_min_gap=1)
    plugin = VariableStarsPlugin(s)
    target = plugin._simulated_targets()[1]
    target["sim"]["drift_px_per_hr"] = [3600.0, 0.0]  # 1 px/s: with 30 s a frame, 30 px a frame
    target["sim"]["pointing_error_arcsec"] = [0.0, 0.0]
    scene = plugin.mock_scene(target)
    plan = {"count": 9, "exposure_s": 10.0, "interval_s": 20.0, "gain": 80, "filter": "none"}

    scope = SeestarController(s, sleep_fn=lambda _s: None)
    scope.connect()
    db = _Db()
    rt = SimpleNamespace(settings=s, telescope=scope, catalogs=CatalogClient(s), db=db)
    watcher, guard = FrameWatcher(), DriftGuard.from_settings(s)
    rows = []

    def after_frame(index, path):
        row = watcher.update(index, path)
        follow_drift(rt, {"mission_id": "m1"}, target, guard, watcher, row, index, path, scene=scene)
        rows.append(row)

    paths = scope.capture_sequence(target, plan, s.data_dir / "drift", scene=scene, after_frame=after_frame)
    assert len(paths) == 9 and not any("error" in r for r in rows), [r.get("error") for r in rows]
    assert guard.slews >= 1, [e["detail"] for e in guard.events]
    drift_px = [math.hypot(r["dx_px"], r["dy_px"]) for r in rows]
    first_slew = next(i for i, r in enumerate(rows) if r.get("recentred"))
    assert drift_px[first_slew] > 100.0 > drift_px[first_slew + 1] and max(drift_px) < 190.0, drift_px  # unaided: 240 px by frame 9
    first, last = fits.getheader(paths[0]), fits.getheader(paths[-1])
    assert (first["RA"], first["DEC"]) != (last["RA"], last["DEC"]), "later frames are written with the new command"
    assert any(r.get("recentred") for r in rows) and any("slewed to RA" in m for m, _ in db.logs)
