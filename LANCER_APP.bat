@echo off
REM ═══════════════════════════════════════════════════════════
REM SIG Cadastral Burundi - Lanceur simple
REM Double-cliquez sur ce fichier pour lancer l'application
REM ═══════════════════════════════════════════════════════════

setlocal enabledelayedexpansion
chcp 65001 >nul
set PYTHONIOENCODING=utf-8

cd /d "%~dp0"

REM Vérifier Python
python --version >nul 2>&1
if errorlevel 1 (
  echo.
  echo ============================================================
  echo  ERREUR : Python n'est pas trouve
  echo ============================================================
  echo.
  echo Solution :
  echo   1. Installez Python 3.8+ depuis https://www.python.org
  echo   2. Cochez "Add Python to PATH" lors de l'installation
  echo   3. Relancez ce fichier
  echo.
  pause
  exit /b 1
)

REM Installer les dépendances si nécessaire
python -c "import flask; import rdflib; import shapely" >nul 2>&1
if errorlevel 1 (
  echo.
  echo Installation des dépendances...
  pip install -q -r requirements.txt
  if errorlevel 1 (
    echo Erreur lors de l'installation
    pause
    exit /b 1
  )
)

REM Démarrer l'app
cls
echo.
echo ============================================================
echo  SIG CADASTRAL BURUNDI
echo  LADM ISO 19152 • GeoSPARQL • PROV-O • SHACL
echo ============================================================
echo.
echo Demarrage du serveur...
echo.
echo Acces : http://127.0.0.1:5000
echo Dashboard : http://127.0.0.1:5000/dashboard
echo.
echo Pour arreter : appuyez sur Ctrl+C
echo.

timeout /t 2 /nobreak >nul
start http://127.0.0.1:5000/dashboard

python app.py
