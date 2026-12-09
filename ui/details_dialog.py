from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QPainter, QPen
from PySide6.QtWidgets import QDialog, QHBoxLayout, QLabel, QPushButton, QVBoxLayout, QWidget

from ui.qt_image import to_pixmap
from ui.style import AMBER, GREEN, RED

LABEL_COLORS = {"Strong match": GREEN, "Borderline": AMBER, "No match": RED}
CROP_SIZE = 168  # the crops are tiny (96 or 112 px), so they are shown bigger


class ScoreBar(QWidget):
    """A 0..1 bar: the borderline zone in yellow, a line at the threshold and a dot at the score."""

    def __init__(self, result, color):
        super().__init__()
        self.result = result
        self.color = color
        self.setMinimumSize(420, 76)

    def paintEvent(self, event):
        r = self.result
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        left, right = 24, self.width() - 24
        top, height = 30, 12
        middle = top + height / 2

        def x_of(value):
            # Cosine similarity can go below 0, the bar just stops at the ends
            return left + (right - left) * min(max(value, 0.0), 1.0)

        def text_at(x, y, text, bold=False):
            font = p.font()
            font.setBold(bold)
            p.setFont(font)
            p.drawText(QRectF(x - 60, y, 120, 18), Qt.AlignCenter, text)

        p.setPen(Qt.NoPen)
        p.setBrush(QColor("#e8eaed"))
        p.drawRoundedRect(QRectF(left, top, right - left, height), 6, 6)
        p.setBrush(QColor("#fde293"))
        zone_start, zone_end = x_of(r.threshold - r.margin), x_of(r.threshold + r.margin)
        p.drawRect(QRectF(zone_start, top, zone_end - zone_start, height))

        threshold_x = x_of(r.threshold)
        p.setPen(QPen(QColor("#202124"), 2))
        p.drawLine(QPointF(threshold_x, top - 4), QPointF(threshold_x, top + height + 4))
        p.setPen(QColor("#5f6368"))
        text_at(threshold_x, top + height + 6, f"threshold {r.threshold}")
        text_at(left, top + height + 6, "0")
        text_at(right, top + height + 6, "1")

        score_x = x_of(r.score)
        p.setPen(QPen(Qt.white, 2))
        p.setBrush(QColor(self.color))
        p.drawEllipse(QPointF(score_x, middle), 9, 9)
        p.setPen(QColor(self.color))
        text_at(score_x, 4, f"{r.score:.3f}", bold=True)
        p.end()


def crop_column(face, title):
    image = QLabel()
    image.setPixmap(to_pixmap(face.crop).scaled(CROP_SIZE, CROP_SIZE, Qt.KeepAspectRatio, Qt.SmoothTransformation))
    image.setAlignment(Qt.AlignCenter)
    caption = QLabel(title)
    caption.setObjectName("fileName")
    caption.setAlignment(Qt.AlignCenter)
    column = QVBoxLayout()
    column.addWidget(image)
    column.addWidget(caption)
    return column


class DetailsDialog(QDialog):
    """Shows what was actually compared and how close the score was to the threshold."""

    def __init__(self, result, face1, face2, method_name, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Match details")
        color = LABEL_COLORS[result.label]

        verdict = QLabel(result.label)
        verdict.setObjectName("verdict")
        verdict.setStyleSheet(f"color: {color};")
        verdict.setAlignment(Qt.AlignCenter)
        counted_as = "MATCH" if result.is_match else "NO MATCH"
        method = QLabel(f"{method_name}  ·  counted as {counted_as}")
        method.setObjectName("subtitle")
        method.setAlignment(Qt.AlignCenter)

        h, w = face1.crop.shape[:2]
        crops_note = QLabel(f"The two faces exactly as the method saw them: cut out, straightened and resized to {w}×{h}.")
        crops_note.setObjectName("details")
        crops_note.setWordWrap(True)
        crops = QHBoxLayout()
        crops.addStretch()
        crops.addLayout(crop_column(face1, "Face 1"))
        crops.addSpacing(24)
        crops.addLayout(crop_column(face2, "Face 2"))
        crops.addStretch()

        zone_note = QLabel(
            f"Yellow zone = borderline (threshold ± {result.margin}). "
            "A score here could flip with a different photo of the same people."
        )
        zone_note.setObjectName("fileName")
        zone_note.setWordWrap(True)

        close_button = QPushButton("Close")
        close_button.clicked.connect(self.accept)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 16, 20, 16)
        layout.setSpacing(10)
        layout.addWidget(verdict)
        layout.addWidget(method)
        layout.addLayout(crops)
        layout.addWidget(crops_note)
        layout.addWidget(ScoreBar(result, color))
        layout.addWidget(zone_note)
        layout.addWidget(close_button, alignment=Qt.AlignRight)
