# SIG Cadastral Burundi v1.1 — Lanceur
# Lance Flask et ouvre le navigateur quand le serveur est pret

Set-Location "e:\Cours ENS EZE\GestionImmobiliere"

Write-Host ""
Write-Host "================================================================" -ForegroundColor Cyan
Write-Host "  SIG Cadastral Burundi v1.1" -ForegroundColor Green
Write-Host "  http://127.0.0.1:5000" -ForegroundColor Yellow
Write-Host "================================================================" -ForegroundColor Cyan
Write-Host ""

# Verifier Python
try {
    $v = & python --version 2>&1
    Write-Host "Python : $v" -ForegroundColor Green
} catch {
    Write-Host "ERREUR : Python introuvable." -ForegroundColor Red
    Write-Host "Installer Python 3.9+ et cocher 'Add Python to PATH'."
    Read-Host "Appuyez sur Entree"
    exit 1
}

# Lancer Flask dans une nouvelle fenetre
Write-Host "Demarrage du serveur Flask..." -ForegroundColor Cyan
$flask = Start-Process python -ArgumentList "app.py" `
    -WorkingDirectory "e:\Cours ENS EZE\GestionImmobiliere" `
    -PassThru -WindowStyle Normal

$url = "http://127.0.0.1:5000"

# Attendre que le port 5000 reponde (max 30 secondes)
Write-Host "Attente du serveur" -NoNewline -ForegroundColor Cyan
$ready = $false
for ($i = 0; $i -lt 30; $i++) {
    Start-Sleep 1
    Write-Host "." -NoNewline -ForegroundColor Cyan
    try {
        $tcp = New-Object System.Net.Sockets.TcpClient
        $tcp.Connect("127.0.0.1", 5000)
        $tcp.Close()
        $ready = $true
        break
    } catch {}
}
Write-Host ""

if ($ready) {
    Write-Host "Serveur pret ! Ouverture du navigateur..." -ForegroundColor Green
    Start-Process $url
    Write-Host ""
    Write-Host "Application disponible sur : $url" -ForegroundColor Yellow
    Write-Host "Pour arreter le serveur : fermer la fenetre Flask (Ctrl+C)" -ForegroundColor Gray
    Write-Host ""
    Write-Host "Cette fenetre peut etre fermee." -ForegroundColor Gray
} else {
    Write-Host "Timeout : le serveur n'a pas repondu en 30 secondes." -ForegroundColor Red
    Write-Host "Verifiez la fenetre Flask pour les erreurs."
    Read-Host "Appuyez sur Entree"
}
