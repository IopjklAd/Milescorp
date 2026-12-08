<#
.SYNOPSI
État du serveur MILES_API.

.DESCRIPTION
Vérifie l'état du serveur API MILES en cours d'exécution.
Teste la connectivité et affiche l'état du processus.

.PARAMETRE -PID
Identifiant du processus à vérifier (optionnel, si omis, cherche le processus Python).

.EXEMPLE
> .\status_api.ps1
# Vérifie l'état de l'API en cours

> .\status_api.ps1 -PID 5678
# Vérifie le PID spécifique
#>
#>

param(
    [int]$PID = 0
)

# Chercher le processus si PID non fourni
if ($PID -eq 0) {
    $processes = Get-Process -Name python -ErrorAction SilentlyContinue
    if ($processes.Count -eq 0) {
        Write-Host "Aucun processus Python en cours." -ForegroundColor Yellow
        return
    }
    elseif ($processes.Count -eq 1) {
        $PID = $processes[0].Id
    }
    else {
        Write-Host "Plusieurs processus Python en cours :" -ForegroundColor Yellow
        foreach ($p in $processes) {
            Write-Host "  PID $($p.Id)" -ForegroundColor White
        }
        return
    }
}

try {
    $process = Get-Process -Id $PID -ErrorAction Stop
    
    Write-Host "=== État du serveur MILES_API ===" -ForegroundColor Cyan
    Write-Host "PID: $PID" -ForegroundColor White
    Write-Heure de démarrage: $($process.StartTime -Format 'yyyy-MM-dd HH:mm:ss')" -ForegroundColor White
    
    # Vérifier la connectivité de l'API
    $apiResult = curl -s -o /dev/null -w "%{http_code}" http://127.0.0.1:8000/api/v1/health 2>$null
    
    if ($apiResult -eq 200) {
        Write-Host "API accessible: OUI (HTTP 200)" -ForegroundColor Green
    }
    else {
        Write-Host "API accessible: NON (HTTP $apiResult)" -ForegroundColor Red
    }
    
    # Afficher les journaux récents
    $ScriptDir = Join-Path -Path $PSScriptRoot -ChildPath "MILES_API"
    $LogDir = Join-Path -Path $ScriptDir -ChildPath "logs"
    
    $StdoutPath = Join-Path -Path $LogDir -ChildPath "api_stdout.log"
    $StderrPath = Join-Path -Path $ScriptDir -ChildPath "api_stderr.log"
    
    Write-Host ""
    Write-Host "--- Journaux stdout (dernières lignes) ---" -ForegroundColor White
    if (Test-Path $StdoutPath) {
        $stdoutLines = Get-Content $StdoutPath
        $stdoutLines | Select-Object -Last 5 | ForEach-Object { Write-Host "$_" -ForegroundColor Gray }
    }
    else {
        Write-Host "Fichier de stdout introuvable" -ForegroundColor Yellow
    }
    
    Write-Host ""
    Write-Host "--- Journaux stderr (dernières lignes) ---" -ForegroundColor White
    if (Test-Path $StderrPath) {
        $stderrLines = Get-Content $StderrPath
        $stderrLines | Select-Object -Last 5 | ForEach-Object { Write-Host "$_" -ForegroundColor Gray }
    }
    else {
        Write-Host "Fichier de stderr introuvable" -ForegroundColor Yellow
    }
    
    Write-Host ""
    Write-Host "Processus actif: $($process.Name)" -ForegroundColor Green
    Write-Host "Idiote du processus: $($process.Id)" -ForegroundColor Green
    
}
catch {
    Write-Error "Impossible de trouver le processus PID $PID: $_"
    
    # Essayer de tester la connectivité directement
    Write-Host ""
    Write-Host "Test de connectivité directe..." -ForegroundColor Yellow
    $apiResult = curl -s -o /dev/null -w "%{http_code}" http://127.0.0.1:8000/api/v1/health 2>$null
    if ($apiResult -eq 200) {
        Write-Host "API accessible sans processus détecté: OUI (HTTP 200)" -ForegroundColor Green
    }
    else {
        Write-Host "API accessible sans processus détecté: NON (HTTP $apiResult)" -ForegroundColor Red
    }
}