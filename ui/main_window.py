from PySide6.QtCore import Qt
from PySide6.QtGui import QKeySequence, QShortcut
from PySide6.QtWidgets import QComboBox, QHBoxLayout, QLabel, QMainWindow, QPushButton, QVBoxLayout, QWidget

from ui.details_dialog import DetailsDialog
from ui.image_panel import ImagePanel
from ui.style import GRAY, GREEN, RED, STYLESHEET


class MainWindow(QMainWindow):
    def __init__(self, matchers, camera_index):
        """matchers: {name shown in the dropdown: matcher}. The first one is used at startup."""
        super().__init__()
        self.matchers = matchers
        self.matcher = next(iter(matchers.values()))
        self.result = None
        self.setWindowTitle("Face Matching Mini Tool")
        self.resize(940, 700)
        self.setMinimumSize(640, 540)
        self.setStyleSheet(STYLESHEET)

        title = QLabel("Face Matching Mini Tool")
        title.setObjectName("title")
        self.subtitle = QLabel()
        self.subtitle.setObjectName("subtitle")

        self.method_box = QComboBox()
        self.method_box.addItems(matchers.keys())
        self.method_box.currentTextChanged.connect(self.change_method)
        method_row = QHBoxLayout()
        method_row.addWidget(QLabel("Method:"))
        method_row.addWidget(self.method_box)
        method_row.addStretch()

        self.panel1 = ImagePanel("Face 1", self.matcher)
        self.panel2 = ImagePanel("Face 2", self.matcher, camera_index)
        self.panel1.changed.connect(self.update_state)
        self.panel2.changed.connect(self.update_state)
        panels = QHBoxLayout()
        panels.setSpacing(16)
        panels.addWidget(self.panel1)
        panels.addWidget(self.panel2)

        self.compare_button = QPushButton("Compare")
        self.compare_button.setObjectName("compare")
        self.compare_button.setCursor(Qt.PointingHandCursor)
        self.compare_button.clicked.connect(self.compare)
        reset_button = QPushButton("Reset")
        reset_button.clicked.connect(self.reset)
        buttons = QHBoxLayout()
        buttons.addStretch()
        buttons.addWidget(self.compare_button)
        buttons.addWidget(reset_button)
        buttons.addStretch()

        self.result_label = QLabel()
        self.result_label.setObjectName("result")
        self.result_label.setAlignment(Qt.AlignCenter)
        self.details_label = QLabel()
        self.details_label.setObjectName("details")
        self.details_label.setAlignment(Qt.AlignCenter)
        self.details_label.setWordWrap(True)
        # Small link-style button, only shown after a comparison
        self.details_button = QPushButton("Details ›")
        self.details_button.setObjectName("detailsLink")
        self.details_button.setCursor(Qt.PointingHandCursor)
        self.details_button.clicked.connect(self.show_details)
        policy = self.details_button.sizePolicy()
        policy.setRetainSizeWhenHidden(True)  # so the text next to it doesn't jump when it appears
        self.details_button.setSizePolicy(policy)
        details_row = QHBoxLayout()
        details_row.addWidget(self.details_label, stretch=1)
        details_row.addWidget(self.details_button)

        central = QWidget()
        central.setObjectName("central")
        layout = QVBoxLayout(central)
        layout.setContentsMargins(20, 16, 20, 16)
        layout.setSpacing(12)
        layout.addWidget(title)
        layout.addWidget(self.subtitle)
        layout.addLayout(method_row)
        layout.addLayout(panels, stretch=1)
        layout.addLayout(buttons)
        layout.addWidget(self.result_label)
        layout.addLayout(details_row)
        self.setCentralWidget(central)

        QShortcut(QKeySequence("Ctrl+1"), self).activated.connect(self.panel1.choose_file)
        QShortcut(QKeySequence("Ctrl+2"), self).activated.connect(self.panel2.choose_file)
        QShortcut(QKeySequence("Return"), self).activated.connect(self.compare)
        QShortcut(QKeySequence("Enter"), self).activated.connect(self.compare)

        self.update_subtitle()
        self.update_state()

    def change_method(self, name):
        self.matcher = self.matchers[name]
        self.panel1.set_matcher(self.matcher)
        self.panel2.set_matcher(self.matcher)
        self.update_subtitle()
        self.update_state()

    def update_subtitle(self):
        self.subtitle.setText(f"Match threshold: {self.matcher.threshold}")

    def ready(self):
        return self.panel1.face is not None and self.panel2.face is not None

    def update_state(self):
        # A photo changed, so the old result and face outlines no longer apply
        self.panel1.show_face()
        self.panel2.show_face()
        self.result = None
        self.details_button.hide()
        self.compare_button.setEnabled(self.ready())
        if self.ready():
            self.show_result("Ready", GRAY, "Press Compare (or Enter) to check the two faces.")
        else:
            self.show_result("—", GRAY, "Select Face 1 and Face 2 (click, drop, Ctrl+1 / Ctrl+2).")

    def reset(self):
        self.panel1.clear()
        self.panel2.clear()
        self.update_state()

    def compare(self):
        if not self.ready():
            return
        self.result = self.matcher.compare(self.panel1.face, self.panel2.face)
        if self.result.is_match:
            text, color = "✔  MATCH", GREEN
        else:
            text, color = "✖  NO MATCH", RED

        self.panel1.show_face(color)
        self.panel2.show_face(color)
        self.show_result(text, color, f"Similarity {self.result.score:.3f}  (match if ≥ {self.result.threshold})")
        self.details_button.show()

    def show_details(self):
        if self.result is not None:
            method = self.method_box.currentText()
            DetailsDialog(self.result, self.panel1.face, self.panel2.face, method, self).exec()

    def show_result(self, text, color, details):
        self.result_label.setText(text)
        self.result_label.setStyleSheet(f"color: {color}; border-color: {color};")
        self.details_label.setText(details)
