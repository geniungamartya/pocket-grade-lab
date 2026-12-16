"""Out-of-range input: clamp to [0, 1] before sampling, never produce NaN.

Extreme camera code values (e.g. pure saturated D-Log blue) land far outside
AWG3 / LogC3 0..1, so the look LUT must clamp rather than extrapolate.
"""

import warnings

import numpy as np
import pytest

from pocket_grade.lut.bake import Profile, bake, to_logc3
from pocket_grade.lut.cube import Lut3D
from pocket_grade.lut.curves import logc3_encode


def _look(n: int = 5) -> Lut3D:
    return Lut3D(table=np.random.default_rng(7).random((n, n, n, 3)))


def test_apply_clamps_below_zero_and_above_one():
    lut = _look()
    out = lut.apply(np.array([[-0.5, 1.5, 0.2]]))
    np.testing.assert_allclose(out, lut.apply(np.array([[0.0, 1.0, 0.2]])), atol=1e-12)


def test_apply_treats_nan_as_zero():
    lut = _look()
    out = lut.apply(np.array([[np.nan, 0.3, 0.6]]))
    np.testing.assert_allclose(out, lut.apply(np.array([[0.0, 0.3, 0.6]])), atol=1e-12)


def test_logc3_encode_negative_input_gives_no_warning_or_nan():
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        out = logc3_encode(np.array([-1.0, -0.01, 0.0]))
    assert np.all(np.isfinite(out))


@pytest.mark.parametrize("profile", list(Profile))
def test_whole_grid_to_logc3_is_finite(profile):
    assert np.all(np.isfinite(to_logc3(Lut3D.identity(33).table, profile)))


@pytest.mark.parametrize("profile", list(Profile))
def test_baked_lut_stays_inside_look_range(profile):
    look = _look()
    out = bake(profile, look, size=17)
    assert np.all(np.isfinite(out.table))
    assert out.table.min() >= look.table.min() - 1e-12
    assert out.table.max() <= look.table.max() + 1e-12
