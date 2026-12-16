"""Read/write Resolve-style ``.cube`` 3D LUTs.

Rows in a .cube file run with red fastest, then green, then blue.
In memory the table is indexed ``[r, g, b]`` -> RGB, shape ``(N, N, N, 3)``.
"""

from __future__ import annotations

import numpy as np
from pydantic import BaseModel, ConfigDict, field_validator


class CubeFormatError(ValueError):
    """The text is not a valid 3D .cube LUT."""


class Lut3D(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid", arbitrary_types_allowed=True)

    table: np.ndarray
    title: str | None = None

    @field_validator("table", mode="before")
    @classmethod
    def _check_table(cls, v: object) -> np.ndarray:
        arr = np.array(v, dtype=np.float64)  # always a private copy
        n = arr.shape[0] if arr.ndim else 0
        if arr.shape != (n, n, n, 3) or n < 2:
            raise ValueError(f"table must have shape (N, N, N, 3), N >= 2; got {arr.shape}")
        arr.setflags(write=False)
        return arr

    @classmethod
    def identity(cls, n: int, title: str | None = None) -> Lut3D:
        axis = np.linspace(0.0, 1.0, n)
        r, g, b = np.meshgrid(axis, axis, axis, indexing="ij")
        return cls(table=np.stack([r, g, b], axis=-1), title=title)

    @property
    def size(self) -> int:
        return self.table.shape[0]

    def apply(self, rgb: np.ndarray) -> np.ndarray:
        """Trilinear lookup. ``rgb`` has shape ``(..., 3)``; returns a new array.

        Input is clamped to [0, 1] (NaN -> 0) first: no extrapolation.
        """
        n = self.size
        clean = np.nan_to_num(np.asarray(rgb, dtype=np.float64), nan=0.0)
        x = np.clip(clean, 0.0, 1.0) * (n - 1)
        i0 = np.clip(np.floor(x).astype(np.intp), 0, n - 2)
        f = x - i0  # fraction inside the cell, per channel
        r0, g0, b0 = i0[..., 0], i0[..., 1], i0[..., 2]
        fr, fg, fb = (f[..., k : k + 1] for k in range(3))
        t = self.table

        def corner(dr: int, dg: int, db: int) -> np.ndarray:
            return t[r0 + dr, g0 + dg, b0 + db]

        c00 = corner(0, 0, 0) * (1 - fr) + corner(1, 0, 0) * fr
        c10 = corner(0, 1, 0) * (1 - fr) + corner(1, 1, 0) * fr
        c01 = corner(0, 0, 1) * (1 - fr) + corner(1, 0, 1) * fr
        c11 = corner(0, 1, 1) * (1 - fr) + corner(1, 1, 1) * fr
        c0 = c00 * (1 - fg) + c10 * fg
        c1 = c01 * (1 - fg) + c11 * fg
        return c0 * (1 - fb) + c1 * fb

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, Lut3D):
            return NotImplemented
        return self.title == other.title and np.array_equal(self.table, other.table)

    __hash__ = None  # type: ignore[assignment]


def parse_cube(text: str) -> Lut3D:
    title: str | None = None
    size: int | None = None
    rows: list[list[float]] = []
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("TITLE"):
            title = line[len("TITLE"):].strip().strip('"')
        elif line.startswith("LUT_3D_SIZE"):
            size = int(line.split()[1])
        elif line[0].isalpha():
            continue  # other keywords (DOMAIN_MIN/MAX, ...) ignored for now
        else:
            parts = line.split()
            if len(parts) != 3:
                raise CubeFormatError(f"bad data row: {raw!r}")
            rows.append([float(p) for p in parts])

    if size is None:
        raise CubeFormatError("missing LUT_3D_SIZE")
    if len(rows) != size**3:
        raise CubeFormatError(f"expected {size**3} rows, got {len(rows)}")

    # file order: index = r + g*N + b*N^2  ->  reshape gives [b, g, r]
    table = np.asarray(rows).reshape(size, size, size, 3).transpose(2, 1, 0, 3)
    return Lut3D(table=table, title=title)


def format_cube(lut: Lut3D) -> str:
    lines: list[str] = []
    if lut.title is not None:
        lines.append(f'TITLE "{lut.title}"')
    lines.append(f"LUT_3D_SIZE {lut.size}")
    flat = lut.table.transpose(2, 1, 0, 3).reshape(-1, 3)
    lines.extend(f"{r:.6f} {g:.6f} {b:.6f}" for r, g, b in flat)
    return "\n".join(lines) + "\n"
