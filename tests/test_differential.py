"""Differential photometry and the trapezoid dip model used by the variable-star plugin.

The transit science case is gone. These tests stay with the measurement: the trapezoid,
the fit, star detection on a soft field, and sharp stars on a colour mosaic.
"""

from datetime import datetime, timedelta, timezone

import numpy as np
import pytest
from astropy.time import Time

from plugins.variable_stars import differential as photometry
from plugins.variable_stars.transit_model import transit_flux, transit_shape
from tools.astrometry import bjd_tdb_to_utc, utc_to_bjd_tdb

# --------------------------------------------------------------------------- #
# Transit model
# --------------------------------------------------------------------------- #
def test_trapezoid_shape_depth_and_symmetry():
    t = np.linspace(-5000, 5000, 2001)
    f = transit_flux(t, 0.0, 0.01, 4000.0, 500.0)
    assert f.min() == pytest.approx(0.99) and f.max() == 1.0
    assert np.allclose(f, f[::-1])  # symmetric about t_mid
    assert transit_flux(2100.0, 0.0, 0.01, 4000.0, 500.0) == 1.0  # just outside T14/2
    assert transit_flux(1000.0, 0.0, 0.01, 4000.0, 500.0) == pytest.approx(0.99)  # on the floor
    assert 0.99 < transit_flux(1750.0, 0.0, 0.01, 4000.0, 500.0) < 1.0  # on the ramp
    assert transit_shape(np.array([0.0]), 0.0, 10.0, 1e9)[0] == 1.0  # absurd ingress is clamped


# --------------------------------------------------------------------------- #
# Light-curve fit (no images: fast, statistical)
# --------------------------------------------------------------------------- #
T = np.arange(30) * 480.0 + 5.0
SIGMA = 0.0024


def _lc(rng, depth, t_mid=7200.0, duration=7200.0, slope=-0.002):
    f = transit_flux(T, t_mid, depth, duration, 900.0) * (1 + slope * T / 3600.0) + rng.normal(0, SIGMA, len(T))
    return f, np.full(len(T), SIGMA)


def test_fit_recovers_an_injected_transit_without_bias():
    rng, p = np.random.default_rng(1), photometry.PhotometryParams()
    fits = [photometry.fit_transit(T, *_lc(rng, 0.014), p) for _ in range(40)]
    depth = np.array([f["depth"] for f in fits])
    err = np.mean([f["depth_err"] for f in fits])
    assert depth.mean() == pytest.approx(0.014, abs=0.0006)
    assert depth.std() == pytest.approx(err, rel=0.35)  # the quoted error is about right
    assert np.mean([f["t_mid_s"] for f in fits]) == pytest.approx(7200.0, abs=100.0)
    assert all(f["snr"] > 5 and f["delta_bic"] > 10 for f in fits)


@pytest.mark.slow
def test_fit_makes_no_false_detections_in_pure_noise():
    rng, p = np.random.default_rng(2), photometry.PhotometryParams()
    flagged = 0
    for _ in range(150):
        fit = photometry.fit_transit(T, *_lc(rng, 0.0), p)
        flagged += bool(fit.get("ok") and fit["snr"] >= p.min_snr and fit["delta_bic"] >= p.min_delta_bic and fit["n_in"] >= p.min_in_transit_points)
    assert flagged <= 2


def test_fit_reports_coverage_for_a_transit_cut_off_by_the_end_of_the_data():
    fit = photometry.fit_transit(T, *_lc(np.random.default_rng(3), 0.014, t_mid=12500.0), photometry.PhotometryParams())
    assert fit["ok"] and fit["n_post"] < 3 and fit["n_pre"] > 10


def test_fixed_ephemeris_depth_gives_an_upper_limit_for_a_flat_light_curve():
    rng = np.random.default_rng(4)
    f, e = _lc(rng, 0.0)
    res = photometry.fit_fixed_transit(T, f, e, 7200.0, 7200.0, 720.0)
    assert abs(res["depth"]) < 3 * res["depth_err"] and res["n_in"] >= 10
    f2, e2 = _lc(rng, 0.014)
    assert photometry.fit_fixed_transit(T, f2, e2, 7200.0, 7200.0, 720.0)["depth"] == pytest.approx(0.014, abs=0.004)


