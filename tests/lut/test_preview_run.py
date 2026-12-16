"""Preview end to end with real ffmpeg on tiny synthetic clips (skipped if absent)."""

import json
import shutil
import subprocess
from pathlib import Path

import pytest

from pocket_grade.lut.cube import Lut3D, format_cube
from pocket_grade.lut.preview import main, read_tags

pytestmark = pytest.mark.skipif(
    not (shutil.which("ffmpeg") and shutil.which("ffprobe")), reason="needs ffmpeg"
)
DJI = "com.dji.camera.ColorGammaSxS"


def _clip(path: Path, gamma: str | None = None) -> Path:
    meta = ["-metadata", f"{DJI}={gamma}", "-movflags", "use_metadata_tags"] if gamma else []
    subprocess.run(
        ["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "testsrc=size=64x36:rate=5",
         "-t", "2", "-pix_fmt", "yuv420p", *meta, str(path)],
        check=True,
    )
    return path


def _width(png: Path) -> int:
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "stream=width", "-of", "json", str(png)],
        capture_output=True, text=True, check=True,
    ).stdout
    return json.loads(out)["streams"][0]["width"]


@pytest.fixture
def lut_dir(tmp_path):
    d = tmp_path / "my luts: v1"  # space + colon on purpose
    d.mkdir()
    for stock in ("160T", "250D", "500T"):
        for prof in ("Normal", "DLog"):
            lut = Lut3D.identity(2)
            (d / f"CinePrint35_{stock}_Pocket4P_{prof}.cube").write_text(format_cube(lut))
    return d


def test_read_tags_sees_dji_gamma(tmp_path):
    assert read_tags(_clip(tmp_path / "a.mp4", "D-Log"))[DJI] == "D-Log"


def test_writes_one_png_per_clip_with_four_panels(tmp_path, lut_dir):
    clips = tmp_path / "clips"
    clips.mkdir()
    _clip(clips / "dlog.MP4", "D-Log")
    _clip(clips / "phone.mov")
    out = tmp_path / "preview"
    assert main(["--clips", str(clips), "--luts", str(lut_dir), "--out", str(out),
                 "--width", "32"]) == 0
    assert sorted(p.name for p in out.iterdir()) == ["dlog.png", "phone.png"]
    assert _width(out / "dlog.png") == 4 * 32


def test_unsupported_clip_is_skipped_with_message(tmp_path, lut_dir, capsys):
    clips = tmp_path / "clips"
    clips.mkdir()
    _clip(clips / "hlg.mp4", "HLG")
    _clip(clips / "ok.mp4", "Rec.709")
    out = tmp_path / "preview"
    assert main(["--clips", str(clips), "--luts", str(lut_dir), "--out", str(out)]) == 0
    assert [p.name for p in out.iterdir()] == ["ok.png"]
    assert "hlg.mp4" in capsys.readouterr().err
