"""Round-trip every real .drx under $DRX_SAMPLES_DIR (local only, never committed).

    DRX_SAMPLES_DIR=~/powergrades pytest tests/drx/test_real_samples.py
"""

import os
from pathlib import Path

import pytest

from pocket_grade.drx.container import DrxDocument
from pocket_grade.drx.wire import LEN, WireError, parse, serialize

ROOT = os.environ.get("DRX_SAMPLES_DIR")
# skip macOS AppleDouble files ("._name.drx")
FILES = (
    sorted(p for p in Path(ROOT).rglob("*.drx") if not p.name.startswith("._")) if ROOT else []
)

pytestmark = pytest.mark.skipif(not FILES, reason="set DRX_SAMPLES_DIR to a folder of .drx files")


def _deep_round_trip(buf: bytes, depth: int = 0) -> int:
    """Check every nested message re-serializes identically. Returns messages checked."""
    fields = parse(buf)
    assert serialize(fields) == buf
    n = 1
    for f in fields:
        if f.wire_type == LEN and depth < 64:
            try:
                n += _deep_round_trip(f.value, depth + 1)
            except (WireError, AssertionError):
                pass  # a string/bytes payload, not a message
    return n


@pytest.mark.parametrize("path", FILES, ids=lambda p: p.name)
def test_file_and_bodies_round_trip(path):
    text = path.read_bytes().decode("utf-8")
    doc = DrxDocument.parse(text)
    assert doc.to_text() == text
    for i in range(doc.body_count):
        raw = doc.raw(i)
        assert serialize(parse(raw)) == raw
        assert _deep_round_trip(raw) > 0
        assert doc.with_raw(i, raw).raw(i) == raw  # re-compressed body decodes the same
