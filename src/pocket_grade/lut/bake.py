"""Bake whole-job LUTs: camera code -> ARRI LogC3 EI800 / AWG3 -> look LUT."""

from __future__ import annotations

from enum import StrEnum

import numpy as np

from pocket_grade.lut.cube import Lut3D
from pocket_grade.lut.curves import dlog_decode, logc3_encode, rec709_g24_decode
from pocket_grade.lut.gamut import Gamut, convert


class Profile(StrEnum):
    """Camera picture profile = what the incoming code values mean."""

    NORMAL = "Normal"  # Rec.709 / Gamma 2.4 (as CinePrint's own ToLogC)
    DLOG = "DLog"  # DJI D-Log / D-Gamut
    LOGC3 = "LogC3"  # already ARRI LogC3 EI800 / AWG3 (pass-through)


def to_logc3(code: np.ndarray, profile: Profile) -> np.ndarray:
    """Camera code values ``(..., 3)`` -> ARRI LogC3 EI800 / AWG3 code values."""
    code = np.asarray(code, dtype=np.float64)
    if profile is Profile.LOGC3:
        return code.copy()
    if profile is Profile.DLOG:
        linear = convert(dlog_decode(code), Gamut.DGAMUT, Gamut.AWG3)
    else:
        linear = convert(rec709_g24_decode(code), Gamut.REC709, Gamut.AWG3)
    return logc3_encode(linear)


def bake(profile: Profile, look: Lut3D, size: int = 33, title: str | None = None) -> Lut3D:
    """One LUT doing camera -> LogC3/AWG3 -> ``look``, sampled on a ``size`` grid."""
    grid = Lut3D.identity(size).table
    return Lut3D(table=look.apply(to_logc3(grid, profile)), title=title)
