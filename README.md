<div align="center">
  <h1>KAJIZMO - Poutre</h1>
  <img alt="Version" src="https://img.shields.io/badge/version-1.0.0-17365D?style=flat-square">
  <img alt="Norme" src="https://img.shields.io/badge/norme-BAEL%2091%20r%C3%A9v.%2099-24508A?style=flat-square">
  <img alt="Python" src="https://img.shields.io/badge/Python-3.10%2B-3776AB?style=flat-square&amp;logo=python&amp;logoColor=white">
  <img alt="PySide6" src="https://img.shields.io/badge/GUI-PySide6-41CD52?style=flat-square&amp;logo=qt&amp;logoColor=white">
  <img alt="Platform" src="https://img.shields.io/badge/Platform-Windows%2010%2F11%20x64-0078D4?style=flat-square&amp;logo=windows&amp;logoColor=white">
</div>

Application de bureau Python / PySide6 dédiée au **dimensionnement des poutres en béton armé** selon le règlement **BAEL 91 révisé 99**. Elle permet de saisir la géométrie et les sollicitations (ou les charges), de calculer le ferraillage en flexion, le cisaillement et la flèche, puis d’exporter une note de calcul. L’exécution est 100 % locale sous Windows 10/11 x64.

## Fonctionnalités

- **Saisie** : géométrie (b, h, L, enrobage), charges (G, Q) ou sollicitations directes (Mu, V, Mser), paramètres matériaux (fc28, fe, fissuration).
- **Calcul** : ferraillage longitudinal (ELU), armatures transversales (cisaillement) et vérification de la flèche (ELS) selon BAEL 91 révisé 99.
- **Visualisation** : schémas de section et de coupe longitudinale avec répartition des armatures.
- **Export** : note de calcul au format **CSV** ou **TXT**.

## Release

- **Dernière version** : [KAJIZMO - Poutre 1.0.0 (.rar)](https://github.com/vlax-rsr/kajizmo-Poutre/releases/latest)
- Pour générer l’exécutable standalone et l’archive de release, exécutez `build_exe.bat`.

## Démarrage

Depuis la racine du projet, avec Python 3.10 ou supérieur :

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe main.py
```

Sous Windows, vous pouvez également lancer l’application via `lancer.bat`.

## Unités et exports

- Unités de force sélectionnables depuis **`⋮ → Unités`** : **`kN`** *(par défaut)*, **`daN`**, **`tf`**, **`kgf`**.
- L’export produit une note de calcul en **CSV** (séparateur point-virgule) ou en **texte brut (.txt)**.
- La configuration applicative est lue depuis `config/app_config.json` ; les préférences utilisateur sont enregistrées dans `config/preferences.json`.

## Documentation

Consultez le [Guide rapide](docs/GUIDE_RAPIDE.md) (également accessible dans l’application via `⋮ → Guide rapide`).

## Auteur

© 2027 **Riana Stellia**
