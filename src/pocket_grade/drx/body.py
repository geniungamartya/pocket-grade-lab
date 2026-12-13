"""DRX <Body> blob <-> raw protobuf bytes.

Layout seen in every sample (Resolve 18.6): 0x81 + one zstd frame with the
content size in its header and no checksum.
"""

from __future__ import annotations

import zstandard

BODY_PREFIX = b"\x81"
_ZSTD_MAGIC = b"\x28\xb5\x2f\xfd"


class BodyError(ValueError):
    """Blob is not a 0x81-prefixed zstd frame."""


def decode_body(blob: bytes) -> bytes:
    if blob[:1] != BODY_PREFIX:
        raise BodyError(f"unknown body prefix {blob[:1].hex() or '<empty>'}")
    frame = blob[1:]
    if frame[:4] != _ZSTD_MAGIC:
        raise BodyError("body is not a zstd frame")
    try:
        return zstandard.ZstdDecompressor().decompressobj().decompress(frame)
    except zstandard.ZstdError as e:
        raise BodyError(f"zstd: {e}") from e


def encode_body(raw: bytes) -> bytes:
    c = zstandard.ZstdCompressor(write_content_size=True, write_checksum=False)
    return BODY_PREFIX + c.compress(raw)