def test_red_noise_factor_is_one_for_white_noise_and_larger_for_correlated_noise():
    rng = np.random.default_rng(5)
    assert photometry.red_noise_beta(rng.normal(size=200)) < 1.3
    slow = np.convolve(rng.normal(size=260), np.ones(8) / 8.0, mode="valid")[:200]
    assert photometry.red_noise_beta(slow / slow.std()) > 1.5


def test_a_series_shorter_than_the_shortest_dip_returns_no_fit_instead_of_raising():
    # A live variable-star visit: 40 frames about 37 s apart is 24 min, under the 30 min minimum duration.
    t = np.arange(40) * 37.0
    f = 1.0 + np.random.default_rng(6).normal(0, 0.002, 40)
    fit = photometry.fit_transit(t, f, np.full(40, 0.002), photometry.PhotometryParams())
    assert fit["ok"] is False and "too short" in fit["reason"]


def _soft_star_frame(tmp_path, fwhm_px, name="soft.fits", n_stars=40, seed=11):
    """Gaussian stars on a sky with the per-site offsets of the Seestar's raw colour mosaic (first real night)."""
    from astropy.io import fits

    rng = np.random.default_rng(seed)
    ny, nx = 600, 500
    yy, xx = np.mgrid[0:ny, 0:nx]
    img = rng.normal(2500.0, 60.0, (ny, nx))
    sigma = fwhm_px / 2.355
    for _ in range(n_stars):
        x, y, amp = rng.uniform(40, nx - 40), rng.uniform(40, ny - 40), rng.uniform(300, 1500)
        img += amp * np.exp(-((xx - x) ** 2 + (yy - y) ** 2) / (2 * sigma**2))
    for (row, col), offset in {(0, 0): 100, (0, 1): -60, (1, 0): -170, (1, 1): 95}.items():
        img[row::2, col::2] += offset  # the four mosaic sites sit at different levels on a real frame
    path = tmp_path / name
    fits.PrimaryHDU(np.clip(img, 0, 65535).astype(np.uint16)).writeto(path, overwrite=True)
    return str(path)


def test_a_soft_field_is_re_detected_with_a_wider_kernel_and_the_aperture_grows(tmp_path):
    from tools.imaging import load_image

    path = _soft_star_frame(tmp_path, 8.5)
    p = photometry.PhotometryParams()
    ref = photometry._load_frame(path, 0, p, load_image)
    assert len(ref.xy) < 8  # the 3 px finder misses broad stars (the first real night found 4)
    wide, ref2, note = photometry._widen_if_soft(ref, p, load_image)
    assert len(ref2.xy) >= 8 and wide.fwhm_px > 3.0 and note and "wider" in note
    assert wide.aperture_radius_px > p.aperture_radius_px and wide.annulus_px[0] > p.annulus_px[0]


