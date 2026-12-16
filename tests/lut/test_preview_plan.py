"""Preview, pure parts: which profile a clip is, which cubes, which ffmpeg call."""

from pathlib import Path

import pytest

from pocket_grade.lut.bake import Profile
from pocket_grade.lut.preview import (
    UnsupportedProfile,
    ffmpeg_args,
    luts_for,
    profile_from_tags,
)

# --- profile detection ------------------------------------------------------

DJI = "com.dji.camera.ColorGammaSxS"


def test_dji_dlog_tag_is_dlog():
    assert profile_from_tags({DJI: "D-Log", "encoder": "DJI OsmoPocket4P"}) is Profile.DLOG


def test_dji_rec709_tag_is_normal():
    assert profile_from_tags({DJI: "Rec.709"}) is Profile.NORMAL


def test_no_dji_tag_is_normal():  # e.g. iPhone SDR
    assert profile_from_tags({"com.apple.quicktime.make": "Apple"}) is Profile.NORMAL


@pytest.mark.parametrize("gamma", ["D-Log M", "D-Log 2", "HLG"])
def test_other_dji_profiles_are_rejected(gamma):
    with pytest.raises(UnsupportedProfile, match=gamma):
        profile_from_tags({DJI: gamma})


# --- cube selection ------------------------------------------------------------

@pytest.fixture
def lut_dir(tmp_path):
    for stock in ("500T", "160T", "250D"):
        for prof in ("Normal", "DLog"):
            (tmp_path / f"CinePrint35_{stock}_Pocket4P_{prof}.cube").write_text("")
    return tmp_path


def test_luts_for_picks_profile_sorted_by_stock(lut_dir):
    names = [p.name for p in luts_for(Profile.DLOG, lut_dir)]
    assert names == [
        "CinePrint35_160T_Pocket4P_DLog.cube",
        "CinePrint35_250D_Pocket4P_DLog.cube",
        "CinePrint35_500T_Pocket4P_DLog.cube",
    ]


def test_luts_for_missing_raises(tmp_path):
    with pytest.raises(FileNotFoundError, match="DLog"):
        luts_for(Profile.DLOG, tmp_path)


# --- ffmpeg command --------------------------------------------------------------

def _args(luts=None):
    luts = luts or [Path("out/a.cube"), Path("out/b.cube"), Path("out/c.cube")]
    return ffmpeg_args(Path("clip.mp4"), luts, Path("prev.png"), at=2.5, width=480)


def test_seeks_reads_clip_and_writes_one_frame():
    a = _args()
    assert a[0] == "ffmpeg"
    assert a[a.index("-ss") + 1] == "2.5"
    assert a[a.index("-i") + 1] == "clip.mp4"
    assert a[a.index("-frames:v") + 1] == "1"
    assert a[-1] == "prev.png"


def test_graph_has_before_plus_one_panel_per_lut():
    graph = _args()[_args().index("-filter_complex") + 1]
    assert graph.count("lut3d=") == 3
    assert "interp=trilinear" in graph
    assert "hstack=inputs=4" in graph
    assert "scale=480:-2" in graph


def test_lut_path_with_quote_and_colon_is_escaped_twice():
    graph_idx = _args().index("-filter_complex") + 1
    graph = _args([Path("my luts/it's:x.cube")])[graph_idx]
    # level 1: it\'s\:x   level 2: each \ and ' escaped again
    assert r"file=my luts/it\\\'s\\:x.cube:interp" in graph
