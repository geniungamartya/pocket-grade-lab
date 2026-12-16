"""Before/after preview of baked cubes on real clips, via ffmpeg's lut3d.

One PNG per clip: before | 160T | 250D | 500T (one frame, scaled panels).

    python -m pocket_grade.lut.preview --clips misc --luts out --out misc/preview
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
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


VIDEO_SUFFIXES = {".mp4", ".mov"}


def _probe(clip: Path) -> dict:
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration:format_tags",
         "-of", "json", str(clip)],
        capture_output=True, text=True, check=True,
    ).stdout
    return json.loads(out)["format"]


def read_tags(clip: Path) -> dict[str, str]:
    """Container metadata tags of ``clip`` (ffprobe format_tags)."""
    return _probe(clip).get("tags", {})


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="pocket-preview", description=__doc__.splitlines()[0])
    ap.add_argument("--clips", type=Path, required=True, help="folder with .mp4/.mov clips")
    ap.add_argument("--luts", type=Path, default=Path("out"), help="folder with baked cubes")
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--width", type=int, default=480, help="width of each panel")
    args = ap.parse_args(argv)

    clips = sorted(p for p in args.clips.iterdir() if p.suffix.lower() in VIDEO_SUFFIXES)
    args.out.mkdir(parents=True, exist_ok=True)
    for clip in clips:
        info = _probe(clip)
        try:
            profile = profile_from_tags(info.get("tags", {}))
        except UnsupportedProfile as e:
            print(f"skip {clip.name}: {e}", file=sys.stderr)
            continue
        png = args.out / f"{clip.stem}.png"
        at = float(info.get("duration", 0)) / 2
        cmd = ffmpeg_args(clip, luts_for(profile, args.luts), png, at=at, width=args.width)
        subprocess.run(cmd, check=True)
        print(f"{png}  ({profile.value})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
