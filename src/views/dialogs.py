"""Boîtes de dialogue standardisées KAJIZMO : À propos et Guide rapide."""

import html
import platform
import re
import sys
from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QLinearGradient, QPainter, QPixmap
from PySide6.QtWidgets import (
    QDialog, QFormLayout, QFrame, QHBoxLayout, QLabel,
    QMessageBox, QPushButton, QVBoxLayout, QWidget,
)


class _SmoothAboutHeader(QWidget):
    """En-tête dégradé vertical lisse de la boîte À propos (120 px)."""

    def __init__(self, logo_path: Path, titre: str, sous_titre: str, parent=None):
        super().__init__(parent)
        self.setFixedHeight(120)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(28, 16, 28, 22)
        layout.setSpacing(16)

        logo_lbl = QLabel()
        logo_lbl.setStyleSheet("background: transparent;")
        if logo_path and Path(logo_path).exists():
            pix = QPixmap(str(logo_path)).scaled(
                60, 60,
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation,
            )
            logo_lbl.setPixmap(pix)
        layout.addWidget(logo_lbl)

        text_col = QVBoxLayout()
        text_col.setSpacing(3)
        text_col.setAlignment(Qt.AlignmentFlag.AlignVCenter)

        title_lbl = QLabel(titre)
        title_lbl.setStyleSheet(
            "color: #FFFFFF; font-size: 19px; font-weight: 700; "
            "letter-spacing: 1px; background: transparent;"
        )
        text_col.addWidget(title_lbl)

        sub_lbl = QLabel(sous_titre)
        sub_lbl.setStyleSheet(
            "color: #DCE7F2; font-size: 12px; font-weight: 500; background: transparent;"
        )
        text_col.addWidget(sub_lbl)

        layout.addLayout(text_col, stretch=1)

    def paintEvent(self, event):  # noqa: N802
        painter = QPainter(self)
        grad = QLinearGradient(0, 0, 0, self.height())
        grad.setColorAt(0.00, QColor("#0F2A4A"))
        grad.setColorAt(0.38, QColor("#17365D"))
        grad.setColorAt(0.68, QColor("#4A74A5"))
        grad.setColorAt(0.88, QColor("#C4D4E4"))
        grad.setColorAt(1.00, QColor("#FFFFFF"))
        painter.fillRect(self.rect(), grad)
        painter.end()


