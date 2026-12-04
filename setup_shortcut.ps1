# ═══════════════════════════════════════════════════════
# Setup : Creer icone + raccourci desktop
# ═══════════════════════════════════════════════════════

$AppPath     = "e:\Cours ENS EZE\GestionImmobiliere"
$DesktopPath = [Environment]::GetFolderPath("Desktop")
$IconPath    = Join-Path $AppPath "icon.ico"
$ShortcutPath= Join-Path $DesktopPath "SIG Cadastral Burundi.lnk"
$LaunchBat   = Join-Path $AppPath "launch.bat"

Write-Host ""
Write-Host "Setup Raccourci Desktop" -ForegroundColor Cyan
Write-Host "SIG Cadastral Burundi" -ForegroundColor Cyan
Write-Host ""

# Etape 1 : Creer l'icone
Write-Host "1. Creation de l'icone..." -ForegroundColor Yellow
python (Join-Path $AppPath "create_icon.py")
if ($LASTEXITCODE -eq 0) {
  Write-Host "   OK : Icone creee" -ForegroundColor Green
} else {
  Write-Host "   INFO : Icone par defaut utilisee" -ForegroundColor Yellow
}
Write-Host ""

# Etape 2 : Creer le raccourci
Write-Host "2. Creation du raccourci desktop..." -ForegroundColor Yellow

$WshShell = New-Object -ComObject WScript.Shell
$Shortcut = $WshShell.CreateShortCut($ShortcutPath)

$Shortcut.TargetPath       = "C:\Windows\System32\cmd.exe"
$Shortcut.Arguments        = "/c `"$LaunchBat`""
$Shortcut.WorkingDirectory = $AppPath
$Shortcut.Description      = "SIG Cadastral Burundi - Gestion Fonciere et Cadastrale"
$Shortcut.WindowStyle      = 4

if (Test-Path $IconPath) {
  $Shortcut.IconLocation = $IconPath
} else {
  $Shortcut.IconLocation = "C:\Windows\System32\shell32.dll,2"
}

$Shortcut.Save()
Write-Host "   OK : Raccourci cree" -ForegroundColor Green
Write-Host ""

# Afficher info
Write-Host "SUCCES - Raccourci pret !" -ForegroundColor Green
Write-Host ""
Write-Host "Localisation : $DesktopPath" -ForegroundColor Cyan
Write-Host "Nom : SIG Cadastral Burundi.lnk" -ForegroundColor Cyan
Write-Host "Acces : http://127.0.0.1:5000" -ForegroundColor Cyan
Write-Host ""
Write-Host "Double-cliquez sur le raccourci pour lancer l'application." -ForegroundColor Green
Write-Host ""
