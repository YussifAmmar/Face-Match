import sys

import cv2
from PySide6.QtWidgets import QApplication, QMessageBox

import config
from core.classic_matcher import ClassicMatcher
from core.face_matcher import FaceMatcher
from ui.main_window import MainWindow


def main():
    app = QApplication(sys.argv)

    # Create the matchers once here and hand them to the window,
    # so the window never needs to know where the models or settings come from.
    # Both have the same two methods, find_faces() and compare(), so the window can use either.
    try:
        matchers = {
            "Deep learning (YuNet + SFace)": FaceMatcher(
                config.DETECTOR_MODEL,
                config.RECOGNIZER_MODEL,
                config.MATCH_THRESHOLD,
                config.MATCH_MARGIN,
                config.MIN_FACE_CONFIDENCE,
            ),
            "Classic image processing (Haar + LBP)": ClassicMatcher(
                config.FACE_CASCADE,
                config.EYE_CASCADE,
                config.CLASSIC_MATCH_THRESHOLD,
                config.CLASSIC_MATCH_MARGIN,
            ),
        }
    except cv2.error as e:
        QMessageBox.critical(None, "Face Matching Mini Tool", f"Could not load the face models.\n\n{e}")
        return 1

    window = MainWindow(matchers, config.CAMERA_INDEX)
    window.show()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
