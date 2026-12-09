import cv2
from PySide6.QtGui import QImage, QPixmap


def to_pixmap(image):
    """OpenCV image (BGR or gray) -> QPixmap that Qt can show."""
    if image.ndim == 2:
        image = cv2.cvtColor(image, cv2.COLOR_GRAY2BGR)
    rgb = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
    h, w = rgb.shape[:2]
    qimage = QImage(rgb.data, w, h, rgb.strides[0], QImage.Format_RGB888)
    return QPixmap.fromImage(qimage.copy())
