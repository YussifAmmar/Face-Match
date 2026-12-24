from dataclasses import dataclass

import cv2
import numpy as np

from core.errors import FaceError


@dataclass
class Face:
    box: tuple  # x, y, width, height
    landmarks: list  # 5 (x, y) points: eyes, nose tip, mouth corners
    feature: np.ndarray  # 128 numbers that describe the face
    crop: np.ndarray  # the cut-out face the method actually looked at (shown in the details window)


@dataclass
class MatchResult:
    score: float
    threshold: float
    margin: float  # scores this close to the threshold, on either side, are called borderline

    @property
    def is_match(self):
        return self.score >= self.threshold

    @property
    def label(self):
        if abs(self.score - self.threshold) < self.margin:
            return "Borderline"
        return "Strong match" if self.is_match else "No match"


class FaceMatcher:
    def __init__(self, detector_model, recognizer_model, threshold, margin, min_confidence):
        # Loading the models is the slow part, so it happens once at startup
        self.detector = cv2.FaceDetectorYN.create(str(detector_model), "", (320, 320), min_confidence)
        self.recognizer = cv2.FaceRecognizerSF.create(str(recognizer_model), "")
        self.threshold = threshold
        self.margin = margin

    def find_faces(self, image):
        """Find every face in the photo, biggest first."""
        h, w = image.shape[:2]
        self.detector.setInputSize((w, h))
        _, rows = self.detector.detect(image)
        if rows is None:
            raise FaceError("No face found. Try a clear, front-facing photo.")

        # Each row from YuNet is: x, y, w, h, then 5 landmark points (x, y), then the score
        rows = sorted(rows, key=lambda r: r[2] * r[3], reverse=True)
        return [self.make_face(image, row) for row in rows]

    def make_face(self, image, row):
        """Cut out one detected face and compute its feature vector."""
        aligned = self.recognizer.alignCrop(image, row)
        return Face(
            box=tuple(int(v) for v in row[:4]),
            landmarks=[(int(row[i]), int(row[i + 1])) for i in range(4, 14, 2)],
            feature=self.recognizer.feature(aligned),
            crop=aligned,  # 112x112, rotated so the eyes are level
        )

    def compare(self, face1, face2):
        score = self.recognizer.match(face1.feature, face2.feature, cv2.FaceRecognizerSF_FR_COSINE)
        return MatchResult(score, self.threshold, self.margin)
