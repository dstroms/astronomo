"""Keep the field on the target while a sequence runs.

The Seestar does not hold a field for a 40-frame sequence.  On 2026-12-07 the stars moved 20 to 40 px a frame, then
too far to follow, and 22 of 40 frames would not register (issue 19).  The pointing check corrects the mount once, on
frame 1; nothing looked at the sky again.

After every frame the per-frame watch (:mod:`core.frame_watch`) measures how far the stars have moved since
frame 1.  :func:`follow_drift` acts when that distance is past ``field_recentre_px``, and also when the watch
loses the stars (too few found, or a match that keeps the place but not the light).  A lost follow is the
case the pixel threshold never sees, because the watch then writes no drift:

1. solve the frame (:func:`core.setup_checks.locate_frame`: the local solver, else the Gaia match), the same way the
   first-frame check does;
2. ask the mount to slew to the command that puts the target at the centre (``telescope.recentre``), between two
   exposures;
3. tell the watcher the stars should now be back near where they were in frame 1.

It is advice that can be wrong, so it is bounded: at most ``field_recentre_max`` slews per sequence, at least
``field_recentre_min_gap`` frames between two tries, no slew for a solution that puts the target further than
:data:`MAX_RECENTRE_ARCMIN` from the centre (a false match, not a drift), and none when the solve says the target is
already near the centre.  A failure of any kind is a log line, never a lost night.
"""

from __future__ import annotations

import logging
import math
from dataclasses import dataclass, field
from typing import Any

from core import setup_checks
from tools.imaging import load_image
from tools.telescope import StopRequested, TelescopeError

log = logging.getLogger(__name__)

#: A solution that puts the target further from the centre than this is taken for a false match, not for drift.
MAX_RECENTRE_ARCMIN = 30.0


@dataclass
class DriftGuard:
    """What one sequence has done about drift.  One instance per sequence."""

    threshold_px: float
    max_recentres: int = 12
    min_gap_frames: int = 2
    attempts: int = 0  # tries, including those that did not slew
    last_try: int | None = None
    events: list[dict[str, Any]] = field(default_factory=list)

    @classmethod
    def from_settings(cls, settings) -> "DriftGuard":
        return cls(
            threshold_px=float(settings.field_recentre_px), max_recentres=int(settings.field_recentre_max),
            min_gap_frames=int(settings.field_recentre_min_gap),
        )

    @property
    def slews(self) -> int:
        return sum(1 for e in self.events if e.get("slewed"))

    def lost(self, row: dict[str, Any]) -> bool:
        """The watch no longer has the frame-1 stars, so a pixel drift was not written or cannot be trusted.

        A measurement error means the stars were not found.  A flux that collapses while the sky does not is
        the same thing: the peaks that were matched are not those stars (2026-12-09, frame 2 of TZ Cas).
        """
        if "error" in row:
            return True
        flux, sky = row.get("flux_rel"), row.get("sky_rel")
        return flux is not None and flux < 0.25 and (sky is None or abs(float(sky) - 1.0) < 0.5)

    def due(self, index: int, row: dict[str, Any]) -> bool:
        """Whether this frame should be solved and, if it has drifted, the mount slewed back."""
        if self.threshold_px <= 0 or self.attempts >= self.max_recentres or index == 0:
            return False
        if self.last_try is not None and index - self.last_try < self.min_gap_frames:
            return False
        if self.lost(row):
            return True
        if row.get("dx_px") is None or row.get("dy_px") is None:
            return False
        return math.hypot(row["dx_px"], row["dy_px"]) > self.threshold_px


def follow_drift(rt, state: dict, target: dict, guard: DriftGuard, watcher, row: dict[str, Any], index: int, path: str, *, scene=None) -> bool:
    """Re-centre the mount if frame ``index`` has drifted too far.  Returns whether it slewed.  Never raises (but a stop).

    ``rt`` supplies ``settings``, ``telescope``, ``catalogs`` and ``db``; ``row`` is the watcher's row for this frame
    and gets ``recentred`` and ``drift_note`` when something was done.
    """
    if not guard.due(index, row):
        return False
    guard.attempts += 1
    guard.last_try = index
    drift_px = (
        math.hypot(row["dx_px"], row["dy_px"])
        if row.get("dx_px") is not None and row.get("dy_px") is not None else None
    )
    label = f"Re-centring {guard.attempts}/{guard.max_recentres} after frame {index + 1}"

    def say(text: str, level: int = logging.INFO, slewed: bool = False) -> bool:
        log.log(level, "%s: %s", label, text)
        rt.db.add_log(
            state["mission_id"], f"{label}: {text}", node="execute_observation", kind="setup_check",
            level=logging.getLevelName(level),
        )
        guard.events.append({
            "frame": index + 1, "drift_px": None if drift_px is None else round(drift_px, 1), "slewed": slewed, "detail": text,
        })
        row["drift_note"] = text
        if slewed:
            row["recentred"] = True
        return slewed

    try:
        data, header = load_image(path)
        point = setup_checks.locate_frame(rt.settings, path, data, header, target, rt.catalogs, scene=scene)
    except StopRequested:
        raise
    except Exception as exc:  # noqa: BLE001 - this is an aid; the exposures matter more
        return say(f"the frame could not be solved ({type(exc).__name__}: {exc}); the field stays where it is.", logging.WARNING)
    if point.get("status") != "matched":
        return say(f"the frame could not be solved ({point.get('detail') or point.get('status')}); the field stays where it is.", logging.WARNING)

    scale = float(header["PIXSCALE"]) if "PIXSCALE" in header else setup_checks.nominal_pixel_scale_arcsec(data.shape)
    miss_arcmin = float(point["target_offset_arcsec"]) / 60.0
    miss_px = float(point["target_offset_arcsec"]) / scale
    if miss_arcmin > MAX_RECENTRE_ARCMIN:
        return say(
            f"the solve puts the camera {miss_arcmin:.0f} arcmin from the target, more than the {MAX_RECENTRE_ARCMIN:.0f} arcmin "
            "a drift explains, so it is taken as a bad solve and the field stays where it is.", logging.WARNING,
        )
    if miss_px < 0.5 * guard.threshold_px:
        return say(f"the solve puts the camera only {miss_arcmin:.1f} arcmin ({miss_px:.0f} px) from the target; no slew.")
    try:
        rt.telescope.recentre(point["next_ra_deg"], point["next_dec_deg"])
    except StopRequested:
        raise
    except TelescopeError as exc:
        return say(f"the slew failed ({exc}); the field stays where it is.", logging.WARNING)
    watcher.expect_reference()
    moved = (
        f"the stars had moved {drift_px:.0f} px since frame 1 and "
        if drift_px is not None else "the watch lost the stars and "
    )
    return say(
        f"{moved}the camera was {miss_arcmin:.1f} arcmin from the target; "
        f"slewed to RA {point['next_ra_deg']:.4f} deg, Dec {point['next_dec_deg']:.4f} deg.", slewed=True,
    )
