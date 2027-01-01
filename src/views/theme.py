"""Charte graphique KAJIZMO — palette, fond Brume marine et feuille de style QSS."""

from pathlib import Path
from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QLinearGradient, QPainter
from PySide6.QtWidgets import QWidget

# Palette officielle KAJIZMO
NAVY = "#17365D"
NAVY_HOVER = "#24508A"
NAVY_PRESSED = "#0F2A4A"
NAVY_DISABLED = "#8FA2B7"
INK = "#1B2A3A"
MUTED = "#5E6B78"
TILE = "#DAE3EB"
TILE_BORDER = "#C4D1DE"
LINE = "#D3D9DF"
HOVER_FILL = "#E6ECF1"
VERMILLON = "#C9372C"
DANGER_HOVER = "#FDF2F2"
DANGER_PRESSED = "#FBE4E4"
FOND = "#E9EDF0"
BLANC = "#FFFFFF"
FOND_TABLE_ALT = "#F7F9FB"
DISABLED_TEXT = "#9EABB7"
SUCCESS = "#1E7A46"


class BrumeMarineCanvas(QWidget):
    """Canvas de fond continu avec dégradé vertical « Brume marine »."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, False)

    def paintEvent(self, event):  # noqa: N802
        painter = QPainter(self)
        grad = QLinearGradient(0, 0, 0, self.height())
        grad.setColorAt(0.00, QColor("#0F2A4A"))
        grad.setColorAt(0.24, QColor("#1E4474"))
        grad.setColorAt(0.55, QColor("#8FAAC6"))
        grad.setColorAt(0.84, QColor("#DCE4EC"))
        grad.setColorAt(1.00, QColor("#E9EDF0"))
        painter.fillRect(self.rect(), grad)
        painter.end()


def build_stylesheet(assets_dir: Path) -> str:
    """Construit la feuille de style QSS KAJIZMO avec injection des icônes SVG."""
    assets = Path(assets_dir)
    qss = """
    * {
        font-family: "Segoe UI", sans-serif;
        font-size: 13px;
        color: #1B2A3A;
    }

    QToolTip {
        background-color: #17365D;
        color: #FFFFFF;
        border: 1px solid #0F2A4A;
        border-radius: 4px;
        padding: 4px 8px;
        font-size: 12px;
    }

    /* En-tête transparent */
    QPushButton#HeaderMenu, QToolButton#HeaderMenu {
        background: transparent;
        color: #FFFFFF;
        border: none;
        border-radius: 6px;
        font-size: 13px;
        font-weight: 600;
        padding: 5px 12px;
        min-height: 26px;
    }
    QPushButton#HeaderMenu:hover, QToolButton#HeaderMenu:hover {
        background-color: rgba(255, 255, 255, 45);
    }
    QPushButton#HeaderMenu:pressed, QToolButton#HeaderMenu:pressed {
        background-color: rgba(15, 42, 74, 120);
    }

    QPushButton#MenuDots, QToolButton#MenuDots {
        background: transparent;
        color: #FFFFFF;
        border: none;
        border-radius: 6px;
        font-size: 20px;
        font-weight: 700;
        padding: 2px 10px;
        min-height: 30px;
    }
    QPushButton#MenuDots:hover, QToolButton#MenuDots:hover {
        background-color: rgba(255, 255, 255, 45);
    }
    QPushButton#MenuDots:pressed, QToolButton#MenuDots:pressed {
        background-color: rgba(15, 42, 74, 120);
    }
    QPushButton#MenuDots::menu-indicator, QToolButton#MenuDots::menu-indicator {
        image: none;
        width: 0px;
    }

    /* Conteneurs de page transparents (sans affecter les champs enfants) */
    QWidget#TransparentPage {
        background: transparent;
    }

    /* Cartes */
    QFrame#Card {
        background-color: rgba(255, 255, 255, 210);
        border: 1px solid rgba(196, 209, 222, 215);
        border-radius: 12px;
    }

    QFrame#FormulaPill {
        background-color: #F7F9FB;
        border: 1.5px solid #C4D1DE;
        border-radius: 10px;
    }
    QFrame#FormulaPill QLabel {
        border: none;
        background: transparent;
    }

    /* Textes */
    QLabel#SectionTitle {
        color: #17365D;
        font-size: 14px;
        font-weight: 700;
        background: transparent;
    }
    QLabel#ResultTitle {
        color: #17365D;
        font-size: 13px;
        font-weight: 700;
        letter-spacing: 0.8px;
        background: transparent;
    }
    QLabel#MutedLabel {
        color: #5E6B78;
        font-size: 12px;
        font-weight: 600;
        background: transparent;
    }
    QLabel#KpiValue {
        color: #17365D;
        font-size: 21px;
        font-weight: 700;
        background: transparent;
        border: none;
    }
    QLabel#ResultValue {
        color: #17365D;
        font-size: 16px;
        font-weight: 700;
        background: transparent;
    }
    QLabel#VerifLabel {
        color: #1B2A3A;
        font-size: 13px;
        font-weight: 600;
        background: transparent;
    }
    QLabel#StatusPillNeutral {
        background: transparent;
        color: #17365D;
        border: none;
        padding: 0px;
        font-size: 16px;
        font-weight: 700;
    }
    QLabel#StatusPillValid {
        background-color: #ECFDF5;
        color: #1E7A46;
        border: 1px solid #1E7A46;
        border-radius: 6px;
        padding: 0px 8px;
        font-size: 11px;
        font-weight: 700;
        letter-spacing: 0.5px;
    }
    QLabel#StatusPillInvalid {
        background-color: #FDF2F2;
        color: #C9372C;
        border: 1px solid #C9372C;
        border-radius: 6px;
        padding: 0px 8px;
        font-size: 11px;
        font-weight: 700;
        letter-spacing: 0.5px;
    }

    /* Champs de saisie */
    QLineEdit, QComboBox, QSpinBox, QDoubleSpinBox {
        background-color: #FFFFFF;
        color: #1B2A3A;
        border: 1.5px solid #D3D9DF;
        border-radius: 8px;
        padding: 3px 8px;
        min-height: 22px;
        selection-background-color: #DAE3EB;
        selection-color: #1B2A3A;
    }
    QLineEdit:hover, QComboBox:hover, QSpinBox:hover, QDoubleSpinBox:hover {
        border-color: #C4D1DE;
    }
    QLineEdit:focus, QComboBox:focus, QSpinBox:focus, QDoubleSpinBox:focus {
        border-color: #24508A;
    }
    QLineEdit:disabled, QComboBox:disabled, QSpinBox:disabled, QDoubleSpinBox:disabled {
        background-color: #E6ECF1;
        color: #5E6B78;
    }

    QComboBox {
        padding-right: 24px;
    }
    QComboBox::drop-down {
        width: 24px;
        subcontrol-origin: padding;
        subcontrol-position: top right;
        background: transparent;
        border: none;
    }
    QComboBox::down-arrow {
        image: url(__CHEVRON_DOWN__);
        width: 12px;
        height: 12px;
    }
    QComboBox::down-arrow:disabled {
        image: url(__CHEVRON_DOWN_DISABLED__);
    }

    QSpinBox, QDoubleSpinBox {
        padding-right: 22px;
    }
    QSpinBox::up-button, QDoubleSpinBox::up-button {
        subcontrol-origin: border;
        subcontrol-position: top right;
        width: 20px;
        background: transparent;
        border-left: 1px solid #E6ECF1;
        border-top-right-radius: 6px;
    }
    QSpinBox::down-button, QDoubleSpinBox::down-button {
        subcontrol-origin: border;
        subcontrol-position: bottom right;
        width: 20px;
        background: transparent;
        border-left: 1px solid #E6ECF1;
        border-bottom-right-radius: 6px;
    }
    QSpinBox::up-button:hover, QDoubleSpinBox::up-button:hover,
    QSpinBox::down-button:hover, QDoubleSpinBox::down-button:hover {
        background-color: #E6ECF1;
    }
    QSpinBox::up-arrow, QDoubleSpinBox::up-arrow {
        image: url(__CHEVRON_UP__);
        width: 9px;
        height: 9px;
    }
    QSpinBox::up-arrow:disabled, QDoubleSpinBox::up-arrow:disabled {
        image: url(__CHEVRON_UP_DISABLED__);
    }
    QSpinBox::down-arrow, QDoubleSpinBox::down-arrow {
        image: url(__CHEVRON_DOWN__);
        width: 9px;
        height: 9px;
    }
    QSpinBox::down-arrow:disabled, QDoubleSpinBox::down-arrow:disabled {
        image: url(__CHEVRON_DOWN_DISABLED__);
    }

    /* Cases à cocher */
    QCheckBox {
        spacing: 7px;
        background: transparent;
    }
    QCheckBox::indicator {
        width: 16px;
        height: 16px;
        border-radius: 4px;
        border: 1px solid #C4D1DE;
        background-color: #FFFFFF;
    }
    QCheckBox::indicator:hover {
        border-color: #24508A;
    }
    QCheckBox::indicator:checked {
        background-color: #17365D;
        border-color: #17365D;
        image: url(__CHECKMARK__);
    }
    QCheckBox::indicator:disabled {
        border-color: #D3D9DF;
        background-color: #E9EDF0;
    }

    /* Boutons */
    QPushButton {
        background-color: #FFFFFF;
        color: #1B2A3A;
        border: 1.5px solid #D3D9DF;
        border-radius: 8px;
        padding: 5px 14px;
        min-height: 22px;
        font-weight: 500;
    }
    QPushButton:hover {
        background-color: #E6ECF1;
    }
    QPushButton:pressed {
        background-color: #DAE3EB;
    }
    QPushButton:disabled {
        background-color: #E6ECF1;
        color: #9EABB7;
    }

    QPushButton#PrimaryButton {
        background-color: #17365D;
        color: #FFFFFF;
        border: none;
        border-radius: 10px;
        padding: 8px 20px;
        min-height: 26px;
        font-weight: 600;
        font-size: 13px;
    }
    QPushButton#PrimaryButton:hover {
        background-color: #24508A;
    }
    QPushButton#PrimaryButton:pressed {
        background-color: #0F2A4A;
    }
    QPushButton#PrimaryButton:disabled {
        background-color: #8FA2B7;
        color: #FFFFFF;
    }

    QPushButton#DangerButton {
        background-color: #FFFFFF;
        color: #C9372C;
        border: 1.5px solid #D3D9DF;
        border-radius: 6px;
        padding: 5px 14px;
        min-height: 22px;
        font-weight: 500;
    }
    QPushButton#DangerButton:hover {
        background-color: #FDF2F2;
        border-color: #C9372C;
    }
    QPushButton#DangerButton:pressed {
        background-color: #FBE4E4;
        border-color: #C9372C;
    }

    /* Menus déroulants */
    QMenu {
        background-color: #FFFFFF;
        border: 1px solid #D3D9DF;
        border-radius: 6px;
        padding: 4px;
    }
    QMenu::item {
        padding: 6px 18px;
        border-radius: 4px;
    }
    QMenu::item:selected {
        background-color: #DAE3EB;
        color: #17365D;
    }
    QMenu::right-arrow {
        image: url(__CHEVRON_RIGHT__);
        width: 11px;
        height: 11px;
        margin-right: 4px;
    }

    QDialog {
        background-color: #FFFFFF;
    }
    QTextBrowser {
        background-color: #FFFFFF;
        border: 1px solid #D3D9DF;
        border-radius: 6px;
        padding: 8px;
    }
    """

    replacements = {
        "__CHECKMARK__": (assets / "checkmark.svg").as_posix(),
        "__CHEVRON_DOWN__": (assets / "chevron_down.svg").as_posix(),
        "__CHEVRON_DOWN_DISABLED__": (assets / "chevron_down_disabled.svg").as_posix(),
        "__CHEVRON_UP__": (assets / "chevron_up.svg").as_posix(),
        "__CHEVRON_UP_DISABLED__": (assets / "chevron_up_disabled.svg").as_posix(),
        "__CHEVRON_RIGHT__": (assets / "chevron_right.svg").as_posix(),
    }
    for key, val in replacements.items():
        qss = qss.replace(key, val)
    return qss
