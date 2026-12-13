"""GradeRecipe: the single source of truth for a grade.

Sliders and CopyCat both produce a GradeRecipe. Adapters (LUT export, Resolve
nodes) only read it. Recipes are immutable: every change returns a new one.
"""

from __future__ import annotations

from enum import StrEnum
from typing import Annotated, Any

from pydantic import BaseModel, ConfigDict, Field


class CameraProfile(StrEnum):
    REC709 = "standard/rec709"
    DJI_DLOG = "dji/d-log"


def _num(lo: float, hi: float, default: float, *, hi_open: bool = False) -> Any:
    """Finite float in [lo, hi] (or [lo, hi) when hi_open)."""
    upper = {"lt": hi} if hi_open else {"le": hi}
    return Field(default=default, ge=lo, allow_inf_nan=False, **upper)


class _Frozen(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")

    def with_(self, **changes: Any):
        """Return a new, re-validated copy with `changes` applied."""
        return type(self).model_validate({**self.model_dump(), **changes})


class Basic(_Frozen):
    exposure: float = _num(-4.0, 4.0, 0.0)          # stops
    temperature: float = _num(-100.0, 100.0, 0.0)
    tint: float = _num(-100.0, 100.0, 0.0)
    contrast: float = _num(0.0, 2.0, 1.0)
    highlight: float = _num(-1.0, 1.0, 0.0)
    shadow: float = _num(-1.0, 1.0, 0.0)
    saturation: float = _num(0.0, 2.0, 1.0)
    density: float = _num(-1.0, 1.0, 0.0)
    skin_tone: float = _num(-1.0, 1.0, 0.0)


class HueShift(_Frozen):
    target_hue: float = _num(0.0, 360.0, 0.0, hi_open=True)  # degrees
    d_hue: float = _num(-180.0, 180.0, 0.0)
    d_sat: float = _num(-1.0, 1.0, 0.0)
    d_lum: float = _num(-1.0, 1.0, 0.0)


MAX_SHIFTERS = 6


class GradeRecipe(_Frozen):
    camera: CameraProfile = CameraProfile.REC709
    basic: Basic = Basic()
    shifters: Annotated[tuple[HueShift, ...], Field(max_length=MAX_SHIFTERS)] = ()

    def with_basic(self, **changes: Any) -> GradeRecipe:
        return self.with_(basic=self.basic.with_(**changes))
