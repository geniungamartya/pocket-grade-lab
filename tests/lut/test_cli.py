"""CLI: bake every (stock x profile) whole-job cube from the CinePrint OSM folder.

Real OSM LUTs are a paid product: tests use tiny fake ones in tmp_path.
"""

import numpy as np
import pytest

from pocket_grade.lut.bake import Profile, bake
from pocket_grade.lut.cli import STOCKS, main
from pocket_grade.lut.cube import Lut3D, format_cube, parse_cube

EXPECTED = {
    f"CinePrint35_{stock}_Pocket4P_{profile}.cube"
    for stock in ("160T", "250D", "500T")
    for profile in ("Normal", "DLog")
}


@pytest.fixture
def osm_dir(tmp_path):
    d = tmp_path / "OSM - Arri Alexa LogC3"
    d.mkdir()
    rng = np.random.default_rng(8)
    for stock in STOCKS:
        lut = Lut3D(table=rng.random((5, 5, 5, 3)), title=f"Alexa {stock}")
        (d / f"Alexa {stock} OSM.cube").write_text(format_cube(lut))
    return d


def test_writes_six_cubes_with_expected_names(osm_dir, tmp_path):
    out = tmp_path / "out" / "nested"  # created if missing
    assert main(["--osm-dir", str(osm_dir), "--out", str(out)]) == 0
    assert {p.name for p in out.iterdir()} == EXPECTED


def test_each_cube_has_title_and_size_33(osm_dir, tmp_path):
    main(["--osm-dir", str(osm_dir), "--out", str(tmp_path)])
    for name in EXPECTED:
        lut = parse_cube((tmp_path / name).read_text())
        assert lut.title == name.removesuffix(".cube")
        assert lut.size == 33


def test_content_is_bake_of_matching_osm(osm_dir, tmp_path):
    main(["--osm-dir", str(osm_dir), "--out", str(tmp_path)])
    osm = parse_cube((osm_dir / "Alexa 250D OSM.cube").read_text())
    got = parse_cube((tmp_path / "CinePrint35_250D_Pocket4P_DLog.cube").read_text())
    np.testing.assert_allclose(got.table, bake(Profile.DLOG, osm, size=33).table, atol=1e-6)


def test_missing_osm_fails_and_writes_nothing(osm_dir, tmp_path, capsys):
    (osm_dir / "Alexa 500T OSM.cube").unlink()
    out = tmp_path / "out"
    assert main(["--osm-dir", str(osm_dir), "--out", str(out)]) != 0
    assert "Alexa 500T OSM.cube" in capsys.readouterr().err
    assert not out.exists() or not any(out.iterdir())