class AboutDialog(QDialog):
    """Boîte de dialogue À propos (540 × 386), pilotée par config/app_config.json."""

    def __init__(self, app_config: dict, logo_path: Path, parent=None):
        super().__init__(parent)
        self.setWindowTitle(f"À propos — {app_config.get('app_name', 'KAJIZMO - Poutre')}")
        self.setFixedSize(540, 386)
        self.setModal(True)

        apropos = app_config.get("apropos", {})
        titre = apropos.get("titre", "KAJIZMO - POUTRE")
        sous_titre = apropos.get("sous_titre", "Dimensionnement BAEL 91 révisé 99")
        description = apropos.get("description", "")
        norme = apropos.get("norme", "BAEL 91 révisé 99")
        signature = apropos.get("signature", "© 2027 Riana Stellia")
        version = app_config.get("version", "1.0.0")

        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 18)
        root.setSpacing(12)

        root.addWidget(_SmoothAboutHeader(logo_path, titre, sous_titre, self))

        body = QVBoxLayout()
        body.setContentsMargins(32, 4, 32, 0)
        body.setSpacing(12)

        desc_lbl = QLabel(description)
        desc_lbl.setWordWrap(True)
        desc_lbl.setStyleSheet("color: #1B2A3A; font-size: 13px; background: transparent;")
        body.addWidget(desc_lbl)

        form = QFormLayout()
        form.setLabelAlignment(Qt.AlignmentFlag.AlignRight)
        form.setHorizontalSpacing(18)
        form.setVerticalSpacing(6)

        py_ver = f"{sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}"
        systeme = f"Windows {platform.release()} ({platform.machine()})" if sys.platform == "win32" else platform.platform()

        try:
            import PySide6
            qt_ver = PySide6.__version__
        except Exception:
            qt_ver = "PySide6"

        infos = [
            ("Version", version),
            ("Environnement", f"Python {py_ver} / PySide6 {qt_ver}"),
            ("Norme", norme),
        ]
        for label, value in infos:
            lbl = QLabel(label)
            lbl.setObjectName("MutedLabel")
            val = QLabel(value)
            val.setStyleSheet("color: #1B2A3A; font-size: 13px; font-weight: 500; background: transparent;")
            form.addRow(lbl, val)

        body.addLayout(form)
        body.addStretch()

        sep = QFrame()
        sep.setFixedSize(180, 1)
        sep.setStyleSheet("background-color: #C4D4E4; border: none;")
        sep_row = QHBoxLayout()
        sep_row.addStretch()
        sep_row.addWidget(sep)
        sep_row.addStretch()
        body.addLayout(sep_row)

        sig_lbl = QLabel(signature)
        sig_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        sig_lbl.setStyleSheet("color: #5E6B78; font-size: 11px; background: transparent;")
        body.addWidget(sig_lbl)

        btn_row = QHBoxLayout()
        btn_row.addStretch()
        btn_close = QPushButton("Fermer")
        btn_close.setObjectName("PrimaryButton")
        btn_close.clicked.connect(self.accept)
        btn_row.addWidget(btn_close)
        body.addLayout(btn_row)

        root.addLayout(body, stretch=1)


def _charger_guide_html(guide_path: Path) -> str:
    """Convertit docs/GUIDE_RAPIDE.md en HTML fidèle à KAJIZMO - Charge-Permanente."""
    if not guide_path or not Path(guide_path).is_file():
        return (
            '<div style="font-size: 13px; color: #1B2A3A;">'
            '<p style="color: #17365D; font-size: 15px; font-weight: 700;">Guide rapide</p>'
            '<p>Le fichier du guide est introuvable.</p>'
            '</div>'
        )
    texte = Path(guide_path).read_text(encoding="utf-8")
    blocs = []
    for bloc in texte.strip().split("\n\n"):
        lignes = bloc.strip().splitlines()
        if not lignes:
            continue
        if len(lignes) == 1 and lignes[0].startswith("# "):
            titre = html.escape(lignes[0][2:].strip())
            titre = re.sub(r"\b(Poutre)\b", r'<span style="color:#17365D; font-weight:700;">\1</span>', titre)
            blocs.append(
                f'<p style="color: #17365D; font-size: 15px; font-weight: 700; margin-top: 0;">{titre}</p>'
            )
            continue
        rendu_lignes = []
        for ligne in lignes:
            esc = html.escape(ligne.strip())
            esc = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", esc)
            esc = re.sub(r"\b(Poutre)\b", r'<span style="color:#17365D; font-weight:700;">\1</span>', esc)
            rendu_lignes.append(esc)
        blocs.append(f'<p>{"<br>".join(rendu_lignes)}</p>')
    return '<div style="font-size: 13px; color: #1B2A3A; line-height: 1.45;">' + "".join(blocs) + "</div>"


class QuickGuideDialog(QMessageBox):
    """Dialogue Guide rapide fidèle à KAJIZMO - Charge-Permanente (icône info + HTML + OK)."""

    def __init__(self, guide_path: Path, app_name: str = "KAJIZMO - Poutre", parent=None):
        super().__init__(parent)
        self.setWindowTitle("Guide rapide")
        self.setIcon(QMessageBox.Icon.Information)
        self.setTextFormat(Qt.TextFormat.RichText)
        self.setText(_charger_guide_html(guide_path))
        self.setStandardButtons(QMessageBox.StandardButton.Ok)
        self.setDefaultButton(QMessageBox.StandardButton.Ok)
