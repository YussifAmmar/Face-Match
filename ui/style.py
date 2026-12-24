GREEN = "#1e8e3e"
RED = "#d93025"
GRAY = "#5f6368"
AMBER = "#e37400"
BLUE = "#1a73e8"

STYLESHEET = """
QMainWindow, QWidget#central, QDialog { background: #f5f7fa; }
QLabel#title { font-size: 22px; font-weight: 600; color: #202124; }
QLabel#subtitle { font-size: 12px; color: #5f6368; }
QFrame#panel { background: white; border: 1px solid #dadce0; border-radius: 10px; }
QLabel#panelTitle { font-size: 15px; font-weight: 600; color: #202124; }
QLabel#imageView {
    background: #f1f3f4; border: 2px dashed #c4c7c5; border-radius: 8px;
    color: #80868b; font-size: 13px;
}
QLabel#fileName { color: #5f6368; font-size: 12px; }
QLabel#error { color: #d93025; font-size: 12px; }
QPushButton {
    padding: 7px 16px; border-radius: 6px; border: 1px solid #dadce0;
    background: white; color: #202124; font-size: 13px;
}
QPushButton:hover { background: #f1f3f4; }
QPushButton:disabled { color: #9aa0a6; background: #f1f3f4; }
QPushButton#compare {
    background: #1a73e8; color: white; border: none; font-size: 15px;
    font-weight: 600; padding: 10px 40px;
}
QPushButton#compare:hover { background: #1765cc; }
QPushButton#compare:disabled { background: #a8c7fa; color: white; }
QLabel#result {
    font-size: 26px; font-weight: 700; padding: 12px; border-radius: 10px;
    background: white; border: 1px solid #dadce0;
}
QLabel#details { color: #3c4043; font-size: 13px; }
QPushButton#detailsLink {
    border: none; background: transparent; color: #1a73e8; font-size: 12px; padding: 2px 6px;
}
QPushButton#detailsLink:hover { text-decoration: underline; }
QLabel#verdict { font-size: 24px; font-weight: 700; }
QLabel#cameraView { background: #202124; color: #e8eaed; border-radius: 8px; font-size: 14px; }
QComboBox {
    padding: 5px 10px; border: 1px solid #dadce0; border-radius: 6px;
    background: white; color: #202124; font-size: 13px; min-width: 280px;
}
"""
