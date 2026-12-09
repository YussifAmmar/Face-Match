import cv2
import numpy as np

import config
from core.errors import FaceError


def load_image(path, max_side=config.MAX_IMAGE_SIDE):
    """Read a photo from disk as a BGR array, or raise FaceError if it can't be used."""
    # cv2.imread fails on Windows paths with non-English characters (e.g. Arabic folder names),
    # so read the bytes ourselves and let OpenCV decode them.
    try:
        data = np.fromfile(path, dtype=np.uint8)
    except OSError:
        raise FaceError("Could not read the file.")
    if data.size == 0:
        raise FaceError("The file is empty.")

    image = cv2.imdecode(data, cv2.IMREAD_COLOR)
    if image is None:
        raise FaceError("This file is not a valid image.")

    h, w = image.shape[:2]
    if max(h, w) > max_side:
        scale = max_side / max(h, w)
        image = cv2.resize(image, (round(w * scale), round(h * scale)), interpolation=cv2.INTER_AREA)
    return image
