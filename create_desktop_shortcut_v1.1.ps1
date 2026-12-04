# SIG Cadastral Burundi v1.1 - Desktop Shortcut Creator
# Script PowerShell pour creer/mettre a jour le raccourci du bureau

Write-Host "============================================================================" -ForegroundColor Cyan
Write-Host "SIG CADASTRAL BURUNDI v1.1 - CREATION RACCOURCI BUREAU" -ForegroundColor Green
Write-Host "============================================================================" -ForegroundColor Cyan
Write-Host ""

# Configuration
$projectPath   = "e:\Cours ENS EZE\GestionImmobiliere"
$launchScript  = Join-Path $projectPath "launch.ps1"
$desktopPath   = [Environment]::GetFolderPath("Desktop")
$shortcutPath  = Join-Path $desktopPath "SIG Cadastral Burundi.lnk"
$iconPath      = Join-Path $projectPath "web\static\icon.ico"

# Fallback icon
if (-not (Test-Path $iconPath)) {
    $iconPath = "C:\Windows\System32\imageres.dll,2"
}

Write-Host "Projet       : $projectPath" -ForegroundColor Yellow
Write-Host "Bureau       : $desktopPath" -ForegroundColor Yellow
Write-Host "Raccourci    : $shortcutPath" -ForegroundColor Yellow
Write-Host ""

# Verification du chemin
if (-not (Test-Path $projectPath)) {
    Write-Host "ERREUR: Le chemin du projet n'existe pas" -ForegroundColor Red
    exit 1
}

# Creation du script de lancement si n'existe pas
if (-not (Test-Path $launchScript)) {
    Write-Host "Creation du script launch.ps1..." -ForegroundColor Cyan
    
    $launchScriptContent = @'
# SIG Cadastral Burundi v1.1 - Launch Script
# Multi-langue + Exports + GNN Documentation

param([switch]$SkipDependencyCheck)

$projectPath = "e:\Cours ENS EZE\GestionImmobiliere"
Set-Location $projectPath

# Verifier Python
python --version | Out-Null
if ($LASTEXITCODE -ne 0) {
    Write-Host "ERREUR: Python n'est pas installe" -ForegroundColor Red
    Read-Host "Appuyez sur Entree"
    exit 1
}

Write-Host "============================================================================" -ForegroundColor Cyan
Write-Host "SIG CADASTRAL BURUNDI v1.1 - LANCEMENT" -ForegroundColor Green
Write-Host "============================================================================" -ForegroundColor Cyan
Write-Host ""

Write-Host "Nouvelles v1.1:" -ForegroundColor Green
Write-Host "  + Multi-langue (FR/RN/EN)" -ForegroundColor Green
Write-Host "  + Exports (PDF/Excel/GeoJSON/Shapefile/KML)" -ForegroundColor Green
Write-Host "  + GNN Documentation (35+ pages)" -ForegroundColor Green
Write-Host ""

# Verification des dependances
if (-not $SkipDependencyCheck) {
    Write-Host "Verification des dependances..." -ForegroundColor Cyan
    
    $dependencies = @("flask", "rdflib", "networkx", "flask_babel", "openpyxl", "pypdf", "fiona")
    $missing = @()
    
    foreach ($dep in $dependencies) {
        python -c "import $dep" 2>$null
        if ($LASTEXITCODE -ne 0) {
            $missing += $dep
        }
    }
    
    if ($missing.Count -gt 0) {
        Write-Host "Installation des dependances manquantes: $($missing -join ', ')" -ForegroundColor Yellow
        pip install -r requirements.txt
        if ($LASTEXITCODE -ne 0) {
            Write-Host "ERREUR: Installation echouee" -ForegroundColor Red
            Read-Host "Appuyez sur Entree"
            exit 1
        }
    }
    
    Write-Host "Dependances OK" -ForegroundColor Green
}

Write-Host ""
Write-Host "Demarrage de l'application..." -ForegroundColor Cyan
Write-Host "URL: http://127.0.0.1:5000" -ForegroundColor Green
Write-Host ""

python app.py

if ($LASTEXITCODE -ne 0) {
    Write-Host "ERREUR: Echec du demarrage" -ForegroundColor Red
    Read-Host "Appuyez sur Entree"
    exit 1
}
'@
    
    $launchScriptContent | Out-File -FilePath $launchScript -Encoding UTF8 -Force
    Write-Host "Script launch.ps1 cree" -ForegroundColor Green
}

# Creation du raccourci
Write-Host "Creation du raccourci..." -ForegroundColor Cyan

try {
    $WshShell = New-Object -ComObject WScript.Shell
    
    $shortcut = $WshShell.CreateShortcut($shortcutPath)
    $shortcut.TargetPath = "powershell.exe"
    $shortcut.Arguments = "-NoProfile -ExecutionPolicy Bypass -File `"$launchScript`""
    $shortcut.WorkingDirectory = $projectPath
    $shortcut.WindowStyle = 1
    $shortcut.IconLocation = $iconPath
    $shortcut.Description = "SIG Cadastral Burundi v1.1 - Gestion Fonciere et Cadastrale"
    
    $shortcut.Save()
    
    Write-Host "Raccourci cree avec succes!" -ForegroundColor Green
    Write-Host "Localisation: $shortcutPath" -ForegroundColor Green
    Write-Host ""
    
} catch {
    Write-Host "ERREUR: $_" -ForegroundColor Red
    exit 1
}

# Affichage du resume
Write-Host "============================================================================" -ForegroundColor Cyan
Write-Host "RACCOURCI v1.1 CONFIGURE" -ForegroundColor Green
Write-Host "============================================================================" -ForegroundColor Cyan
Write-Host ""

Write-Host "Nouvelles v1.1:" -ForegroundColor Green
Write-Host "  Multi-langue: FR/RN/EN" -ForegroundColor Green
Write-Host "  Exports: PDF, Excel, GeoJSON, Shapefile, KML" -ForegroundColor Green
Write-Host "  Documentation: 35+ pages" -ForegroundColor Green
Write-Host ""

Write-Host "Utilisation:" -ForegroundColor Cyan
Write-Host "  1. Allez sur le Bureau" -ForegroundColor Gray
Write-Host "  2. Double-cliquez 'SIG Cadastral Burundi.lnk'" -ForegroundColor Gray
Write-Host "  3. Attendez 10-15 secondes" -ForegroundColor Gray
Write-Host "  4. L'application s'ouvre a http://127.0.0.1:5000" -ForegroundColor Gray
Write-Host ""

Write-Host "============================================================================" -ForegroundColor Green
