"""GradeRecipe: the single source of truth for a grade.

Sliders and CopyCat both produce a GradeRecipe. Adapters (LUT export, Resolve
nodes) only read it. Recipes are immutable: every change returns a new one.
"""

from __future__ import annotations

import hashlib
import json
from enum import StrEnum
from pathlib import Path
from typing import Annotated, Any

from pydantic import BaseModel, ConfigDict, Field, field_validator

SCHEMA_VERSION = "1.0"


class UnsupportedSchemaVersion(ValueError):
    """Recipe JSON has no version, or a major version this code can't read."""


def _check_version(v: Any) -> str:
    if not isinstance(v, str) or "." not in v:
        raise UnsupportedSchemaVersion(f"missing or malformed schema_version: {v!r}")
    if v.split(".")[0] != SCHEMA_VERSION.split(".")[0]:
        raise UnsupportedSchemaVersion(
            f"schema_version {v} not supported (this code reads {SCHEMA_VERSION})"
        )
    return v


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
    schema_version: str = SCHEMA_VERSION
    camera: CameraProfile = CameraProfile.REC709
    basic: Basic = Basic()
    shifters: Annotated[tuple[HueShift, ...], Field(max_length=MAX_SHIFTERS)] = ()

    @field_validator("schema_version")
    @classmethod
    def _supported(cls, v: str) -> str:
        return _check_version(v)

    def with_basic(self, **changes: Any) -> GradeRecipe:
        return self.with_(basic=self.basic.with_(**changes))

    # --- IO -------------------------------------------------------------------

    def to_json(self) -> str:
        return self.model_dump_json()

    @classmethod
    def from_json(cls, text: str) -> GradeRecipe:
        data = json.loads(text)
        _check_version(data.get("schema_version"))  # clear error before validation
        # same major = readable; store it as the version this code writes
        return cls.model_validate({**data, "schema_version": SCHEMA_VERSION})

    def content_hash(self) -> str:
        """Stable 12-hex-char id: same recipe -> same LUT file names."""
        canonical = json.dumps(self.model_dump(mode="json"), sort_keys=True, separators=(",", ":"))
        return hashlib.sha256(canonical.encode()).hexdigest()[:12]


# --- CopyCat input -----------------------------------------------------------------

REFERENCE_SUFFIXES = frozenset({".jpg", ".jpeg", ".png"})


class CopyCatRequest(_Frozen):
    """What CopyCat needs. Its output is always a GradeRecipe, never nodes or LUTs."""

    reference_path: Path
    camera: CameraProfile = CameraProfile.REC709
    strength: float = _num(0.0, 1.0, 0.8)
    separate_skin: bool = False
    protect_skin: bool = True

    @field_validator("reference_path")
    @classmethod
    def _image_type(cls, p: Path) -> Path:
        if p.suffix.lower() not in REFERENCE_SUFFIXES:
            raise ValueError(f"reference must be JPEG or PNG, got {p.name!r}")
        return p
