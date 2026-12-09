"""Modern dark-mode QSS stylesheet and color palette for open-kb884l."""

DARK_QSS = """
QMainWindow, QWidget {
    background-color: #12141a;
    color: #e6e8ef;
    font-family: "Segoe UI", "Inter", sans-serif;
    font-size: 13px;
}

QLabel, QCheckBox {
    background-color: transparent;
}

QFrame#Card {
    background-color: #1b1e28;
    border: 1px solid #272b38;
    border-radius: 12px;
}

QFrame#Sidebar {
    background-color: #161821;
    border-right: 1px solid #252936;
}

QFrame#HeaderBar {
    background-color: #161821;
    border-bottom: 1px solid #252936;
}

QPushButton#NavBtn {
    background-color: transparent;
    color: #9ba1b4;
    border: none;
    border-radius: 8px;
    padding: 10px 14px;
    text-align: left;
    font-weight: 600;
}

QPushButton#NavBtn:hover {
    background-color: #212534;
    color: #ffffff;
}

QPushButton#NavBtn:checked {
    background-color: #25293d;
    color: #00cec9;
    border-left: 3px solid #00cec9;
}

QPushButton {
    background-color: #252a38;
    color: #e6e8ef;
    border: 1px solid #32384b;
    border-radius: 9px;
    padding: 8px 16px;
    min-height: 18px;
    margin: 2px;
    font-weight: 600;
}

QPushButton:hover {
    background-color: #2e3446;
    border-color: #4b5470;
}

QPushButton:checked {
    background-color: #6c5ce7;
    color: #ffffff;
    border-color: #7d6ff0;
}

QPushButton:pressed {
    background-color: #1e222e;
}

QPushButton:disabled {
    background-color: #1a1d27;
    color: #5d6479;
    border-color: #252936;
}

QPushButton#PrimaryBtn {
    background-color: #6c5ce7;
    color: #ffffff;
    border: none;
}

QPushButton#PrimaryBtn:hover {
    background-color: #7d6ff0;
}

QPushButton#AccentBtn {
    background-color: #00b894;
    color: #0d1117;
    border: none;
}

QPushButton#AccentBtn:hover {
    background-color: #00cec9;
}

QPushButton#DangerBtn {
    background-color: #d63031;
    color: #ffffff;
    border: none;
}

QPushButton#DangerBtn:hover {
    background-color: #e14849;
}

QComboBox, QSpinBox, QLineEdit {
    background-color: #141720;
    color: #e6e8ef;
    border: 1px solid #2e3345;
    border-radius: 8px;
    padding: 7px 10px;
    min-height: 18px;
}

QComboBox:hover, QSpinBox:hover, QLineEdit:hover {
    border-color: #6c5ce7;
}

QComboBox::drop-down {
    border: none;
    width: 24px;
}

QListWidget, QTableWidget, QTextEdit {
    background-color: #141720;
    color: #e6e8ef;
    border: 1px solid #272b38;
    border-radius: 8px;
    padding: 4px;
}

QListWidget::item {
    padding: 6px 10px;
    border-radius: 6px;
}

QListWidget::item:selected {
    background-color: #6c5ce7;
    color: #ffffff;
}

QSlider::groove:horizontal {
    height: 6px;
    background: #272b38;
    border-radius: 3px;
}

QSlider::sub-page:horizontal {
    background: #00cec9;
    border-radius: 3px;
}

QSlider::handle:horizontal {
    background: #ffffff;
    border: 2px solid #00cec9;
    width: 14px;
    height: 14px;
    margin: -5px 0;
    border-radius: 8px;
}

QProgressBar {
    background-color: #141720;
    border: 1px solid #272b38;
    border-radius: 7px;
    text-align: center;
    color: #ffffff;
    height: 18px;
}

QProgressBar::chunk {
    background-color: #00cec9;
    border-radius: 6px;
}

QCheckBox {
    spacing: 8px;
}

QCheckBox::indicator {
    width: 16px;
    height: 16px;
    border-radius: 4px;
    border: 1px solid #3e455c;
    background: #141720;
}

QCheckBox::indicator:checked {
    background: #00cec9;
    border-color: #00cec9;
}

QLabel#SectionTitle {
    font-size: 16px;
    font-weight: 700;
    color: #ffffff;
}

QLabel#MutedText {
    color: #8b92a7;
    font-size: 12px;
}
"""
