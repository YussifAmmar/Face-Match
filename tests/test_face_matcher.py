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

DATA = Path(__file__).parent / "data"
PHOTOS = sorted(DATA.glob("*.*"))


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
    face = matcher.find_faces(load_image(PHOTOS[0]))[0]
    assert face.crop.shape[:2] in [(112, 112), (96, 96)]


def test_no_face(matcher):
    with pytest.raises(FaceError):
        matcher.find_faces(np.full((300, 300, 3), 127, np.uint8))


def test_every_face_is_found(matcher):
    # Two different people side by side in one photo
    astronaut = load_image(DATA / "astronaut_1.png")
    hopper = load_image(DATA / "hopper_1.jpg")[:512]
    faces = matcher.find_faces(np.hstack([astronaut, hopper]))

    sizes = [f.box[2] * f.box[3] for f in faces]
    assert sizes == sorted(sizes, reverse=True)

    # Each face must carry its own features, not the biggest face's
    left = next(f for f in faces if f.box[0] < 512)
    right = next(f for f in faces if f.box[0] >= 512)
    other_photo = matcher.find_faces(load_image(DATA / "hopper_3.jpg"))[0]
    assert matcher.compare(right, other_photo).score > matcher.compare(left, other_photo).score


# Photos in tests/data are named <person>_<n>, e.g. hopper_1.jpg.
# Same person must match, different people must not.
# Note: the classic threshold was picked from these same photos, so passing here
# says little about real photos. The deep learning threshold comes from OpenCV.
@pytest.mark.parametrize("a, b", list(combinations(PHOTOS, 2)), ids=lambda p: p.stem)
def test_photo_pairs(matcher, a, b):
    face1 = matcher.find_faces(load_image(a))[0]
    face2 = matcher.find_faces(load_image(b))[0]
    same_person = a.stem.split("_")[0] == b.stem.split("_")[0]
    assert matcher.compare(face1, face2).is_match == same_person
