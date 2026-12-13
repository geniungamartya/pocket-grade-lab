"""DRX file text <-> bodies. Everything outside <Body> must stay byte-identical."""

import pytest

from pocket_grade.drx.body import encode_body
from pocket_grade.drx.container import DrxDocument, DrxError

RAW_A = b"\x08\x01" * 20
RAW_B = b"\x12\x03abc"


def make_text(a: bytes = RAW_A, b: bytes = RAW_B) -> str:
    return (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<!--DbAppVer="21.1.0.0001" DbPrjVer="13"-->\n'
        '<Gallery::GyStill DbId="x">\n'
        " <Label>test</Label>\n"
        " <pClipFullVer>\n"
        f"   <Body>{encode_body(a).hex()}</Body>\n"
        " </pClipFullVer>\n"
        f" <Body>{encode_body(b).hex()}</Body>\n"
        "</Gallery::GyStill>\n"
    )


def test_unchanged_document_is_byte_identical():
    text = make_text()
    assert DrxDocument.parse(text).to_text() == text


def test_reads_app_version_from_header_comment():
    assert DrxDocument.parse(make_text()).app_version == "21.1.0.0001"


def test_bodies_decode_to_raw_protobuf_in_file_order():
    doc = DrxDocument.parse(make_text())
    assert doc.body_count == 2
    assert doc.raw(0) == RAW_A and doc.raw(1) == RAW_B


def test_with_raw_changes_only_that_body():
    text = make_text()
    doc = DrxDocument.parse(text)
    new = doc.with_raw(0, b"\x08\x02")
    assert new.raw(0) == b"\x08\x02"
    assert new.raw(1) == RAW_B
    assert doc.to_text() == text  # original untouched
    # everything except the first <Body> content is identical
    before, after = text.split("<Body>", 1)[0], new.to_text().split("<Body>", 1)[0]
    assert before == after
    assert new.to_text().rsplit("<Body>", 1)[1] == text.rsplit("<Body>", 1)[1]


def test_body_index_out_of_range_raises():
    with pytest.raises(IndexError):
        DrxDocument.parse(make_text()).raw(5)


def test_text_without_body_raises():
    with pytest.raises(DrxError):
        DrxDocument.parse("<?xml version='1.0'?><x/>")


def test_file_io_round_trip(tmp_path):
    p = tmp_path / "t.drx"
    p.write_bytes(make_text().encode())
    doc = DrxDocument.read(p)
    out = tmp_path / "out.drx"
    doc.write(out)
    assert out.read_bytes() == p.read_bytes()
