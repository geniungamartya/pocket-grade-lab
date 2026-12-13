import math

import pytest
from pydantic import ValidationError

from pocket_grade.recipe import Basic, CameraProfile, GradeRecipe, HueShift


# --- defaults -------------------------------------------------------------

def test_default_recipe_is_neutral():
    r = GradeRecipe()
    b = r.basic
    assert r.camera == CameraProfile.REC709
    assert (b.exposure, b.temperature, b.tint) == (0.0, 0.0, 0.0)
    assert (b.contrast, b.saturation) == (1.0, 1.0)
    assert (b.highlight, b.shadow, b.density, b.skin_tone) == (0.0, 0.0, 0.0, 0.0)
    assert r.shifters == ()


def test_supported_cameras_are_rec709_and_dji_dlog():
    assert {c.value for c in CameraProfile} == {"standard/rec709", "dji/d-log"}


# --- validation -----------------------------------------------------------

@pytest.mark.parametrize(
    "field,value",
    [
        ("exposure", 10.0),      # range is [-4, 4] stops
        ("exposure", -4.5),
        ("saturation", -1.0),    # range is [0, 2]
        ("contrast", 2.5),       # range is [0, 2]
        ("temperature", 101.0),  # range is [-100, 100]
        ("highlight", 1.5),      # range is [-1, 1]
    ],
)
def test_out_of_range_value_is_rejected_and_names_the_field(field, value):
    with pytest.raises(ValidationError) as e:
        Basic(**{field: value})
    assert field in str(e.value)


@pytest.mark.parametrize("bad", [math.nan, math.inf, -math.inf])
def test_nan_and_inf_are_rejected(bad):
    with pytest.raises(ValidationError):
        Basic(exposure=bad)


def test_unknown_camera_profile_is_rejected():
    with pytest.raises(ValidationError):
        GradeRecipe(camera="panasonic/x-log")


def test_unknown_field_is_rejected():
    with pytest.raises(ValidationError):
        GradeRecipe(exposur=1.0)  # typo must not pass silently


def test_hue_shift_ranges():
    HueShift(target_hue=359.9, d_hue=-180, d_sat=1, d_lum=-1)  # edges ok
    with pytest.raises(ValidationError):
        HueShift(target_hue=360)  # [0, 360)
    with pytest.raises(ValidationError):
        HueShift(target_hue=10, d_hue=200)


def test_max_six_shifters():
    six = tuple(HueShift(target_hue=i * 60) for i in range(6))
    GradeRecipe(shifters=six)
    with pytest.raises(ValidationError):
        GradeRecipe(shifters=six + (HueShift(target_hue=5),))


# --- immutability ---------------------------------------------------------

def test_recipe_is_frozen():
    r = GradeRecipe()
    with pytest.raises(ValidationError):
        r.camera = CameraProfile.DJI_DLOG
    with pytest.raises(ValidationError):
        r.basic.exposure = 1.0


def test_with_basic_returns_new_recipe_and_keeps_old_one():
    r = GradeRecipe()
    r2 = r.with_basic(exposure=1.0)
    assert r2.basic.exposure == 1.0
    assert r.basic.exposure == 0.0
    assert r2 is not r


def test_with_basic_still_validates():
    with pytest.raises(ValidationError):
        GradeRecipe().with_basic(saturation=-1.0)


def test_with_validates_top_level_changes():
    r = GradeRecipe().with_(camera=CameraProfile.DJI_DLOG)
    assert r.camera == CameraProfile.DJI_DLOG
    with pytest.raises(ValidationError):
        GradeRecipe().with_(camera="nope")
