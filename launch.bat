@echo off
REM SIG Cadastral Burundi v1.1 - Batch launcher
REM Alternative batch file for desktop shortcut

setlocal enabledelayedexpansion

REM Set encoding to UTF-8 on Windows
chcp 65001 >nul 2>&1

REM Change to project directory
cd /d "e:\Cours ENS EZE\GestionImmobiliere"

REM Check Python
python --version >nul 2>&1
if errorlevel 1 (
    echo ERREUR: Python n'est pas installe
    echo.
    echo Telechargez Python 3.9+ depuis https://www.python.org/downloads/
    echo N'oubliez pas de cocher "Add Python to PATH" lors de l'installation
    pause
    exit /b 1
)

echo.
echo ============================================================================
echo SIG CADASTRAL BURUNDI v1.1 - LANCEMENT
echo ============================================================================
echo.

echo Nouvelles v1.1:
echo   + Multi-langue (FR/RN/EN)
echo   + Exports (PDF/Excel/GeoJSON/Shapefile/KML)
echo   + GNN Documentation (35+ pages)
echo.

REM Check dependencies
echo Verification des dependances...
python -m pip install -q -r requirements.txt

if errorlevel 1 (
    echo ERREUR: Installation des dependances echouee
    pause
    exit /b 1
)

echo Dependances OK
echo.
echo Demarrage de l'application...
echo URL: http://127.0.0.1:5000
echo.

REM Launch Python app
python app.py

if errorlevel 1 (
    echo.
    echo ERREUR: L'application s'est fermee avec une erreur
    pause
    exit /b 1
)

exit /b 0
