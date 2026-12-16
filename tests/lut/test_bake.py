"""Bake a whole-job LUT: camera code -> LogC3/AWG3 -> look LUT (e.g. CinePrint OSM)."""

import numpy as np
import pytest

from pocket_grade.lut.bake import Profile, bake, to_logc3
from pocket_grade.lut.cube import Lut3D

LOGC3_GREY = 0.391


def _random_look(n: int = 9) -> Lut3D:
    return Lut3D(table=np.random.default_rng(5).random((n, n, n, 3)), title="look")


# --- camera -> LogC3 --------------------------------------------------------

def test_dlog_mid_grey_lands_on_logc3_mid_grey():
    out = to_logc3(np.full(3, 408 / 1023), Profile.DLOG)
    np.testing.assert_allclose(out, LOGC3_GREY, atol=2e-3)


def test_normal_mid_grey_lands_on_logc3_mid_grey():
    code = 0.18 ** (1 / 2.4)  # Rec.709 g2.4 code for 18 % grey
    out = to_logc3(np.full(3, code), Profile.NORMAL)
    np.testing.assert_allclose(out, LOGC3_GREY, atol=2e-3)


@pytest.mark.parametrize("profile", list(Profile))
def test_neutrals_stay_neutral(profile):
    greys = np.repeat(np.linspace(0.05, 0.95, 10)[:, None], 3, axis=1)
    out = to_logc3(greys, profile)
    np.testing.assert_allclose(out, out[:, :1].repeat(3, axis=1), atol=1e-9)


def test_logc3_profile_is_pass_through():
    rgb = np.random.default_rng(6).random((20, 3))
    np.testing.assert_allclose(to_logc3(rgb, Profile.LOGC3), rgb, atol=1e-12)


# --- bake ---------------------------------------------------------------------

def test_logc3_input_baked_with_look_is_the_look():
    look = _random_look(9)
    out = bake(Profile.LOGC3, look, size=9)
    np.testing.assert_allclose(out.table, look.table, atol=1e-12)


def test_bake_applies_camera_chain_then_look():
    look = _random_look(9)
    out = bake(Profile.DLOG, look, size=5)
    grid = Lut3D.identity(5).table
    np.testing.assert_allclose(out.table, look.apply(to_logc3(grid, Profile.DLOG)), atol=1e-12)


def test_bake_size_and_title():
    out = bake(Profile.NORMAL, _random_look(), size=33, title="CinePrint35_250D_Pocket4P_Normal")
    assert out.size == 33
    assert out.title == "CinePrint35_250D_Pocket4P_Normal"
