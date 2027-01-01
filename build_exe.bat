@echo off
cd /d "%~dp0"
pyinstaller --noconfirm --onefile --windowed ^
  --name "KAJIZMO - Poutre" ^
  --icon "assets\kajizmo_rsa.ico" ^
  --add-data "assets;assets" ^
  --add-data "config;config" ^
  --add-data "docs;docs" ^
  main.py
pause
