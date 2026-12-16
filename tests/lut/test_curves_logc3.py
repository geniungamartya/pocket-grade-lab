"""ARRI LogC3 encode at EI 800 (scene linear -> code value 0..1).

Reference: ARRI "ALEXA Log C Curve" white paper, EI 800 row:
    x >  cut : y = c * log10(a * x + b) + d
    x <= cut : y = e * x + f
"""

import numpy as np
import pytest

from pocket_grade.lut.curves import logc3_encode

CUT, A, B, C, D, E, F = 0.010591, 5.555556, 0.052272, 0.247190, 0.385537, 5.367655, 0.092809


def test_mid_grey_018_is_0391():
    assert logc3_encode(np.array(0.18)) == pytest.approx(0.391, abs=1e-3)


def test_zero_is_linear_segment_offset():
    assert logc3_encode(np.array(0.0)) == pytest.approx(F, abs=1e-6)


def test_continuous_at_cut():
    eps = 1e-9
    below, above = logc3_encode(np.array([CUT - eps, CUT + eps]))
    assert below == pytest.approx(above, abs=1e-5)


def test_log_segment_matches_white_paper():
    x = 1.0
    assert logc3_encode(np.array(x)) == pytest.approx(C * np.log10(A * x + B) + D, abs=1e-5)


def test_monotonic_increasing():
    y = logc3_encode(np.linspace(0.0, 10.0, 1024))
    assert np.all(np.diff(y) > 0)


def test_keeps_shape():
    img = np.full((2, 3, 3), 0.18)
    assert logc3_encode(img).shape == (2, 3, 3)
