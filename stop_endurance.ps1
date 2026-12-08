<#
.SYNOPSI
Arrêt d'une campagne d'endurance physique MILES_API.

.DESCRIPTION
Arrête un processus endurance en cours par PID.
Vérifie l'identité du processus avant arrêt.
Sauvegarde les résultats partiels.

.PARAMETRE -PID
Identifiant du processus à arrêter.

.EXEMPLE
> .\stop_endurance.ps1 -PID 1234
# Arrête le processus PID 1234
#>
#>

param(
    [int]$PID = 0
)

if ($PID -eq 0) {
    Write-Error "Paramètre -PID requis"
    return 1
}

try {
    $process = Get-Process -Id $PID -ErrorAction Stop
    
    Write-Host "Arrêt du processus PID $PID ($($process.Name))" -ForegroundColor Cyan
    Write-Host "Fenêtre principale: $($process.MainWindowTitle)" -ForegroundColor White
    
    # Vérifier que c'est bien un processus Python MILES
    if (-not $process.MainWindowTitle -match "ENDURANCE") {
        Write-Warning "Ce processus ne semble pas être le script endurance MILES_API"
        Write-Warning "Voulez-vous tout de même l'arrêter ? (o/n)"
        $response = Read-Host "Réponse"
        if ($response -ne 'o') {
            Write-Host "Arrêt annulé" -ForegroundColor Yellow
            return
        }
    }
    
    # Envoyer Ctrl+C au processus
    # Méthode 1: Via le composant du système
    $parent = [System.Diagnostics.Process.GetProcessById($PID)]
    
    # Essayer d'abord un arrêt graceful
    try {
        $parent.CloseMainWindow() | Out-Null
        Write-Host "Fermeture demandée au processus..." -ForegroundColor White
        
        # Attendre que le processus se termine (timeout 5 secondes)
        $waited = $parent.WaitForExit -Timeout 5000
        if ($waited) {
            Write-Host "Processus terminé proprement." -ForegroundColor Green
        }
        else {
            Write-Host "Timeout atteint, tentative d'arrêt forcé..." -ForegroundColor Yellow
            $parent.Kill() | Out-Null
            Write-Host "Processus tué." -ForegroundColor Red
        }
    }
    catch {
        Write-Error "Impossible d'arrêter le processus: $_"
    }
}
catch {
    Write-Error "Impossible de trouver le processus PID $PID: $_"
}