import json

import pytest

from pocket_grade.recipe import (
    SCHEMA_VERSION,
    CameraProfile,
    GradeRecipe,
    HueShift,
    UnsupportedSchemaVersion,
)


def _sample() -> GradeRecipe:
    return GradeRecipe(
        camera=CameraProfile.DJI_DLOG,
        shifters=(HueShift(target_hue=30, d_hue=-10, d_sat=0.2),),
    ).with_basic(exposure=0.5, temperature=12.0, saturation=1.1)


# --- JSON round-trip --------------------------------------------------------

def test_json_round_trip_is_lossless():
    r = _sample()
    assert GradeRecipe.from_json(r.to_json()) == r


def test_json_contains_schema_version():
    data = json.loads(GradeRecipe().to_json())
    assert data["schema_version"] == SCHEMA_VERSION


def test_json_without_version_is_rejected():
    data = json.loads(GradeRecipe().to_json())
    del data["schema_version"]
    with pytest.raises(UnsupportedSchemaVersion):
        GradeRecipe.from_json(json.dumps(data))


def test_newer_major_version_is_rejected_with_clear_error():
    data = json.loads(GradeRecipe().to_json())
    data["schema_version"] = "2.0"
    with pytest.raises(UnsupportedSchemaVersion, match="2.0"):
        GradeRecipe.from_json(json.dumps(data))


def test_newer_minor_version_is_accepted():
    major = SCHEMA_VERSION.split(".")[0]
    data = json.loads(GradeRecipe().to_json())
    data["schema_version"] = f"{major}.99"
    assert GradeRecipe.from_json(json.dumps(data)) == GradeRecipe()


# --- content hash (used for immutable LUT file names) -------------------------

def test_same_recipe_same_hash():
    assert _sample().content_hash() == _sample().content_hash()


def test_one_slider_change_changes_hash():
    r = _sample()
    assert r.with_basic(exposure=0.51).content_hash() != r.content_hash()


def test_hash_ignores_key_order_and_whitespace():
    r = _sample()
    data = json.loads(r.to_json())
    shuffled = json.dumps(dict(reversed(list(data.items()))), indent=4)
    assert GradeRecipe.from_json(shuffled).content_hash() == r.content_hash()


def test_hash_is_short_hex_safe_for_filenames():
    h = GradeRecipe().content_hash()
    assert len(h) == 12 and all(c in "0123456789abcdef" for c in h)
