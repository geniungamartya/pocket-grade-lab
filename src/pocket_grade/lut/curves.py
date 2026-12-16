"""Camera transfer curves. Inputs/outputs are float arrays of any shape.

Code values are normalised 0..1 (what a LUT sees), not 10-bit integers.
"""

from __future__ import annotations

import numpy as np
from colour.models import log_decoding_DJIDLog, log_encoding_ARRILogC3

# CinePrint35 working space: ARRI LogC3 at EI 800 (ALEXA SUP 3.x).
LOGC3_EI = 800


def dlog_decode(code: np.ndarray) -> np.ndarray:
    """DJI D-Log code value -> scene linear (18% grey at code 408/1023)."""
    return np.asarray(log_decoding_DJIDLog(np.asarray(code, dtype=np.float64)))


def logc3_encode(linear: np.ndarray) -> np.ndarray:
    """Scene linear -> ARRI LogC3 EI 800 code value (0.18 -> ~0.391)."""
    x = np.asarray(linear, dtype=np.float64)
    # colour evaluates both segments; log10 of the negative side is discarded.
    with np.errstate(invalid="ignore", divide="ignore"):
        return np.asarray(
            log_encoding_ARRILogC3(
                x, firmware="SUP 3.x", method="Linear Scene Exposure Factor", EI=LOGC3_EI
            )
        )


def rec709_g24_decode(code: np.ndarray) -> np.ndarray:
    """Rec.709 / Gamma 2.4 code value -> linear (pure power, as Resolve CST)."""
    return np.asarray(code, dtype=np.float64) ** 2.4
