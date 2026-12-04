@echo off
chcp 65001 >nul 2>&1
cd /d "e:\Cours ENS EZE\GestionImmobiliere"

echo.
echo ================================================================
echo   SIG Cadastral Burundi v1.1
echo   http://127.0.0.1:5000
echo ================================================================
echo.

REM Verifier Python
python --version >nul 2>&1
if errorlevel 1 (
    echo ERREUR : Python introuvable.
    echo Installer Python 3.9+ et cocher "Add Python to PATH".
    pause
    exit /b 1
)

REM Installer dependances si necessaire
echo Verification des dependances...
pip install -q flask flask-babel flask-caching rdflib networkx matplotlib openpyxl 2>nul
echo OK

echo.
echo Demarrage du serveur...
echo Pour arreter : fermer cette fenetre ou Ctrl+C
echo.

REM Lancer Flask en arriere-plan et ouvrir le navigateur quand c'est pret
powershell -NoProfile -Command ^
  "Start-Process python -ArgumentList 'app.py' -WorkingDirectory '%CD%'; ^
   $url = 'http://127.0.0.1:5000'; ^
   Write-Host 'Attente du serveur...'; ^
   $ok = $false; ^
   for ($i = 0; $i -lt 30; $i++) { ^
     Start-Sleep 1; ^
     try { ^
       $r = Invoke-WebRequest $url -TimeoutSec 2 -UseBasicParsing -ErrorAction Stop; ^
       $ok = $true; break ^
     } catch {} ^
   }; ^
   if ($ok) { ^
     Write-Host 'Serveur pret ! Ouverture du navigateur...'; ^
     Start-Process $url ^
   } else { ^
     Write-Host 'Timeout : impossible de joindre le serveur.'; ^
     Write-Host 'Verifiez la fenetre Flask pour les erreurs.' ^
   }"

echo.
echo Navigateur ouvert. Cette fenetre peut etre fermee.
pause >nul
