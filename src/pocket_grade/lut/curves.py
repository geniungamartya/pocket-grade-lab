"""Camera transfer curves. Inputs/outputs are float arrays of any shape.

Code values are normalised 0..1 (what a LUT sees), not 10-bit integers.
"""

from __future__ import annotations

import numpy as np
from colour.models import log_decoding_DJIDLog


def dlog_decode(code: np.ndarray) -> np.ndarray:
    """DJI D-Log code value -> scene linear (18% grey at code 408/1023)."""
    return np.asarray(log_decoding_DJIDLog(np.asarray(code, dtype=np.float64)))
