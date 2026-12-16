"""Before/after preview of baked cubes on real clips, via ffmpeg's lut3d.

One PNG per clip: before | 160T | 250D | 500T (one frame, scaled panels).
"""

from __future__ import annotations

from collections.abc import Mapping
from pathlib import Path

from pocket_grade.lut.bake import Profile

DJI_GAMMA_TAG = "com.dji.camera.ColorGammaSxS"
_DJI_GAMMA = {"D-Log": Profile.DLOG, "Rec.709": Profile.NORMAL}


class UnsupportedProfile(ValueError):
    """The clip was shot in a profile we have no cubes for."""


def profile_from_tags(tags: Mapping[str, str]) -> Profile:
    """Container tags (ffprobe format_tags) -> camera profile."""
    gamma = tags.get(DJI_GAMMA_TAG)
    if gamma is None:
        return Profile.NORMAL  # non-DJI (e.g. iPhone SDR): Rec.709
    if gamma not in _DJI_GAMMA:
        raise UnsupportedProfile(f"DJI profile {gamma!r} not supported")
    return _DJI_GAMMA[gamma]


def luts_for(profile: Profile, lut_dir: Path) -> list[Path]:
    luts = sorted(lut_dir.glob(f"*_{profile.value}.cube"))
    if not luts:
        raise FileNotFoundError(f"no *_{profile.value}.cube in {lut_dir}")
    return luts


def _escape(path: Path) -> str:
    # ffmpeg escaping has two levels (see "Notes on filtergraph escaping"):
    # 1) option value: backslash-escape \ ' :   2) filtergraph: \ ' [ ] , ;
    s = str(path)
    for c in "\\':":
        s = s.replace(c, "\\" + c)
    out = []
    for ch in s:
        out.append("\\" + ch if ch in "\\'[],;" else ch)
    return "".join(out)


def ffmpeg_args(clip: Path, luts: list[Path], out_png: Path, *, at: float, width: int) -> list[str]:
    n = len(luts) + 1
    labels = [f"[s{i}]" for i in range(n)]
    parts = [f"[0:v]scale={width}:-2,format=rgb48le,split={n}{''.join(labels)}"]
    panels = [labels[0]]
    for i, lut in enumerate(luts, start=1):
        parts.append(f"{labels[i]}lut3d=file={_escape(lut)}:interp=trilinear[p{i}]")
        panels.append(f"[p{i}]")
    parts.append(f"{''.join(panels)}hstack=inputs={n}")
    return [
        "ffmpeg", "-v", "error", "-y",
        "-ss", str(at), "-i", str(clip),
        "-filter_complex", ";".join(parts),
        "-frames:v", "1",
        str(out_png),
    ]
