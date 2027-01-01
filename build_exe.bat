@echo off
chcp 65001 > nul
setlocal
cd /d "%~dp0"

set "PYTHON=python"
if exist ".venv\Scripts\python.exe" set "PYTHON=.venv\Scripts\python.exe"

for /f "usebackq delims=" %%V in (`call "%PYTHON%" -c "import json; print(json.load(open('config/app_config.json', encoding='utf-8'))['version'])"`) do set "VERSION=%%V"
if not defined VERSION (
    echo ECHEC : impossible de lire la version dans config\app_config.json.
    exit /b 1
)

set "APP_NAME=KAJIZMO - Poutre"
set "EXE_NAME=KAJIZMO-Poutre"
set "OUT_DIR=build"
set "PKG_DIR=%OUT_DIR%\%APP_NAME%"
set "TMP_DIR=.build_tmp"
set "RAR_PATH=%OUT_DIR%\%APP_NAME% %VERSION%.rar"
set "ZIP_PATH=%OUT_DIR%\%APP_NAME% %VERSION%.zip"

echo === %APP_NAME% v%VERSION% ===
echo.
echo [1/3] Preparation des dossiers...
if exist "%OUT_DIR%" rmdir /s /q "%OUT_DIR%"
if exist "%TMP_DIR%" rmdir /s /q "%TMP_DIR%"
mkdir "%PKG_DIR%"
mkdir "%TMP_DIR%"

echo.
echo [2/3] Compilation de %EXE_NAME%.exe (standalone)...
"%PYTHON%" -m PyInstaller ^
    --noconfirm ^
    --clean ^
    --onefile ^
    --windowed ^
    --name "%EXE_NAME%" ^
    --distpath "%PKG_DIR%" ^
    --workpath "%TMP_DIR%\work" ^
    --specpath "%TMP_DIR%" ^
    --icon "%CD%\assets\kajizmo_rsa.ico" ^
    --add-data "%CD%\assets;assets" ^
    --add-data "%CD%\config\app_config.json;config" ^
    --add-data "%CD%\docs;docs" ^
    --hidden-import logging.handlers ^
    --hidden-import PySide6.QtGui ^
    --hidden-import PySide6.QtCore ^
    --hidden-import PySide6.QtWidgets ^
    main.py

if errorlevel 1 (
    echo ECHEC de la compilation de %EXE_NAME%.exe.
    if exist "%TMP_DIR%" rmdir /s /q "%TMP_DIR%"
    exit /b 1
)

echo.
echo [3/3] Assemblage du package et creation de l'archive...
robocopy "assets" "%PKG_DIR%\assets" /E /NFL /NDL /NJH /NJS /NC /NS > nul
robocopy "config" "%PKG_DIR%\config" /E /XF preferences.json /NFL /NDL /NJH /NJS /NC /NS > nul
robocopy "docs" "%PKG_DIR%\docs" /E /NFL /NDL /NJH /NJS /NC /NS > nul
if not exist "%PKG_DIR%\logs" mkdir "%PKG_DIR%\logs"

if exist "%TMP_DIR%" rmdir /s /q "%TMP_DIR%"

set "RAR_EXE="
if exist "C:\Program Files\WinRAR\Rar.exe" set "RAR_EXE=C:\Program Files\WinRAR\Rar.exe"
if not defined RAR_EXE if exist "C:\Program Files (x86)\WinRAR\Rar.exe" set "RAR_EXE=C:\Program Files (x86)\WinRAR\Rar.exe"

if defined RAR_EXE (
    pushd "%OUT_DIR%"
    "%RAR_EXE%" a -r -m5 "%APP_NAME% %VERSION%.rar" "%APP_NAME%"
    if errorlevel 1 (
        popd
        echo ECHEC de la creation de l'archive RAR.
        exit /b 1
    )
    popd
    set "ARCHIVE=%CD%\%RAR_PATH%"
) else (
    echo WinRAR introuvable : creation d'une archive ZIP a la place.
    powershell -NoProfile -ExecutionPolicy Bypass -Command "Import-Module Microsoft.PowerShell.Archive; Compress-Archive -Path '%PKG_DIR%' -DestinationPath '%ZIP_PATH%' -Force"
    if errorlevel 1 (
        echo ECHEC de la creation de l'archive ZIP.
        exit /b 1
    )
    set "ARCHIVE=%CD%\%ZIP_PATH%"
)

echo.
echo SUCCES !
echo   Version : %VERSION%
echo   Dossier : %CD%\%PKG_DIR%
echo   Archive : %ARCHIVE%
endlocal
