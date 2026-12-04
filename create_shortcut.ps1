# ═══════════════════════════════════════════════════════
# Création du raccourci desktop
# ═══════════════════════════════════════════════════════

$DesktopPath = [Environment]::GetFolderPath("Desktop")
$AppPath     = "e:\Cours ENS EZE\GestionImmobiliere"
$LaunchBat   = Join-Path $AppPath "launch.bat"
$LaunchPs1   = Join-Path $AppPath "launch.ps1"
$ShortcutPath= Join-Path $DesktopPath "SIG Cadastral Burundi.lnk"
$IconPath    = Join-Path $AppPath "icon.ico"

# Créer l'objet shortcut
$WshShell = New-Object -ComObject WScript.Shell
$Shortcut = $WshShell.CreateShortCut($ShortcutPath)

# Propriétés du raccourci
# Option 1 : Lancer directement le BAT
$Shortcut.TargetPath       = "C:\Windows\System32\cmd.exe"
$Shortcut.Arguments        = "/c `"$LaunchBat`""
$Shortcut.WorkingDirectory = $AppPath
$Shortcut.Description      = "SIG Cadastral Burundi - Gestion Foncière et Cadastrale (LADM ISO 19152)"
$Shortcut.WindowStyle      = 4  # Fenêtre maximisée

# Essayer de définir une icône (si elle existe)
if (Test-Path $IconPath) {
  $Shortcut.IconLocation = $IconPath
} else {
  # Icône par défaut Windows
  $Shortcut.IconLocation = "C:\Windows\System32\shell32.dll,2"
}

# Sauvegarder le raccourci
$Shortcut.Save()

Write-Host "✓ Raccourci créé sur le desktop !" -ForegroundColor Green
Write-Host "  📍 Chemin : $ShortcutPath" -ForegroundColor Cyan
Write-Host "`nVous pouvez maintenant double-cliquer sur le raccourci pour lancer l'application." -ForegroundColor Green
