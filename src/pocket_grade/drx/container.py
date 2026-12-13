"""DaVinci Resolve PowerGrade (.drx) file <-> body blobs.

A .drx is XML text. The grade lives in hex-encoded <Body> elements. We never
re-format the XML: the text is split around <Body> contents and glued back,
so anything we don't touch stays byte-identical.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, replace
from pathlib import Path

from .body import decode_body, encode_body

_BODY = re.compile(r"(<Body>)([0-9a-fA-F]*)(</Body>)")
_VERSION = re.compile(r'DbAppVer="([^"]+)"')


class DrxError(ValueError):
    """Text is not a DRX we can read."""


@dataclass(frozen=True)
class DrxDocument:
    segments: tuple[str, ...]  # text around bodies: len == len(bodies) + 1
    bodies: tuple[str, ...]    # hex strings, as stored in the file

    # --- io ---------------------------------------------------------------------
    @classmethod
    def parse(cls, text: str) -> DrxDocument:
        segments, bodies, last = [], [], 0
        for m in _BODY.finditer(text):
            segments.append(text[last : m.start(2)])
            bodies.append(m.group(2))
            last = m.end(2)
        if not bodies:
            raise DrxError("no <Body> element found")
        segments.append(text[last:])
        return cls(tuple(segments), tuple(bodies))

    @classmethod
    def read(cls, path: str | Path) -> DrxDocument:
        return cls.parse(Path(path).read_bytes().decode("utf-8"))

    def to_text(self) -> str:
        out = [self.segments[0]]
        for body, seg in zip(self.bodies, self.segments[1:]):
            out += [body, seg]
        return "".join(out)

    def write(self, path: str | Path) -> None:
        Path(path).write_bytes(self.to_text().encode("utf-8"))

    # --- content ----------------------------------------------------------------
    @property
    def app_version(self) -> str | None:
        m = _VERSION.search(self.segments[0])
        return m.group(1) if m else None

    @property
    def body_count(self) -> int:
        return len(self.bodies)

    def raw(self, i: int) -> bytes:
        return decode_body(bytes.fromhex(self.bodies[i]))

    def with_raw(self, i: int, raw: bytes) -> DrxDocument:
        bodies = list(self.bodies)
        bodies[i] = encode_body(raw).hex()  # IndexError if out of range
        return replace(self, bodies=tuple(bodies))
