"""Bake whole-job cubes: DJI Osmo Pocket 4P profile -> CinePrint35 stock -> Rec.709.

    python -m pocket_grade.lut.cli --osm-dir "<...>/OSM - Arri Alexa LogC3" --out out
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from pocket_grade.lut.bake import Profile, bake
from pocket_grade.lut.cube import format_cube, parse_cube

STOCKS = ("160T", "250D", "500T")
PROFILES = (Profile.NORMAL, Profile.DLOG)


def _osm_name(stock: str) -> str:
    return f"Alexa {stock} OSM.cube"


def _out_title(stock: str, profile: Profile) -> str:
    return f"CinePrint35_{stock}_Pocket4P_{profile.value}"


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="pocket-lut", description=__doc__.splitlines()[0])
    ap.add_argument("--osm-dir", type=Path, required=True,
                    help='CinePrint35 "OSM - Arri Alexa LogC3" folder')
    ap.add_argument("--out", type=Path, default=Path("out"))
    ap.add_argument("--size", type=int, default=33)
    args = ap.parse_args(argv)

    missing = [n for n in map(_osm_name, STOCKS) if not (args.osm_dir / n).is_file()]
    if missing:
        print(f"missing in {args.osm_dir}: {', '.join(missing)}", file=sys.stderr)
        return 1

    args.out.mkdir(parents=True, exist_ok=True)
    for stock in STOCKS:
        look = parse_cube((args.osm_dir / _osm_name(stock)).read_text())
        for profile in PROFILES:
            title = _out_title(stock, profile)
            lut = bake(profile, look, size=args.size, title=title)
            path = args.out / f"{title}.cube"
            path.write_text(format_cube(lut))
            print(path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
