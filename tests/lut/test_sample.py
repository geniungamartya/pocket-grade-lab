import numpy as np

from pocket_grade.lut.cube import Lut3D


def _random_lut(n: int = 5) -> Lut3D:
    return Lut3D(table=np.random.default_rng(1).random((n, n, n, 3)))


# --- identity ---------------------------------------------------------------

def test_identity_table_holds_grid_coordinates():
    lut = Lut3D.identity(3)
    assert lut.size == 3
    np.testing.assert_array_equal(lut.table[2, 1, 0], [1.0, 0.5, 0.0])


def test_identity_returns_input():
    rgb = np.random.default_rng(2).random((100, 3))
    np.testing.assert_allclose(Lut3D.identity(33).apply(rgb), rgb, atol=1e-12)


# --- exact and interpolated values ------------------------------------------

def test_grid_point_returns_exact_table_value():
    lut = _random_lut(5)
    # grid index (r=1, g=3, b=4) on a 5-point grid -> coords /4
    out = lut.apply(np.array([0.25, 0.75, 1.0]))
    np.testing.assert_allclose(out, lut.table[1, 3, 4], atol=1e-12)


def test_halfway_between_two_grid_points_is_their_average():
    lut = _random_lut(5)
    out = lut.apply(np.array([0.125, 0.0, 0.0]))  # between r index 0 and 1
    expected = (lut.table[0, 0, 0] + lut.table[1, 0, 0]) / 2
    np.testing.assert_allclose(out, expected, atol=1e-12)


# --- shapes / purity ---------------------------------------------------------

def test_keeps_image_shape():
    img = np.random.default_rng(3).random((4, 6, 3))
    assert _random_lut().apply(img).shape == (4, 6, 3)


def test_does_not_modify_input():
    rgb = np.array([[0.1, 0.2, 0.3]])
    before = rgb.copy()
    _random_lut().apply(rgb)
    np.testing.assert_array_equal(rgb, before)
