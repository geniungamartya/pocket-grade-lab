"""Linear RGB gamut conversion (all D65, so no chromatic adaptation)."""

from __future__ import annotations

from enum import StrEnum
from functools import cache

import colour
import numpy as np


class Gamut(StrEnum):
    REC709 = "ITU-R BT.709"
    DGAMUT = "DJI D-Gamut"
    AWG3 = "ARRI Wide Gamut 3"


def _rgb_to_xyz(g: Gamut) -> np.ndarray:
    # Derive from primaries + white point rather than the published (rounded)
    # matrices, so white maps exactly and src->dst->src is an exact inverse.
    cs = colour.RGB_COLOURSPACES[g.value]
    return np.asarray(colour.normalised_primary_matrix(cs.primaries, cs.whitepoint))


@cache
def gamut_matrix(src: Gamut, dst: Gamut) -> np.ndarray:
    """3x3 matrix taking linear ``src`` RGB to linear ``dst`` RGB (read-only)."""
    m = np.linalg.inv(_rgb_to_xyz(dst)) @ _rgb_to_xyz(src)
    m.setflags(write=False)
    return m


def convert(rgb: np.ndarray, src: Gamut, dst: Gamut) -> np.ndarray:
    """Convert linear RGB of shape ``(..., 3)``; returns a new array."""
    return np.asarray(rgb, dtype=np.float64) @ gamut_matrix(src, dst).T
