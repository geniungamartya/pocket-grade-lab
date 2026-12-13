"""Lossless protobuf wire-format codec (no .proto schema needed).

parse() turns bytes into a tuple of immutable Fields in original order.
serialize() turns them back. For canonical input (minimal varints, which is
what protobuf writers emit) serialize(parse(b)) == b.

LEN fields stay raw bytes; call Field.as_message() to look inside.
"""

from __future__ import annotations

import struct
from dataclasses import dataclass, replace

VARINT, FIXED64, LEN, FIXED32 = 0, 1, 2, 5
_GROUP_START, _GROUP_END = 3, 4


class WireError(ValueError):
    """Bytes are not valid protobuf wire format."""


def encode_varint(n: int) -> bytes:
    if n < 0:
        raise WireError(f"negative varint {n}")
    out = bytearray()
    while True:
        b = n & 0x7F
        n >>= 7
        if n:
            out.append(b | 0x80)
        else:
            out.append(b)
            return bytes(out)


def decode_varint(buf: bytes, pos: int) -> tuple[int, int]:
    """Return (value, new_pos)."""
    result = shift = 0
    while True:
        if pos >= len(buf):
            raise WireError("truncated varint")
        b = buf[pos]
        pos += 1
        result |= (b & 0x7F) << shift
        if not b & 0x80:
            return result, pos
        shift += 7
        if shift > 63:
            raise WireError("varint too long")


@dataclass(frozen=True, slots=True)
class Field:
    number: int
    wire_type: int
    value: int | bytes  # int for VARINT, bytes for LEN / FIXED32 / FIXED64

    # --- views ------------------------------------------------------------------
    def as_message(self) -> tuple[Field, ...]:
        self._expect(LEN)
        return parse(self.value)

    def as_float(self) -> float:
        self._expect(FIXED32)
        return struct.unpack("<f", self.value)[0]

    def as_double(self) -> float:
        self._expect(FIXED64)
        return struct.unpack("<d", self.value)[0]

    # --- immutable updates ----------------------------------------------------
    def with_float(self, x: float) -> Field:
        self._expect(FIXED32)
        return replace(self, value=struct.pack("<f", x))

    def with_message(self, fields: tuple[Field, ...]) -> Field:
        self._expect(LEN)
        return replace(self, value=serialize(fields))

    def _expect(self, wt: int) -> None:
        if self.wire_type != wt:
            raise WireError(f"field {self.number} has wire type {self.wire_type}, not {wt}")


_FIXED_SIZE = {FIXED32: 4, FIXED64: 8}


def parse(buf: bytes) -> tuple[Field, ...]:
    fields: list[Field] = []
    pos = 0
    while pos < len(buf):
        key, pos = decode_varint(buf, pos)
        number, wt = key >> 3, key & 7
        if number == 0:
            raise WireError("field number 0")
        if wt == VARINT:
            value, pos = decode_varint(buf, pos)
        elif wt == LEN:
            size, pos = decode_varint(buf, pos)
            if pos + size > len(buf):
                raise WireError(f"field {number}: length {size} past end")
            value, pos = buf[pos : pos + size], pos + size
        elif wt in _FIXED_SIZE:
            size = _FIXED_SIZE[wt]
            if pos + size > len(buf):
                raise WireError(f"field {number}: truncated fixed{size * 8}")
            value, pos = buf[pos : pos + size], pos + size
        elif wt in (_GROUP_START, _GROUP_END):
            raise WireError("deprecated group wire type not supported")
        else:
            raise WireError(f"unknown wire type {wt}")
        fields.append(Field(number, wt, value))
    return tuple(fields)


def serialize(fields: tuple[Field, ...]) -> bytes:
    out = bytearray()
    for f in fields:
        out += encode_varint((f.number << 3) | f.wire_type)
        if f.wire_type == VARINT:
            out += encode_varint(f.value)
        elif f.wire_type == LEN:
            out += encode_varint(len(f.value)) + f.value
        else:
            out += f.value
    return bytes(out)
