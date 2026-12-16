"""Rec.709 / Gamma 2.4 decode (code value 0..1 -> linear), pure power law.

Matches Resolve CST "Gamma 2.4", which CinePrint35's own ToLogC node uses
for Rec.709 input (BT.1886 with black = 0, white = 1).
"""

import numpy as np
import pytest

from pocket_grade.lut.curves import rec709_g24_decode


def test_white_stays_one():
    assert rec709_g24_decode(np.array(1.0)) == pytest.approx(1.0)


def test_black_stays_zero():
    assert rec709_g24_decode(np.array(0.0)) == pytest.approx(0.0)


def test_half_is_pure_power_2_4():
    assert rec709_g24_decode(np.array(0.5)) == pytest.approx(0.5**2.4, rel=1e-9)


def test_monotonic_increasing():
    y = rec709_g24_decode(np.linspace(0.0, 1.0, 1024))
    assert np.all(np.diff(y) > 0)


def test_keeps_shape():
    img = np.full((2, 3, 3), 0.5)
    assert rec709_g24_decode(img).shape == (2, 3, 3)
