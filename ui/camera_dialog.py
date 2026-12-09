import sys

import cv2
from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import QDialog, QHBoxLayout, QLabel, QPushButton, QVBoxLayout

from ui.qt_image import to_pixmap


class CameraDialog(QDialog):
    """Live camera preview. Take photo keeps the current frame in self.photo."""

    def __init__(self, camera_index, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Is this you?")
        self.camera_index = camera_index
        self.camera = None
        self.frame = None
        self.photo = None

        self.view = QLabel("Starting the camera…")
        self.view.setObjectName("cameraView")
        self.view.setAlignment(Qt.AlignCenter)
        self.view.setMinimumSize(640, 480)
        hint = QLabel("Look straight at the camera, then press Take photo.")
        hint.setObjectName("subtitle")

        self.take_button = QPushButton("Take photo")
        self.take_button.setObjectName("compare")
        self.take_button.setEnabled(False)
        self.take_button.setDefault(True)
        self.take_button.clicked.connect(self.take_photo)
        cancel_button = QPushButton("Cancel")
        cancel_button.clicked.connect(self.reject)
        buttons = QHBoxLayout()
        buttons.addStretch()
        buttons.addWidget(self.take_button)
        buttons.addWidget(cancel_button)
        buttons.addStretch()

        layout = QVBoxLayout(self)
        layout.addWidget(self.view, stretch=1)
        layout.addWidget(hint, alignment=Qt.AlignCenter)
        layout.addLayout(buttons)

        self.timer = QTimer(self)
        self.timer.timeout.connect(self.next_frame)
        # Opening a camera can take a second, so let the window appear first
        QTimer.singleShot(100, self.start_camera)

    def start_camera(self):
        # On Windows, DirectShow opens the webcam much faster than the default backend
        backend = cv2.CAP_DSHOW if sys.platform == "win32" else cv2.CAP_ANY
        self.camera = cv2.VideoCapture(self.camera_index, backend)
        if not self.camera.isOpened():
            self.view.setText("No camera found, or another app is using it.")
            return
        self.timer.start(30)

    def next_frame(self):
        ok, frame = self.camera.read()
        if not ok:
            self.timer.stop()
            self.take_button.setEnabled(False)
            self.view.setText("Lost the camera picture. Close this window and try again.")
            return
        # Mirror it, so it behaves like a mirror when you move
        self.frame = cv2.flip(frame, 1)
        pixmap = to_pixmap(self.frame).scaled(self.view.size(), Qt.KeepAspectRatio, Qt.SmoothTransformation)
        self.view.setPixmap(pixmap)
        self.take_button.setEnabled(True)

    def take_photo(self):
        self.photo = self.frame.copy()
        self.accept()

    def done(self, result):
        # Runs for Take photo, Cancel, Esc and the close button, so the camera always gets turned off
        self.timer.stop()
        if self.camera is not None:
            self.camera.release()
        super().done(result)
