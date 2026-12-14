# Bonus en ligne (J4) : met l'API en ligne pendant la soutenance, via un tunnel Cloudflare (sans compte, sans carte).
# Nouveau (pas d'equivalent dans les TP). Pourquoi un tunnel et pas Render : docs/MISE_EN_LIGNE.md.
# Depuis api/ :
#   .\en_ligne.ps1            # conteneur public + tunnel ; affiche l'adresse https://....trycloudflare.com
#   .\en_ligne.ps1 -Arreter   # arrete le tunnel et le conteneur public
# Le conteneur public est a part de celui du poste (ventes-api, 8001) :
#   - cle PROPRE a la mise en ligne, lue dans api/.env.public (jamais dans Git) ; la cle du poste y est refusee ;
#   - HTTP sur 127.0.0.1:8003 seulement (TLS=0) : Cloudflare fournit le HTTPS public, et le port
#     n'est pas joignable depuis le reseau local, seulement par le tunnel.
# Limite : l'adresse change a chaque lancement, et le service vit tant que ce PC est allume et connecte.
param([switch]$Arreter)

$cloudflared = "${env:ProgramFiles(x86)}\cloudflared\cloudflared.exe"   # winget install Cloudflare.cloudflared
$journal = Join-Path $env:TEMP "ventes-tunnel.log"

function Arreter-Tunnel {
    Get-Process cloudflared -ErrorAction SilentlyContinue |
        Where-Object { (Get-CimInstance Win32_Process -Filter "ProcessId=$($_.Id)").CommandLine -like '*127.0.0.1:8003*' } |
        Stop-Process -Force
}

if ($Arreter) {
    Arreter-Tunnel
    docker rm -f ventes-api-public *> $null
    Write-Host "tunnel et conteneur public arretes"
    exit 0
}

if (-not (Test-Path .env.public)) {
    Write-Host "api/.env.public absent : le creer (API_KEY propre a la mise en ligne, voir docs/MISE_EN_LIGNE.md)"
    exit 1
}

# 1. Le conteneur public : l'image du champion exporte, sinon v18
$version = (Get-Content models/meta.json -Raw | ConvertFrom-Json).version
$image = "ventes-api:v$version"
docker image inspect $image *> $null
if (-not $?) { Write-Host "ATTENTION : $image absente, on sert ventes-api:v18"; $image = 'ventes-api:v18' }
docker rm -f ventes-api-public *> $null
docker run -d --name ventes-api-public --restart unless-stopped -p 127.0.0.1:8003:8003 `
    --env-file .env.public -e TLS=0 -e PORT=8003 $image | Out-Null
for ($i = 0; $i -lt 60; $i++) {
    try { Invoke-RestMethod http://127.0.0.1:8003/health -TimeoutSec 2 | Out-Null; break } catch { Start-Sleep 1 }
}
Write-Host "conteneur public pret : $image sur 127.0.0.1:8003"

# 2. Le tunnel : cloudflared ecrit ses messages (et l'adresse) sur la sortie d'erreur
Arreter-Tunnel
Remove-Item $journal -ErrorAction SilentlyContinue
Start-Process $cloudflared -ArgumentList "tunnel", "--no-autoupdate", "--url", "http://127.0.0.1:8003" `
    -RedirectStandardError $journal -WindowStyle Hidden
$url = $null
for ($i = 0; $i -lt 60 -and -not $url; $i++) {
    Start-Sleep 1
    if (Test-Path $journal) {
        $m = Select-String -Path $journal -Pattern 'https://[a-z0-9-]+\.trycloudflare\.com' | Select-Object -First 1
        if ($m) { $url = $m.Matches[0].Value }
    }
}
if (-not $url) { Write-Host "pas d'adresse apres 60 s : voir $journal"; exit 1 }

# 3. Le nom est neuf : le DNS met 1 a 2 min a le connaitre (essai du 2026-12-14 : 84 s)
Write-Host "adresse : $url ; attente de la propagation DNS..."
for ($i = 0; $i -lt 40; $i++) {
    try { $h = Invoke-RestMethod "$url/health" -TimeoutSec 10; break } catch { Start-Sleep 5 }
}
if (-not $h) { Write-Host "l'adresse ne repond pas encore : reessayer dans une minute ($url/health)"; exit 1 }
Write-Host "EN LIGNE : $url  (modele charge : $($h.modele_charge))"
Write-Host "  tableau de bord : $url/tableau-de-bord"
Write-Host "  documentation   : $url/docs"
Write-Host "  journal du tunnel : $journal"
Start-Process "$url/tableau-de-bord"
