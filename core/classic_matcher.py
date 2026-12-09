"""Face matching with classic image processing only, no deep learning.

  find the face  -> Haar cascade (Viola-Jones)
  straighten it  -> find both eyes with another Haar cascade and rotate so they are level
  describe it    -> LBP (Local Binary Patterns) histograms on an 8x8 grid
  compare        -> chi-square distance between the two histograms

It is here as an option to compare against the deep learning method.
It works on easy photos but is much less reliable with different lighting,
head angles, glasses or age, because LBP describes texture, not identity.
"""

import math

import cv2
import numpy as np

from core.errors import FaceError
from core.face_matcher import Face, MatchResult

FACE_SIZE = 96  # every face is resized to 96x96 before it is described
GRID = 8  # 8x8 cells of 12x12 pixels each


def make_uniform_table():
    # "Uniform" LBP codes change between 0 and 1 at most twice around the circle (e.g. 00111000).
    # They stand for edges, corners and flat spots. Each one gets its own bin, the rest share bin 58.
    table = np.full(256, 58, np.uint8)
    next_bin = 0
    for code in range(256):
        bits = [(code >> i) & 1 for i in range(8)]
        changes = sum(bits[i] != bits[(i + 1) % 8] for i in range(8))
        if changes <= 2:
            table[code] = next_bin
            next_bin += 1
    return table


UNIFORM = make_uniform_table()


def lbp(gray):
    """Give every pixel an 8-bit code: bit i is 1 if neighbour i is at least as bright."""
    center = gray[1:-1, 1:-1]
    h, w = center.shape
    codes = np.zeros((h, w), np.uint8)
    neighbours = [(0, 0), (0, 1), (0, 2), (1, 2), (2, 2), (2, 1), (2, 0), (1, 0)]
    for bit, (dy, dx) in enumerate(neighbours):
        codes |= (gray[dy:dy + h, dx:dx + w] >= center).astype(np.uint8) << bit
    return codes


def describe(face):
    """One 59-bin histogram per grid cell, so it keeps *where* each texture is on the face."""
    codes = UNIFORM[lbp(face)]
    hists = []
    for row in np.array_split(codes, GRID):
        for cell in np.array_split(row, GRID, axis=1):
            hist = np.bincount(cell.ravel(), minlength=59).astype(np.float32)
            hists.append(hist / hist.sum())
    return np.concatenate(hists)


class ClassicMatcher:
    def __init__(self, face_cascade, eye_cascade, threshold, margin):
        self.face_finder = cv2.CascadeClassifier(str(face_cascade))
        self.eye_finder = cv2.CascadeClassifier(str(eye_cascade))
        if self.face_finder.empty() or self.eye_finder.empty():
            raise cv2.error("Could not load the Haar cascade files.")
        self.threshold = threshold
        self.margin = margin
        # CLAHE evens out lighting in small tiles, which works better on faces than equalizeHist
        self.clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(4, 4))

    def find_face(self, image):
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        faces = self.face_finder.detectMultiScale(gray, scaleFactor=1.1, minNeighbors=5, minSize=(30, 30))
        if len(faces) == 0:
            raise FaceError("No face found. Try a clear, front-facing photo.")

        x, y, w, h = max(faces, key=lambda f: f[2] * f[3])
        eyes = self.find_eyes(gray[y:y + h, x:x + w])
        eyes = [(x + ex, y + ey) for ex, ey in eyes]  # face coordinates -> photo coordinates

        if len(eyes) == 2:
            # Rotate the whole photo around the face center so the eyes are level, then cut the face out
            (lx, ly), (rx, ry) = eyes
            angle = math.degrees(math.atan2(ry - ly, rx - lx))
            rotation = cv2.getRotationMatrix2D((x + w / 2, y + h / 2), angle, 1.0)
            gray = cv2.warpAffine(gray, rotation, (gray.shape[1], gray.shape[0]), borderMode=cv2.BORDER_REPLICATE)

        # The Haar box includes some hair and background, keep only the inner part of the face
        mx, my = w // 8, h // 10
        face = gray[y + my:y + h - my // 2, x + mx:x + w - mx]
        face = cv2.resize(face, (FACE_SIZE, FACE_SIZE), interpolation=cv2.INTER_AREA)
        face = self.clahe.apply(face)
        return Face(
            box=(int(x), int(y), int(w), int(h)),
            landmarks=eyes,
            # Also keep the mirrored face: selfie cameras often flip the photo
            feature=np.stack([describe(face), describe(cv2.flip(face, 1))]),
            faces_in_photo=len(faces),
            crop=face,  # 96x96 gray
        )

    def find_eyes(self, face):
        """Return the centers of the left and right eye, or [] if both weren't found."""
        h, w = face.shape
        found = self.eye_finder.detectMultiScale(face[: h // 2], scaleFactor=1.1, minNeighbors=5, minSize=(w // 10, w // 10))
        left = [e for e in found if e[0] + e[2] / 2 < w / 2]
        right = [e for e in found if e[0] + e[2] / 2 >= w / 2]
        if not left or not right:
            return []
        centers = []
        for side in (left, right):
            ex, ey, ew, eh = max(side, key=lambda e: e[2] * e[3])
            centers.append((int(ex + ew / 2), int(ey + eh / 2)))
        return centers

    def compare(self, face1, face2):
        # Compare face 1 with face 2 as it is and mirrored, and keep the closer one
        a = face1.feature[0]
        distance = min(chi_square(a, b) for b in face2.feature)
        # Turned into a 0..1 similarity so the window can show both methods the same way
        score = 1.0 - distance
        return MatchResult(score, self.threshold, self.margin)


def chi_square(a, b):
    """0 for identical histograms, up to 1 for completely different ones (averaged over the cells)."""
    return float(0.5 * np.sum((a - b) ** 2 / (a + b + 1e-10)) / (GRID * GRID))
