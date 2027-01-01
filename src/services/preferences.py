"""Gestion des unités de force et des préférences utilisateur (config/preferences.json)."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class UniteForce:
    symbole: str
    label: str
    facteur: float   # 1 kN = facteur * unité (ex. 1 kN = 100 daN = 100 kgf = 0.1 tf)
    decimales: int


UNITES_PAR_DEFAUT: dict[str, UniteForce] = {
    "kN": UniteForce("kN", "Kilonewton (kN)", 1.0, 2),
    "daN": UniteForce("daN", "Décanewton (daN)", 100.0, 2),
    "tf": UniteForce("tf", "Tonne-force (tf)", 0.1, 3),
    "kgf": UniteForce("kgf", "Kilogramme-force (kgf)", 100.0, 2),
}


def chemin_preferences(base_dir: Path) -> Path:
    return base_dir / "config" / "preferences.json"


def unites_depuis_config(config: dict | None = None) -> dict[str, UniteForce]:
    """Construit le dictionnaire des unités de force à partir d'app_config.json."""
    if not config or not isinstance(config.get("unites_disponibles"), dict):
        return dict(UNITES_PAR_DEFAUT)
    unites: dict[str, UniteForce] = {}
    for symbole, info in config["unites_disponibles"].items():
        if not isinstance(info, dict):
            continue
        try:
            unites[str(symbole)] = UniteForce(
                symbole=str(symbole),
                label=str(info["label"]),
                facteur=float(info["facteur"]),
                decimales=int(info["decimales"]),
            )
        except (KeyError, TypeError, ValueError):
            continue
    return unites or dict(UNITES_PAR_DEFAUT)


def charger_preferences(base_dir: Path, config: dict | None = None) -> dict:
    """Charge config/preferences.json avec repli sur l'unité par défaut."""
    unites = unites_depuis_config(config)
    defaut = (config or {}).get("unite_par_defaut", "kN")
    if defaut not in unites:
        defaut = next(iter(unites))

    prefs = {"unite_force": defaut}
    chemin = chemin_preferences(base_dir)
    if not chemin.is_file():
        return prefs
    try:
        donnees = json.loads(chemin.read_text(encoding="utf-8"))
        if isinstance(donnees, dict) and donnees.get("unite_force") in unites:
            prefs["unite_force"] = donnees["unite_force"]
    except (OSError, json.JSONDecodeError):
        pass
    return prefs


def sauvegarder_preferences(base_dir: Path, prefs: dict) -> None:
    """Enregistre les préférences utilisateur dans config/preferences.json."""
    chemin = chemin_preferences(base_dir)
    chemin.parent.mkdir(parents=True, exist_ok=True)
    chemin.write_text(
        json.dumps({"unite_force": prefs.get("unite_force", "kN")}, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )


def obtenir_unite(symbole: str, unites: dict[str, UniteForce] | None = None) -> UniteForce:
    table = unites or UNITES_PAR_DEFAUT
    return table.get(symbole, next(iter(table.values())))
