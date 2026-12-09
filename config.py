"""All the app settings in one place."""

import sys
from pathlib import Path

# When running as a PyInstaller build, bundled files are unpacked into sys._MEIPASS
BASE_DIR = Path(getattr(sys, "_MEIPASS", Path(__file__).parent))

DETECTOR_MODEL = BASE_DIR / "models" / "face_detection_yunet_2023mar.onnx"
RECOGNIZER_MODEL = BASE_DIR / "models" / "face_recognition_sface_2021dec.onnx"

# Cosine similarity at or above this means the same person.
# 0.363 is the value OpenCV recommends for SFace.
MATCH_THRESHOLD = 0.363
# Scores within this distance of the threshold are labelled "Borderline" in the details window
MATCH_MARGIN = 0.1

# Classic method (no deep learning): Haar cascades from OpenCV + LBP histograms.
FACE_CASCADE = BASE_DIR / "models" / "haarcascade_frontalface_default.xml"
EYE_CASCADE = BASE_DIR / "models" / "haarcascade_eye.xml"

# LBP similarity (0..1) at or above this means the same person.
# There is no standard value for LBP. This one was picked from the photos in tests/data.
CLASSIC_MATCH_THRESHOLD = 0.62
# LBP scores sit much closer together, so the borderline zone is narrower
CLASSIC_MATCH_MARGIN = 0.03

# Which camera to use for "Take photo" (0 is the built-in webcam on most laptops)
CAMERA_INDEX = 0

# How sure the detector must be before it counts something as a face (0..1)
MIN_FACE_CONFIDENCE = 0.8

# Bigger photos are shrunk first, it makes detection faster and doesn't hurt accuracy
MAX_IMAGE_SIDE = 1600