def test_a_finder_that_misses_the_target_is_widened_even_when_other_stars_are_found(tmp_path):
    """Hat-P-23 on 2026-11-18: 159 stars at 3 px, and the target was not one of them.

    The target is a colour-mosaic star, bright on one diagonal of each 2x2 cell.  The 3 px finder
    rejects that shape.  A 6 px finder accepts it.  The other stars are ordinary and keep the count
    above the "too few stars" threshold, which used to be the only reason to widen.
    """
    import math

    from astropy.io import fits
    from tools.imaging import load_image

    rng = np.random.default_rng(4)
    ny, nx = 360, 360
    yy, xx = np.mgrid[0:ny, 0:nx]
    img = rng.normal(2500.0, 25.0, (ny, nx))
    target = (180.0, 180.0)
    sharp = 2.2 / 2.355
    for _ in range(35):
        x, y = rng.uniform(25, nx - 25), rng.uniform(25, ny - 25)
        if math.hypot(x - target[0], y - target[1]) < 70:
            continue
        img += 1400 * np.exp(-((xx - x) ** 2 + (yy - y) ** 2) / (2 * sharp**2))
    sigma = 5.0 / 2.355
    star = np.exp(-((xx - target[0]) ** 2 + (yy - target[1]) ** 2) / (2 * sigma**2))
    green = (yy.astype(int) % 2) == (xx.astype(int) % 2)
    img += 800 * star * np.where(green, 1.0, 0.25)
    path = tmp_path / "missed_target.fits"
    fits.PrimaryHDU(np.clip(img, 0, 65535).astype(np.uint16)).writeto(path, overwrite=True)

    p = photometry.PhotometryParams(target_xy=target)
    ref = photometry._load_frame(str(path), 0, p, load_image)
    assert len(ref.xy) >= 8
    assert photometry._target_unseen(ref.xy, p)
    wide, ref2, note = photometry._widen_if_soft(ref, p, load_image)
    assert note and "none within" in note and wide.fwhm_px > p.fwhm_px
    assert not photometry._target_unseen(ref2.xy, wide)


def test_a_focused_field_is_left_alone(tmp_path):
    from tools.imaging import load_image

    path = _soft_star_frame(tmp_path, 3.0, name="sharp.fits")
    p = photometry.PhotometryParams()
    ref = photometry._load_frame(path, 0, p, load_image)
    assert len(ref.xy) >= 8
    same, ref2, note = photometry._widen_if_soft(ref, p, load_image)
    assert same is p and ref2 is ref and note is None


def test_a_failed_star_selection_says_why_in_the_summary(tmp_path):
    from astropy.io import fits

    # Blank frames: nothing to detect, so the reason is "only N stars", not a generic message.
    paths = []
    for k in range(14):
        path = tmp_path / f"blank_{k:02d}.fits"
        hdr = fits.Header()
        hdr["DATE-OBS"] = (datetime(2026, 11, 17, 1, 0, 0) + timedelta(seconds=40 * k)).isoformat()
        hdr["EXPTIME"] = 10.0
        fits.PrimaryHDU(np.full((300, 300), 2500, dtype=np.uint16), hdr).writeto(path)
        paths.append(str(path))
    findings = photometry.analyze(paths)
    assert "star" in findings["summary"].lower() and "light_curve" not in findings


def test_fit_handles_a_light_curve_with_no_dip_at_all():
    t = np.arange(20) * 100.0
    fit = photometry.fit_transit(t, np.linspace(1.0, 1.01, 20), np.full(20, 0.001), photometry.PhotometryParams())
    assert fit["ok"] is False or fit["delta_bic"] < 10  # a pure ramp is absorbed by the baseline


# --------------------------------------------------------------------------- #
# Time scales
# --------------------------------------------------------------------------- #
def test_bjd_conversion_round_trips_and_is_a_few_minutes():
    when = datetime(2026, 10, 22, 4, 0, tzinfo=timezone.utc)
    args = (97.6366, 29.6723, 39.7392, -104.9903, 1609.0)
    bjd = utc_to_bjd_tdb(when, *args)
    assert abs((bjd_tdb_to_utc(bjd, *args) - when).total_seconds()) < 1.0
    shift_min = (bjd - float(Time(when).tdb.jd)) * 1440.0
    assert abs(shift_min) < 8.6  # light-travel time across 1 AU is 8.3 min


