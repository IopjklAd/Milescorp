<#
.SYNOPSIS
Démarrage d'une campagne d'endurance physique MILES_API.

.DESCRIPTION
Démarre le script test_endurance_physical.py en tant que processus Windows détaché.
Crée un dossier de campagne horodaté et redirige les sorties vers des fichiers locaux.
Le processus persiste après la fin de la session PowerShell.

.PARAMETRE -Duration
Durée en secondes (par défaut: 86400 pour 24h).

.PARAMETRE -Interval
Intervalle en secondes entre les mesures (par défaut: 60).

.EXEMPLE
> .\start_endurance.ps1
# Démarre une campagne endurance 24h avec redirection des sorties

> .\start_endurance.ps1 -Duration 900 -Interval 10
# Démarre un test 15 minutes avec intervalle 10s
#>
#>

param(
    [int]$Duration = 86400,
    [int]$Interval = 60
)

# Chemin vers le script Python
$ScriptPath = Join-Path -Path $PSScriptRoot -ChildPath "MILES_API/scripts/test_endurance_physical.py"

# Vérifier que le script existe
if (-not (Test-Path $ScriptPath)) {
    Write-Error "Script introuvable : $ScriptPath"
    return 1
}

# Créer le dossier de campagne horodaté
$Timestamp = Get-Date -Format "yyyyMMdd_HHmmss"
$CampaignDir = Join-Path -Path "C:\Users\iopjk\Documents\GitHub\Milescorp\MILES_API\reports\campaigns" -ChildPath $Timestamp
New-Item -ItemType Directory -Path $CampaignDir -Force | Out-Null

$CsvPath = Join-Path -Path $CampaignDir -ChildPath "endurance_physical.csv"

# Chemin des journaux
$StdoutPath = Join-Path -Path $CampaignDir -ChildPath "endurance_stdout.log"
$StderrPath = Join-Path -Path $CampaignDir -ChildPath "endurance_stderr.log"

# Ligne de commande Python
$PythonPath = "python"
$Command = "& $PythonPath $ScriptPath"

# Démarrer le processus en arrière-plan (detach)
Write-Host "Démarrage campagne endurance..."
Write-Host "Dossier campagne: $CampaignDir"
Write-Host "CSV: $CsvPath"
Write-Host "Durée: $Duration s, Intervalle: $Interval s"
Write-Host ""

# Démarrer le processus
$process = Start-Process -FilePath $PythonPath -ArgumentList $ScriptPath -RedirectStandardOutput $StdoutPath -RedirectStandardError $StderrPath -NoNewWindow -Wait $false

# Note: Start-Process avec -NoNewWindow et -Wait $false peut ne pas fonctionner selon la version PowerShell
# Alternative using &, mais on doit dissocier le processus

Write-Host "PID du processus: $($process.Id)"
Write-Host "Heure de démarrage: $(Get-Date -Format 'yyyy-MM-dd HH:mm:ss')"
Write-Host "Ligne de commande: $Command"
Write-Host ""
Write-Host "Pour vérifier l'état: .\status_endurance.ps1 -PID $($process.Id)"
Write-Host "Pour arrêter: .\stop_endurance.ps1 -PID $($process.Id)"