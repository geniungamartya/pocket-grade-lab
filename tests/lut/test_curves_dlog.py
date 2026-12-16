"""DJI D-Log decode (code value 0..1 -> scene linear).

Reference: DJI "D-Log / D-Gamut" white paper:
    x <= 0.14 : y = (x - 0.0929) / 6.025
    x >  0.14 : y = (10 ** (3.89616 * x - 2.27752) - 0.0108) / 0.9892
"""

import numpy as np
import pytest

from pocket_grade.lut.curves import dlog_decode

BREAK = 0.14


def test_mid_grey_code_408_is_18_percent():
    assert dlog_decode(np.array(408 / 1023)) == pytest.approx(0.18, abs=1e-3)


def test_black_offset_decodes_to_zero():
    assert dlog_decode(np.array(0.0929)) == pytest.approx(0.0, abs=1e-9)


def test_continuous_at_break_point():
    eps = 1e-9
    below, above = dlog_decode(np.array([BREAK - eps, BREAK + eps]))
    assert below == pytest.approx(above, abs=1e-5)


def test_log_segment_matches_white_paper():
    x = 0.6
    expected = (10 ** (3.89616 * x - 2.27752) - 0.0108) / 0.9892
    assert dlog_decode(np.array(x)) == pytest.approx(expected, rel=1e-6)


def test_monotonic_increasing():
    y = dlog_decode(np.linspace(0.0, 1.0, 1024))
    assert np.all(np.diff(y) > 0)


def test_keeps_shape():
    img = np.full((2, 3, 3), 0.5)
    assert dlog_decode(img).shape == (2, 3, 3)
