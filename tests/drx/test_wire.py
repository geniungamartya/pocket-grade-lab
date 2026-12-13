"""Lossless protobuf wire format: parse -> tree -> serialize gives the same bytes."""

import struct

import pytest

from pocket_grade.drx.wire import (
    FIXED32,
    FIXED64,
    LEN,
    VARINT,
    Field,
    WireError,
    decode_varint,
    encode_varint,
    parse,
    serialize,
)


# --- varint -------------------------------------------------------------------

@pytest.mark.parametrize(
    "n,raw",
    [(0, b"\x00"), (1, b"\x01"), (127, b"\x7f"), (128, b"\x80\x01"), (300, b"\xac\x02"),
     (2**32 - 1, b"\xff\xff\xff\xff\x0f")],
)
def test_varint_known_vectors(n, raw):
    assert encode_varint(n) == raw
    assert decode_varint(raw, 0) == (n, len(raw))


def test_varint_truncated_raises():
    with pytest.raises(WireError):
        decode_varint(b"\x80\x80", 0)


# --- parse ----------------------------------------------------------------------

def test_parse_varint_field():
    # classic protobuf docs example: field 1 = 150
    assert parse(b"\x08\x96\x01") == (Field(1, VARINT, 150),)


def test_parse_string_field_keeps_bytes():
    assert parse(b"\x12\x07testing") == (Field(2, LEN, b"testing"),)


def test_parse_fixed32_and_float_view():
    raw = b"\x0d" + struct.pack("<f", 1.2)
    (f,) = parse(raw)
    assert f.wire_type == FIXED32
    assert f.as_float() == pytest.approx(1.2)


def test_parse_fixed64():
    raw = b"\x09" + struct.pack("<d", 0.5)
    (f,) = parse(raw)
    assert f.wire_type == FIXED64 and f.as_double() == 0.5


def test_nested_message_via_as_message():
    inner = b"\x08\x05"
    (f,) = parse(b"\x1a\x02" + inner)
    assert f.as_message() == (Field(1, VARINT, 5),)


def test_field_order_and_repeats_are_kept():
    raw = b"\x10\x02\x08\x01\x10\x03"
    assert [f.number for f in parse(raw)] == [2, 1, 2]


def test_truncated_length_raises():
    with pytest.raises(WireError):
        parse(b"\x12\x07test")


def test_deprecated_group_wire_type_raises():
    with pytest.raises(WireError):
        parse(b"\x0b")  # field 1, wire type 3


# --- serialize -------------------------------------------------------------------

@pytest.mark.parametrize(
    "raw",
    [b"", b"\x08\x96\x01", b"\x12\x07testing", b"\x10\x02\x08\x01\x10\x03",
     b"\x1a\x02\x08\x05" + b"\x0d" + struct.pack("<f", 0.428)],
)
def test_round_trip_is_byte_identical(raw):
    assert serialize(parse(raw)) == raw


def test_fields_are_immutable():
    (f,) = parse(b"\x08\x01")
    with pytest.raises(AttributeError):
        f.value = 2


def test_with_float_returns_new_field():
    (f,) = parse(b"\x0d" + struct.pack("<f", 1.2))
    g = f.with_float(1.5)
    assert g.as_float() == 1.5 and f.as_float() == pytest.approx(1.2)
    assert serialize((g,)) == b"\x0d" + struct.pack("<f", 1.5)
