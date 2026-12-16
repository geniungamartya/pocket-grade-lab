"""Linear RGB gamut conversion. All gamuts here use a D65 white point,
so no chromatic adaptation is needed: white must stay white."""

import itertools

import numpy as np
import pytest

from pocket_grade.lut.gamut import Gamut, convert, gamut_matrix

# ARRI white paper: ALEXA Wide Gamut 3 -> Rec.709 (linear).
AWG3_TO_REC709 = np.array(
    [
        [1.617523, -0.537287, -0.080237],
        [-0.070573, 1.334613, -0.264040],
        [-0.021102, -0.226954, 1.248056],
    ]
)
# DJI white paper: D-Gamut -> XYZ.
DGAMUT_TO_XYZ = np.array(
    [[0.6482, 0.1940, 0.1082], [0.2830, 0.8132, -0.0962], [-0.0183, -0.0832, 1.1903]]
)
# ITU-R BT.709: XYZ -> linear Rec.709.
XYZ_TO_REC709 = np.linalg.inv(
    np.array([[0.4124, 0.3576, 0.1805], [0.2126, 0.7152, 0.0722], [0.0193, 0.1192, 0.9505]])
)

PAIRS = list(itertools.permutations(Gamut, 2))


@pytest.mark.parametrize(("src", "dst"), PAIRS)
def test_white_stays_white(src, dst):
    np.testing.assert_allclose(convert(np.ones(3), src, dst), np.ones(3), atol=1e-4)


@pytest.mark.parametrize(("src", "dst"), PAIRS)
def test_inverse_round_trips(src, dst):
    m = gamut_matrix(dst, src) @ gamut_matrix(src, dst)
    np.testing.assert_allclose(m, np.eye(3), atol=1e-9)


@pytest.mark.parametrize("g", list(Gamut))
def test_same_gamut_is_identity(g):
    np.testing.assert_allclose(gamut_matrix(g, g), np.eye(3), atol=1e-12)


def test_awg3_to_rec709_matches_arri_white_paper():
    np.testing.assert_allclose(gamut_matrix(Gamut.AWG3, Gamut.REC709), AWG3_TO_REC709, atol=1e-5)


def test_dgamut_to_rec709_matches_dji_white_paper():
    expected = XYZ_TO_REC709 @ DGAMUT_TO_XYZ
    np.testing.assert_allclose(gamut_matrix(Gamut.DGAMUT, Gamut.REC709), expected, atol=2e-3)


def test_matrix_is_read_only():
    with pytest.raises(ValueError):
        gamut_matrix(Gamut.REC709, Gamut.AWG3)[0, 0] = 1.0


def test_convert_keeps_image_shape():
    img = np.random.default_rng(4).random((4, 5, 3))
    assert convert(img, Gamut.DGAMUT, Gamut.AWG3).shape == (4, 5, 3)
