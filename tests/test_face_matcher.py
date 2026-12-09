from itertools import combinations
from pathlib import Path

import cv2
import numpy as np
import pytest

import config
from core.classic_matcher import ClassicMatcher
from core.errors import FaceError
from core.face_matcher import FaceMatcher, MatchResult
from core.image_loader import load_image

PHOTOS = sorted((Path(__file__).parent / "data").glob("*.*"))


# Every test that uses `matcher` runs twice: once per method
@pytest.fixture(scope="module", params=["deep", "classic"])
def matcher(request):
    if request.param == "deep":
        return FaceMatcher(
            config.DETECTOR_MODEL,
            config.RECOGNIZER_MODEL,
            config.MATCH_THRESHOLD,
            config.MATCH_MARGIN,
            config.MIN_FACE_CONFIDENCE,
        )
    return ClassicMatcher(
        config.FACE_CASCADE,
        config.EYE_CASCADE,
        config.CLASSIC_MATCH_THRESHOLD,
        config.CLASSIC_MATCH_MARGIN,
    )


def save(path, image):
    cv2.imencode(path.suffix, image)[1].tofile(path)
    return path


def test_arabic_path(tmp_path):
    folder = tmp_path / "صور"
    folder.mkdir()
    path = save(folder / "وجه.png", np.zeros((64, 64, 3), np.uint8))
    assert load_image(path).shape == (64, 64, 3)


def test_big_image_is_shrunk(tmp_path):
    path = save(tmp_path / "big.png", np.zeros((3000, 2000, 3), np.uint8))
    assert load_image(path, max_side=1000).shape == (1000, 667, 3)


@pytest.mark.parametrize("content", [b"", b"not an image" * 10])
def test_bad_file(tmp_path, content):
    path = tmp_path / "bad.jpg"
    path.write_bytes(content)
    with pytest.raises(FaceError):
        load_image(path)


@pytest.mark.parametrize(
    "score, label",
    [(0.9, "Strong match"), (0.55, "Borderline"), (0.45, "Borderline"), (0.1, "No match")],
)
def test_result_label(score, label):
    assert MatchResult(score, threshold=0.5, margin=0.1).label == label


def test_crop_is_kept(matcher):
    face = matcher.find_face(load_image(PHOTOS[0]))
    assert face.crop.shape[:2] in [(112, 112), (96, 96)]


def test_no_face(matcher):
    with pytest.raises(FaceError):
        matcher.find_face(np.full((300, 300, 3), 127, np.uint8))


# Photos in tests/data are named <person>_<n>, e.g. hopper_1.jpg.
# Same person must match, different people must not.
# Note: the classic threshold was picked from these same photos, so passing here
# says little about real photos. The deep learning threshold comes from OpenCV.
@pytest.mark.parametrize("a, b", list(combinations(PHOTOS, 2)), ids=lambda p: p.stem)
def test_photo_pairs(matcher, a, b):
    face1 = matcher.find_face(load_image(a))
    face2 = matcher.find_face(load_image(b))
    same_person = a.stem.split("_")[0] == b.stem.split("_")[0]
    assert matcher.compare(face1, face2).is_match == same_person
