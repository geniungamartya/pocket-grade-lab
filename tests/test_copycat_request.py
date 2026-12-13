from pathlib import Path

import pytest
from pydantic import ValidationError

from pocket_grade.recipe import CameraProfile, CopyCatRequest


def test_defaults():
    req = CopyCatRequest(reference_path=Path("ref.png"))
    assert req.camera == CameraProfile.REC709
    assert req.strength == 0.8
    assert req.separate_skin is False
    assert req.protect_skin is True


@pytest.mark.parametrize("name", ["ref.jpg", "ref.jpeg", "ref.png", "REF.JPG", "a.b.Png"])
def test_accepts_jpeg_and_png(name):
    CopyCatRequest(reference_path=Path(name))


@pytest.mark.parametrize("name", ["ref.tif", "ref.exr", "ref", "ref.png.txt"])
def test_rejects_other_files(name):
    with pytest.raises(ValidationError, match="reference_path"):
        CopyCatRequest(reference_path=Path(name))


@pytest.mark.parametrize("s", [-0.01, 1.01])
def test_strength_must_be_in_0_1(s):
    with pytest.raises(ValidationError, match="strength"):
        CopyCatRequest(reference_path=Path("r.png"), strength=s)


def test_request_is_frozen():
    req = CopyCatRequest(reference_path=Path("r.png"))
    with pytest.raises(ValidationError):
        req.strength = 0.5
