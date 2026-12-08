<#
.SYNOPSI
Démarrage du serveur MILES_API Uvicorn.

.DESCRIPTION
Démarre le serveur uvicorn en tant que processus Windows détaché.
Redirige les sorties vers des fichiers locaux.
Le processus persiste après la fin de la session PowerShell.

.EXEMPLE
> .\start_api.ps1
# Démarre l'API sur le port 8000 avec redirection des sorties
#>
#>

# Chemin vers l'environnement virtuel
$ScriptDir = Join-Path -Path $PSScriptRoot -ChildPath "MILES_API"
$VenvPath = Join-Path -Path $ScriptDir -ChildPath "venv"
$ActivateScript = Join-Path -Path $VenvPath -ChildPath "Scripts\activate.ps1"

# Vérifier que l'environnement virtuel existe
if (-not (Test-Path $VenvPath)) {
    Write-Error "Environnement virtuel introuvable : $VenvPath"
    Write-Host "Installez d'abord les dépendances: pip install -r requirements.txt"
    return 1
}

# Chemin vers l'application principale
$AppPath = Join-Path -Path $ScriptDir -ChildPath "app/main.py"

# Créer le dossier de logs s'il n'existe pas
$LogDir = Join-Path -Path $ScriptDir -ChildPath "logs"
New-Item -ItemType Directory -Path $LogDir -Force | Out-Null

# Chemin des journaux
$StdoutPath = Join-Path -Path $LogDir -ChildPath "api_stdout.log"
$StderrPath = Join-Path -Path $LogDir -ChildPath "api_stderr.log"

# Ligne de commande Python avec environnement virtuel
$PythonPath = Join-Path -Path $VenvPath -ChildPath "python.exe"
$Command = "& $PythonPath -c \"import uvicorn; uvicorn.run(app.main:app, host='127.0.0.1', port=8000)\""

# Alternative using activated environment
# $Command = & $ActivateScript; uvicorn app.main:app --host 127.0.0.1 --port 8000

Write-Host "Démarrage serveur MILES_API..." -ForegroundColor Cyan
Write-Host "Application: $AppPath"
Write-Host "Port: 8000"
Write-Host "Journaux: $StdoutPath, $StderrPath"
Write-Host ""

# Démarrer le processus en arrière-plan
$process = Start-Process -FilePath $PythonPath -ArgumentList $Command -RedirectStandardOutput $StdoutPath -RedirectStandardError $StderrPath -NoNewWindow -Wait $false

Write-Host "PID du serveur: $($process.Id)" -ForegroundColor Green
Write-Heure de démarrage: $(Get-Date -Format 'yyyy-MM-dd HH:mm:ss')" -ForegroundColor White
Write-Host ""
Write-Host "Pour vérifier l'état: .\status_api.ps1 -PID $($process.Id)"
Write-Host "Pour tester l'API: curl -s http://127.0.0.1:8000/api/v1/health"