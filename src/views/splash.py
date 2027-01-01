"""Écran de démarrage KAJIZMO (420 × 260) avec zoom, fondu et salutation."""

from datetime import datetime
from pathlib import Path

from PySide6.QtCore import QEasingCurve, QPropertyAnimation, Qt, QTimer
from PySide6.QtGui import QColor, QLinearGradient, QPainter, QPainterPath, QPen, QPixmap
from PySide6.QtWidgets import QApplication, QLabel, QProgressBar, QVBoxLayout, QWidget


def _salutation_selon_heure() -> str:
    heure = datetime.now().hour
    return "Bonjour !" if 5 <= heure < 18 else "Bonsoir !"


class KajizmoSplashScreen(QWidget):
    """Splash screen animé standardisé de la gamme KAJIZMO (durée minimale 1.8 s)."""

    def __init__(self, logo_path: Path, title: str, subtitle: str, min_duration_ms: int = 1800):
        super().__init__()
        self.setFixedSize(420, 260)
        self.setWindowFlags(
            Qt.WindowType.SplashScreen
            | Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)

        self._min_duration_ms = min_duration_ms
        self._logo_path = Path(logo_path) if logo_path else None
        self._base_pixmap = (
            QPixmap(str(self._logo_path))
            if self._logo_path and self._logo_path.is_file()
            else None
        )
        self._logo_size = 70
        self._target_logo_size = 88

        layout = QVBoxLayout(self)
        layout.setContentsMargins(28, 22, 28, 22)
        layout.setSpacing(6)

        self.logo_lbl = QLabel()
        self.logo_lbl.setFixedSize(self._target_logo_size, self._target_logo_size)
        self.logo_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.logo_lbl.setStyleSheet("background: transparent;")
        self._update_logo_pixmap(self._logo_size)
        layout.addWidget(self.logo_lbl, alignment=Qt.AlignmentFlag.AlignCenter)

        title_lbl = QLabel(title.upper())
        title_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title_lbl.setStyleSheet(
            "color: #FFFFFF; font-size: 19px; font-weight: 700; "
            "letter-spacing: 1.5px; background: transparent;"
        )
        layout.addWidget(title_lbl)

        subtitle_lbl = QLabel(subtitle)
        subtitle_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        subtitle_lbl.setStyleSheet(
            "color: #DCE7F2; font-size: 12px; background: transparent;"
        )
        layout.addWidget(subtitle_lbl)

        layout.addStretch()

        self.status_lbl = QLabel(_salutation_selon_heure())
        self.status_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.status_lbl.setStyleSheet(
            "color: #FFFFFF; font-size: 13px; font-weight: 600; background: transparent;"
        )
        layout.addWidget(self.status_lbl)

        self.progress = QProgressBar()
        self.progress.setRange(0, 100)
        self.progress.setValue(0)
        self.progress.setTextVisible(False)
        self.progress.setFixedHeight(6)
        self.progress.setStyleSheet(
            "QProgressBar { background-color: rgba(255,255,255,45); "
            "border: none; border-radius: 3px; }"
            "QProgressBar::chunk { background-color: #FFFFFF; border-radius: 3px; }"
        )
        layout.addWidget(self.progress)

        self._zoom_step = 0
        self._zoom_timer = QTimer(self)
        self._zoom_timer.setInterval(20)
        self._zoom_timer.timeout.connect(self._tick_zoom)

        self._fade_anim: QPropertyAnimation | None = None
        self._ready_callback = None
        self._prog_timer = QTimer(self)
        self._prog_timer.setInterval(30)
        self._prog_timer.timeout.connect(self._tick_progress)
        self._elapsed_ms = 0

    def _update_logo_pixmap(self, size: int):
        if self._base_pixmap and not self._base_pixmap.isNull():
            pix = self._base_pixmap.scaled(
                size, size,
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation,
            )
            self.logo_lbl.setPixmap(pix)

    def _tick_zoom(self):
        self._zoom_step += 1
        total_steps = 20  # ~400 ms
        t = min(1.0, self._zoom_step / total_steps)
        eased = 1.0 - (1.0 - t) ** 3
        size = int(70 + (self._target_logo_size - 70) * eased)
        self._update_logo_pixmap(size)
        if t >= 1.0:
            self._zoom_timer.stop()

    def _tick_progress(self):
        self._elapsed_ms += 30
        pct = min(100, int(100 * self._elapsed_ms / max(1, self._min_duration_ms)))
        self.progress.setValue(pct)
        if self._elapsed_ms >= self._min_duration_ms:
            self._prog_timer.stop()
            self._fade_out_and_finish()

    def _fade_out_and_finish(self):
        self._fade_anim = QPropertyAnimation(self, b"windowOpacity")
        self._fade_anim.setDuration(200)
        self._fade_anim.setStartValue(1.0)
        self._fade_anim.setEndValue(0.0)
        self._fade_anim.setEasingCurve(QEasingCurve.Type.OutCubic)
        self._fade_anim.finished.connect(self._on_fade_out_done)
        self._fade_anim.start()

    def _on_fade_out_done(self):
        self.close()
        if self._ready_callback:
            cb = self._ready_callback
            self._ready_callback = None
            cb()

    def start_intro(self, on_finished=None):
        """Lance le fondu d'entrée, le zoom logo et la durée minimale garantie."""
        self._ready_callback = on_finished
        self._elapsed_ms = 0
        self._zoom_step = 0
        self.setWindowOpacity(0.0)
        self.show()

        self._fade_anim = QPropertyAnimation(self, b"windowOpacity")
        self._fade_anim.setDuration(350)
        self._fade_anim.setStartValue(0.0)
        self._fade_anim.setEndValue(1.0)
        self._fade_anim.setEasingCurve(QEasingCurve.Type.OutCubic)
        self._fade_anim.start()

        self._zoom_timer.start()
        self._prog_timer.start()

    def paintEvent(self, event):  # noqa: N802
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        path = QPainterPath()
        path.addRoundedRect(self.rect().adjusted(1, 1, -1, -1), 16, 16)

        grad = QLinearGradient(0, 0, 0, self.height())
        grad.setColorAt(0.0, QColor("#0F2A4A"))
        grad.setColorAt(0.5, QColor("#17365D"))
        grad.setColorAt(1.0, QColor("#24508A"))
        painter.fillPath(path, grad)
        painter.setPen(QPen(QColor(255, 255, 255, 45), 1))
        painter.drawPath(path)
        painter.end()

    def set_step(self, percent: int, message: str = ""):
        if percent > self.progress.value():
            self.progress.setValue(max(0, min(100, percent)))
        if message:
            self.status_lbl.setText(message)
        QApplication.processEvents()
