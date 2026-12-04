# ===================================================
# Mise a jour du raccourci desktop
# Version : 1.1 avec GNN & Sidebar Collapsible
# ===================================================

$DesktopPath = [Environment]::GetFolderPath("Desktop")
$AppPath     = "e:\Cours ENS EZE\GestionImmobiliere"
$IconPath    = Join-Path $AppPath "icon.ico"
$ShortcutPath= Join-Path $DesktopPath "SIG Cadastral Burundi.lnk"
$LaunchBat   = Join-Path $AppPath "launch.bat"

Write-Host ""
Write-Host "====================================================" -ForegroundColor Cyan
Write-Host "  Mise a jour Raccourci Desktop" -ForegroundColor Cyan
Write-Host "  SIG Cadastral Burundi v1.1" -ForegroundColor Cyan
Write-Host "  + GNN Analysis" -ForegroundColor Green
Write-Host "  + Sidebar Collapsible" -ForegroundColor Green
Write-Host "  + Normes W3C/ISO" -ForegroundColor Green
Write-Host "====================================================" -ForegroundColor Cyan
Write-Host ""

# Verifier si le raccourci existe
if (Test-Path $ShortcutPath) {
  Write-Host "1. Suppression de l'ancien raccourci..." -ForegroundColor Yellow
  Remove-Item $ShortcutPath -Force
  Write-Host "   OK : Ancien raccourci supprime" -ForegroundColor Green
} else {
  Write-Host "1. Aucun raccourci existant" -ForegroundColor Gray
}

Write-Host ""
Write-Host "2. Creation du nouveau raccourci..." -ForegroundColor Yellow

# Creer le nouveau raccourci
$WshShell = New-Object -ComObject WScript.Shell
$Shortcut = $WshShell.CreateShortCut($ShortcutPath)

$Shortcut.TargetPath       = "C:\Windows\System32\cmd.exe"
$Shortcut.Arguments        = "/c `"$LaunchBat`""
$Shortcut.WorkingDirectory = $AppPath
$Shortcut.Description      = "SIG Cadastral Burundi v1.1 - Gestion Fonciere et Cadastrale (LADM - GeoSPARQL - PROV-O - SHACL - GNN)"
$Shortcut.WindowStyle      = 4  # Maximisee

# Icone
if (Test-Path $IconPath) {
  $Shortcut.IconLocation = $IconPath
  Write-Host "   OK : Icone personnalisee" -ForegroundColor Green
} else {
  $Shortcut.IconLocation = "C:\Windows\System32\shell32.dll,2"
  Write-Host "   OK : Icone par defaut" -ForegroundColor Gray
}

# Sauvegarder
$Shortcut.Save()
Write-Host "   OK : Raccourci cree" -ForegroundColor Green

Write-Host ""
Write-Host "====================================================" -ForegroundColor Green
Write-Host "MISE A JOUR REUSSIE" -ForegroundColor Green
Write-Host "====================================================" -ForegroundColor Green
Write-Host ""

$link = Get-Item $ShortcutPath
Write-Host "Localisation : $DesktopPath" -ForegroundColor Cyan
Write-Host "Nom du fichier : $($link.Name)" -ForegroundColor Cyan
Write-Host "Mise a jour : $($link.LastWriteTime)" -ForegroundColor Cyan
Write-Host ""

Write-Host "Nouvelles fonctionnalites :" -ForegroundColor Yellow
Write-Host "   OK GNN Analysis - Detection fraudes + anomalies" -ForegroundColor Green
Write-Host "   OK Sidebar Collapsible - Icones + tooltips" -ForegroundColor Green
Write-Host "   OK Polices reduites - Design professionnel" -ForegroundColor Green
Write-Host "   OK Conformite W3C + ISO 19152 + GeoSPARQL" -ForegroundColor Green
Write-Host ""

Write-Host "Pret a l'emploi !" -ForegroundColor Cyan
Write-Host ""
