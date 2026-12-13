"""DRX <Body> blob: 1 prefix byte (0x81) + one zstd frame holding raw protobuf."""

import pytest
import zstandard

from pocket_grade.drx.body import BODY_PREFIX, BodyError, decode_body, encode_body

RAW = b"\x08\x96\x01\x12\x07testing" * 50


def test_prefix_is_0x81():
    assert BODY_PREFIX == b"\x81"


def test_encode_then_decode_gives_raw_back():
    assert decode_body(encode_body(RAW)) == RAW


def test_encoded_blob_starts_with_prefix_and_zstd_magic():
    blob = encode_body(RAW)
    assert blob[:1] == BODY_PREFIX
    assert blob[1:5] == b"\x28\xb5\x2f\xfd"


def test_encoded_frame_records_content_size_like_resolve_does():
    params = zstandard.get_frame_parameters(encode_body(RAW)[1:])
    assert params.content_size == len(RAW)
    assert params.has_checksum is False


def test_decodes_a_blob_made_by_another_zstd_writer():
    other = BODY_PREFIX + zstandard.ZstdCompressor(level=19).compress(RAW)
    assert decode_body(other) == RAW


@pytest.mark.parametrize("bad", [b"", b"\x80" + encode_body(RAW)[1:], b"\x81not-zstd"])
def test_bad_blob_raises_body_error(bad):
    with pytest.raises(BodyError):
        decode_body(bad)
