<#
.SYNOPSIS
État d'une campagne d'endurance physique MILES_API.

.DESCRIPTION
Vérifie l'état d'un processus endurance en cours ou précédent.
Affiche le PID, l'heure de démarrage, la progression et l'état du CSV.

.PARAMETRE -PID
Identifiant du processus à vérifier (optionnel, si omis, cherche le processus python en cours).

.EXEMPLE
> .\status_endurance.ps1
# Affiche l'état du processus endurance en cours

> .\status_endurance.ps1 -PID 1234
# Affiche l'état du PID spécifique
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
    elif ($processes.Count -eq 1) {
        $PID = $processes[0].Id
    }
    else {
        Write-Host "Plusieurs processus Python en cours :" -ForegroundColor Yellow
        foreach ($p in $processes) {
            Write-Host "  PID $($p.Id): $($p.MainWindowTitle)"
        }
        return
    }
}

try {
    $process = Get-Process -Id $PID -ErrorAction Stop
    
    Write-Host "=== État de la campagne endurance ===" -ForegroundColor Cyan
    Write-Host "PID: $PID" -ForegroundColor White
    Write-Heure de démarrage: $($process.StartTime -Format 'yyyy-MM-dd HH:mm:ss')" -ForegroundColor White
    
    # Calculer le temps de fonctionnement
    if ($process.StartTime) {
        $uptime = (Get-Date) - $process.StartTime
        $seconds = [math]::Floor($uptime.TotalSeconds)
        $minutes = [math]::Floor($seconds / 60)
        $hours = [math]::Floor($minutes / 60)
        $seconds %= 60
        $minutes %= 60
        
        if ($hours -gt 0) {
            Write-Host "Temps de fonctionnement: $hours heures $minutes minutes $seconds secondes" -ForegroundColor White
        }
        elseif ($minutes -gt 0) {
            Write-Host "Temps de fonctionnement: $minutes minutes $seconds secondes" -ForegroundColor White
        }
        else {
            Write-Host "Temps de fonctionnement: $seconds secondes" -ForegroundColor White
        }
    }
    
    # Vérifier le fichier CSV de campagne récent
    $csvDir = "C:\Users\iopjk\Documents\GitHub\Milescorp\MILES_API\reports\campaigns"
    if (Test-Path $csvDir) {
        $campaigns = Get-ChildItem -Path $csvDir -Directory
        if ($campaigns.Count -gt 0) {
            # Trier par date de création (le plus récent en premier)
            $latestCampaign = $campaigns | Sort-Object CreationTime | Select-Object -Last 1
            $csvPath = Join-Path -Path $latestCampaign.FullName -ChildPath "endurance_physical.csv"
            
            if (Test-Path $csvPath) {
                $lines = Get-Content $csvPath
                $lineCount = $lines.Count
                Write-Host "Campagne la plus récente: $($latestCampaign.Name)" -ForegroundColor White
                Write-Host "Mesures dans CSV: ($($lineCount - 1))" -ForegroundColor White  # -1 pour l'en-tête
                
                if ($lineCount -gt 1) {
                    # Extraire la dernière mesure
                    $lastLine = $lines[-1]
                    Write-Host "Dernière mesure: $lastLine" -ForegroundColor White
                }
            }
        }
    }
    
    Write-Host ""
    Write-Host "Processus actif: $($process.Name)" -ForegroundColor Green
    Write-Host "Idiote du processus: $($process.Id)" -ForegroundColor Green
    
}
catch {
    Write-Error "Processus PID $PID introuvable ou accès refusé"
}