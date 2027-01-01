"""Point d'entrée principal de KAJIZMO - Poutre (BAEL 91 révisé 99)."""

import json
import logging
import sys
from pathlib import Path

from PySide6.QtCore import QLocale, QTimer
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QApplication, QMessageBox

from src.controllers.main_controller import MainController
from src.views.splash import KajizmoSplashScreen
from src.views.theme import build_stylesheet


def get_base_dir() -> Path:
    """Retourne la racine du projet (compatible développement et bundle PyInstaller)."""
    if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
        return Path(sys._MEIPASS)
    return Path(__file__).resolve().parent


def load_app_config(base_dir: Path) -> dict:
    """Charge config/app_config.json avec valeurs de secours."""
    cfg_path = base_dir / "config" / "app_config.json"
    if cfg_path.exists():
        try:
            return json.loads(cfg_path.read_text(encoding="utf-8"))
        except Exception:
            pass
    return {
        "app_name": "KAJIZMO - Poutre",
        "version": "1.0.0",
        "apropos": {
            "titre": "KAJIZMO - POUTRE",
            "sous_titre": "Dimensionnement d'une poutre selon BAEL 91 révisé 99",
            "description": (
                "Application de bureau pour le dimensionnement des poutres en béton armé "
                "(flexion, cisaillement, flèche) selon le règlement BAEL 91 révisé 99."
            ),
            "norme": "BAEL 91 révisé 99",
            "signature": "© 2027 Riana Stellia",
        },
        "guide_rapide": "docs/GUIDE_RAPIDE.md",
    }


def setup_logging(base_dir: Path) -> logging.Logger:
    """Configure la journalisation locale dans logs/application.log."""
    log_dir = base_dir / "logs"
    log_dir.mkdir(parents=True, exist_ok=True)
    log_file = log_dir / "application.log"

    if sys.platform == "win32":
        for stream_name in ("stdout", "stderr"):
            stream = getattr(sys, stream_name, None)
            if stream is not None and hasattr(stream, "reconfigure"):
                stream.reconfigure(encoding="utf-8")

    handlers: list[logging.Handler] = [logging.FileHandler(log_file, encoding="utf-8")]
    stream = getattr(sys, "stdout", None) or getattr(sys, "__stdout__", None)
    if stream is not None:
        handlers.append(logging.StreamHandler(stream))

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
        handlers=handlers,
        force=True,
    )
    return logging.getLogger(__name__)


def main() -> int:
    base_dir = get_base_dir()
    if str(base_dir / "src") not in sys.path:
        sys.path.insert(0, str(base_dir))

    QLocale.setDefault(QLocale(QLocale.Language.French, QLocale.Country.France))

    app = QApplication(sys.argv)
    app_config = load_app_config(base_dir)
    logger = setup_logging(base_dir)

    app_name = app_config.get("app_name", "KAJIZMO - Poutre")
    version = app_config.get("version", "1.0.0")
    app.setApplicationName(app_name)
    app.setApplicationVersion(version)

    assets_dir = base_dir / "assets"
    icon_path = assets_dir / "kajizmo_rsa.ico"
    logo_path = assets_dir / "kajizmo_rsa.png"
    if icon_path.exists():
        app.setWindowIcon(QIcon(str(icon_path)))

    app.setStyleSheet(build_stylesheet(assets_dir))

    splash = KajizmoSplashScreen(
        logo_path=logo_path,
        title=app_config.get("apropos", {}).get("titre", "KAJIZMO - POUTRE"),
        subtitle=app_config.get("apropos", {}).get("sous_titre", "Dimensionnement d'une poutre selon BAEL 91 révisé 99"),
        min_duration_ms=1800,
    )
    logger.info(f"Démarrage de {app_name} v{version}")
    try:
        controller = MainController(app_config=app_config, project_root=base_dir)
    except Exception as e:
        logger.error(f"Erreur d'initialisation : {e}", exc_info=True)
        splash.close()
        QMessageBox.critical(None, "Erreur d'initialisation", f"Impossible de démarrer l'application :\n{e}")
        return 1

    splash.start_intro(on_finished=controller.show)

    exit_code = app.exec()
    logger.info(f"Application fermée (code : {exit_code})")
    return exit_code


if __name__ == "__main__":
    sys.exit(main())
