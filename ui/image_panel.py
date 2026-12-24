from pathlib import Path

from PySide6.QtCore import QPoint, QSize, Qt, Signal
from PySide6.QtGui import QColor, QPainter, QPen
from PySide6.QtWidgets import QFileDialog, QFrame, QHBoxLayout, QLabel, QPushButton, QSizePolicy, QVBoxLayout

from core.errors import FaceError
from core.image_loader import load_image
from ui.camera_dialog import CameraDialog
from ui.qt_image import to_pixmap
from ui.style import BLUE

IMAGE_FILTER = "Images (*.jpg *.jpeg *.png *.bmp *.webp *.tif *.tiff)"


class ImageView(QLabel):
    """Shows a photo scaled to fit and reports where it was clicked."""

    clicked = Signal(int, int)  # x, y in the photo's own pixels
    PLACEHOLDER = "Drop an image here\nor click to select"

    def __init__(self):
        super().__init__(self.PLACEHOLDER)
        self.original = None
        self.setObjectName("imageView")
        self.setAlignment(Qt.AlignCenter)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        self.setCursor(Qt.PointingHandCursor)

    def set_image(self, pixmap):
        self.original = pixmap
        self.fit()

    def clear_image(self):
        self.original = None
        self.setText(self.PLACEHOLDER)

    def fit(self):
        if self.original is not None:
            size = self.contentsRect().size() - QSize(8, 8)
            self.setPixmap(self.original.scaled(size, Qt.KeepAspectRatio, Qt.SmoothTransformation))

    # Fixed size hints, otherwise the label grows the window to the photo's full size
    def sizeHint(self):
        return QSize(380, 380)

    def minimumSizeHint(self):
        return QSize(220, 220)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.fit()

    def mousePressEvent(self, event):
        if event.button() != Qt.LeftButton:
            return
        x, y = event.position().x(), event.position().y()
        if self.original is not None:
            # The photo is centered and scaled down, so undo both
            shown = self.pixmap()
            scale = self.original.width() / shown.width()
            x = (x - (self.width() - shown.width()) / 2) * scale
            y = (y - (self.height() - shown.height()) / 2) * scale
        self.clicked.emit(int(x), int(y))


class ImagePanel(QFrame):
    """One side of the window: the photo, its file name and any error."""

    changed = Signal()

    def __init__(self, title, matcher, camera_index=None):
        """Pass camera_index to also offer taking the photo with a camera."""
        super().__init__()
        self.title = title
        self.matcher = matcher
        self.camera_index = camera_index
        self.image = None
        self.faces = []  # every face in the photo, biggest first
        self.face = None  # the one that will be compared
        self.setObjectName("panel")
        self.setAcceptDrops(True)

        title_label = QLabel(title)
        title_label.setObjectName("panelTitle")
        self.view = ImageView()
        self.view.clicked.connect(self.photo_clicked)
        self.file_label = QLabel()
        self.file_label.setObjectName("fileName")
        self.error_label = QLabel()
        self.error_label.setObjectName("error")
        self.error_label.setWordWrap(True)
        select_button = QPushButton(f"Select {title}…")
        select_button.clicked.connect(self.choose_file)
        buttons = QHBoxLayout()
        buttons.addWidget(select_button, stretch=1)
        if camera_index is not None:
            camera_button = QPushButton("Take photo…")
            camera_button.clicked.connect(self.take_photo)
            buttons.addWidget(camera_button, stretch=1)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(14, 12, 14, 14)
        layout.setSpacing(8)
        layout.addWidget(title_label)
        layout.addWidget(self.view, stretch=1)
        layout.addWidget(self.file_label)
        layout.addWidget(self.error_label)
        layout.addLayout(buttons)

        self.clear()

    def photo_clicked(self, x, y):
        """Select the face that was clicked, or pick a new file if it wasn't on one."""
        if len(self.faces) > 1:
            # Smallest first, so a small face in front of a big one can still be reached
            for face in reversed(self.faces):
                left, top, w, h = face.box
                if left <= x < left + w and top <= y < top + h:
                    self.select_face(face)
                    return
        self.choose_file()

    def select_face(self, face):
        if face is not self.face:
            self.face = face
            self.changed.emit()

    def choose_file(self):
        path, _ = QFileDialog.getOpenFileName(self, f"Select {self.title}", "", IMAGE_FILTER)
        if path:
            self.load(path)

    def take_photo(self):
        dialog = CameraDialog(self.camera_index, self)
        if dialog.exec() and dialog.photo is not None:
            self.set_photo(dialog.photo, "Camera photo")

    def load(self, path):
        try:
            self.set_photo(load_image(path), Path(path).name)
        except FaceError as e:
            self.clear()
            self.file_label.setText(Path(path).name)
            self.error_label.setText(str(e))
            self.changed.emit()

    def set_photo(self, image, name):
        self.clear()
        self.file_label.setText(name)
        self.image = image
        self.view.set_image(to_pixmap(image))
        # Find the faces right away, so problems show up before Compare is pressed
        self.find_faces()
        self.changed.emit()

    def set_matcher(self, matcher):
        """Switch method. The faces have to be found again, the other method may not see them."""
        self.matcher = matcher
        if self.image is not None:
            self.find_faces()

    def find_faces(self):
        self.faces = []
        self.face = None
        self.error_label.setText("")
        try:
            self.faces = self.matcher.find_faces(self.image)
        except FaceError as e:
            self.error_label.setText(str(e))
            return
        self.face = self.faces[0]
        if len(self.faces) > 1:
            self.error_label.setText(f"{len(self.faces)} faces found. Click the one to compare.")

    def clear(self):
        self.image = None
        self.faces = []
        self.face = None
        self.view.clear_image()
        self.file_label.setText("No image selected")
        self.error_label.setText("")

    def show_face(self, color=None):
        """Redraw the photo. If a color is given, outline the face that was compared.

        With several faces they are always outlined, the selected one thicker.
        """
        if self.image is None:
            return
        pixmap = to_pixmap(self.image)
        if color is None and len(self.faces) > 1:
            color = BLUE

        if color and self.face is not None:
            # The preview is shown scaled down, so line width depends on the photo size
            h, w = self.image.shape[:2]
            width = max(3, round(max(w, h) / 120))

            painter = QPainter(pixmap)
            painter.setRenderHint(QPainter.Antialiasing)
            painter.setPen(QPen(QColor("white"), width / 2))
            for face in self.faces:
                if face is not self.face:
                    painter.drawRect(*face.box)
            painter.setPen(QPen(QColor(color), width))
            painter.drawRect(*self.face.box)
            painter.setPen(Qt.NoPen)
            painter.setBrush(QColor(color))
            for x, y in self.face.landmarks:
                painter.drawEllipse(QPoint(x, y), width, width)
            painter.end()

        self.view.set_image(pixmap)

    def dragEnterEvent(self, event):
        if event.mimeData().hasUrls():
            event.acceptProposedAction()

    def dropEvent(self, event):
        path = event.mimeData().urls()[0].toLocalFile()
        if path:
            self.load(path)
