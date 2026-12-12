[CmdletBinding()]
param(
    [Parameter(Mandatory)][ValidatePattern('^COM[1-9][0-9]*$')][string]$Port,
    [ValidateRange(1,3600)][int]$Seconds = 15
)
$ErrorActionPreference = 'Stop'
# Retain a short partial line between reads. Never relay raw UART text.
$serial = [IO.Ports.SerialPort]::new($Port,115200)
$serial.DtrEnable = $false
$serial.RtsEnable = $false
$resets = 0
$banner = 0
$classic = 0
$partial = ''
try {
    $serial.Open()
    $watch = [Diagnostics.Stopwatch]::StartNew()
    Write-Host 'UART listening. If this test calls for a reset, use the board reset button now.'
    while ($watch.Elapsed.TotalSeconds -lt $Seconds) {
        $parts = ($partial + $serial.ReadExisting()) -split "\r?\n"
        for ($i = 0; $i -lt $parts.Count - 1; $i++) {
            $line = $parts[$i]
            if ($line -match 'rst:0x[0-9a-f]+') { $resets++ }
            if ($line.Trim() -eq 'MILES_FIRMWARE 0.1.0-dev.1') { $banner++ }
            if ($line.Trim() -eq 'Cible: ESP32 classique (esp32:esp32:esp32)') { $classic++ }
        }
        $partial = $parts[-1]
        if ($partial.Length -gt 1024) { $partial = $partial.Substring($partial.Length - 1024) }
        Start-Sleep -Milliseconds 100
    }
    [pscustomobject]@{
        seconds = $Seconds
        reset_lines = $resets
        miles_banners = $banner
        classic_target_banners = $classic
    } | ConvertTo-Json -Compress
} finally { $serial.Dispose() }