# --------------------------------------------------------------------------- #
# Sharp stars on a colour mosaic (the first in-focus night, 2026-11-16)
# --------------------------------------------------------------------------- #
def _mosaic_sequence(tmp_path, n_frames=14, fwhm_px=2.2, instrument="Seestar S50 Pro Telephoto Camera", seed=5):
    """Sharp stars centred on the dead sites of a mosaic: four bright green neighbours around a sky-level centre.

    The star at the image centre is the target.  Returns ``(paths, star_positions)``.
    """
    from astropy.io import fits

    rng = np.random.default_rng(seed)
    ny, nx = 600, 500
    yy, xx = np.mgrid[0:ny, 0:nx]
    sigma = fwhm_px / 2.355
    stars = [(250, 300, 9000.0)]
    while len(stars) < 40:
        x, y = 2 * int(rng.integers(20, nx // 2 - 20)), 2 * int(rng.integers(20, ny // 2 - 20))
        if all(np.hypot(x - sx, y - sy) > 40 for sx, sy, _ in stars):
            stars.append((x, y, float(rng.uniform(2500, 9000))))
    clean = np.zeros((ny, nx))
    for x, y, amp in stars:
        clean += amp * np.exp(-((xx - x) ** 2 + (yy - y) ** 2) / (2 * sigma**2))
    gain = np.ones((ny, nx))
    gain[0::2, 0::2] = 0.0  # red/blue sites: the real star's centre pixel read the sky level, so ~nothing
    gain[1::2, 1::2] = 0.0
    paths = []
    for k in range(n_frames):
        img = 2500.0 + rng.normal(0.0, 45.0, (ny, nx)) + clean * gain
        hdr = fits.Header()
        hdr["DATE-OBS"] = (datetime(2026, 11, 17, 3, 0, 0) + timedelta(seconds=40 * k)).isoformat()
        hdr["EXPTIME"] = 10.0
        hdr["INSTRUME"] = instrument
        path = tmp_path / f"mosaic_{k:02d}.fits"
        fits.PrimaryHDU(np.clip(img, 0, 65535).astype(np.uint16), hdr).writeto(path)
        paths.append(str(path))
    return paths, [(x, y) for x, y, _ in stars]


def test_a_sharp_star_on_a_mosaic_is_missed_raw_and_found_after_averaging(tmp_path):
    from astropy.io import fits
    from core.setup_checks import target_star_seen

    paths, stars = _mosaic_sequence(tmp_path, n_frames=1)
    data = fits.getdata(paths[0]).astype(np.float32)
    seen = [target_star_seen(data, x, y, radius_px=3.0) for x, y in stars[:20]]  # on the star, not on a neighbour
    raw = sum(s["raw"] is not None for s in seen)
    averaged = sum(s["averaged"] is not None for s in seen)
    assert averaged >= 18 and raw <= averaged // 2, (raw, averaged)


def test_narrow_stars_from_a_seestar_are_averaged_and_the_target_is_found(tmp_path):
    paths, _stars = _mosaic_sequence(tmp_path)
    findings = photometry.analyze(paths)
    assert findings["mosaic_averaged"] is True
    assert any("averaged over 2x2" in w for w in findings["warnings"])
    assert findings["n_comps"] >= 2 and "light_curve" in findings, findings["summary"]
    assert np.hypot(*(np.array(findings["photometry"]["target_xy"]) - [250.5, 300.5])) < 3.0


def test_averaging_is_only_for_narrow_seestar_frames_and_can_be_switched_off(tmp_path):
    from dataclasses import replace

    other, _ = _mosaic_sequence(tmp_path / "a" if (tmp_path / "a").mkdir() is None else tmp_path, instrument="Some Mono Camera")
    assert photometry.analyze(other)["mosaic_averaged"] is False  # not a Seestar: left alone
    mine, _ = _mosaic_sequence(tmp_path / "b" if (tmp_path / "b").mkdir() is None else tmp_path)
    off = photometry.analyze(mine, replace(photometry.PhotometryParams(), mosaic_averaging="off"))
    assert off["mosaic_averaged"] is False
    assert "light_curve" not in off, "without the averaging the finder cannot see these stars (the 2026-11-16 failure)"
    wide, _ = _mosaic_sequence(tmp_path / "c" if (tmp_path / "c").mkdir() is None else tmp_path, fwhm_px=6.0)
    assert photometry.analyze(wide)["mosaic_averaged"] is False  # not narrow: left alone

