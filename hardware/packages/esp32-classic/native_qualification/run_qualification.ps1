[CmdletBinding()]
param(
    [string]$Firmware,
    [string]$OutputRoot = $env:TEMP,
    [string]$GccBin = 'C:\msys64\ucrt64\bin',
    [string]$Python,
    [string]$ArduinoCli = 'C:\Program Files\Arduino IDE\resources\app\lib\backend\resources\arduino-cli.exe',
    [string]$ArduinoData = (Join-Path $env:LOCALAPPDATA 'Arduino15'),
    [string]$ArduinoUser = (Join-Path ([Environment]::GetFolderPath('MyDocuments')) 'Arduino'),
    [string]$ArduinoConfig,
    [switch]$NativeOnly,
    [ValidateSet('16','25')][string]$XshutGpio = '16',
    [switch]$VolumeTest,
    [switch]$SinglePress,
    [ValidateSet('5','26')][string]$ButtonGpio = '5'
)
$ErrorActionPreference = 'Stop'

if ($SinglePress) {
    if ($ButtonGpio -ne '26') { throw 'SinglePress requires ButtonGpio 26' }
    $VolumeTest = $true
}
if (!$Firmware) { $Firmware = Join-Path $PSScriptRoot '..\MILES_FIRMWARE' }
$Firmware = (Resolve-Path -LiteralPath $Firmware).Path
$OutputRoot = (Resolve-Path -LiteralPath $OutputRoot).Path
$run = New-Item -ItemType Directory -Path (Join-Path $OutputRoot ('miles-qualification-' + [guid]::NewGuid().ToString('N')))
$profileFlags = @()
if ($XshutGpio -ne '16') { $profileFlags += "-DMILES_XSHUT_GPIO=$XshutGpio" }
if ($ButtonGpio -ne '5') { $profileFlags += "-DMILES_BUTTON_GPIO=$ButtonGpio" }
if ($VolumeTest) { $profileFlags += '-DMILES_VOLUME_TEST=1' }
if ($SinglePress) { $profileFlags += '-DMILES_SINGLE_PRESS=1' }
$journal = Join-Path $run.FullName 'commands.txt'
$hashes = Join-Path $run.FullName 'sources.txt'
$summary = Join-Path $run.FullName 'summary.txt'
$gpp = Join-Path $GccBin 'g++.exe'
$gcov = Join-Path $GccBin 'gcov.exe'
if (!$ArduinoConfig) { $ArduinoConfig = Join-Path $ArduinoData 'arduino-cli.yaml' }
if (!$Python) {
    $pythonCommand = Get-Command python.exe -CommandType Application -ErrorAction SilentlyContinue
    if (!$pythonCommand) { throw 'Python 3 is required. Pass its executable path with -Python.' }
    $Python = $pythonCommand.Source
}
$toolList = @($gpp, $gcov, $Python)
if (!$NativeOnly) { $toolList += $ArduinoCli, $ArduinoConfig }
foreach ($tool in $toolList) {
    if (!(Test-Path -LiteralPath $tool -PathType Leaf)) { throw "Required prerequisite missing: $tool" }
}
Write-Host "Evidence directory: $run"

function Invoke-Logged([string]$Exe, [string[]]$Arguments, [string]$Log) {
    $ErrorActionPreference = 'Continue'
    Add-Content -LiteralPath $journal -Value ('[{0}] "{1}" {2}' -f $PWD,$Exe,($Arguments.ForEach({ '"' + $_ + '"' }) -join ' '))
    & $Exe @Arguments 2>&1 | ForEach-Object { "$_" } | Set-Content -LiteralPath $Log -Encoding UTF8
    $code = $LASTEXITCODE
    Add-Content -LiteralPath $journal -Value "Exit: $code"
    if ($code -ne 0) { throw "Exit $code from $Exe. See $Log" }
}

function Copy-Production([string]$Relative, [string]$Destination) {
    $source = Join-Path $Firmware $Relative
    $parent = Split-Path $Destination
    [void][IO.Directory]::CreateDirectory($parent)
    Copy-Item -LiteralPath $source -Destination $Destination
    $sourceHash = (Get-FileHash -LiteralPath $source).Hash
    if ((Get-FileHash -LiteralPath $Destination).Hash -ne $sourceHash) {
        throw "Source changed while copying $Relative"
    }
    Add-Content -LiteralPath $hashes -Value "$sourceHash $Relative"
}

function Invoke-Campaign([string]$Name, [string[]]$Sources, [string[]]$Units, [string[]]$Coverage) {
    $dir = New-Item -ItemType Directory -Path (Join-Path $run.FullName $Name)
    $asset = Join-Path $PSScriptRoot $Name
    if (Test-Path -LiteralPath $asset) { Copy-Item "$asset\*" -Destination $dir -Recurse }
    foreach ($source in $Sources) {
        $leaf = Split-Path -Leaf $source
        if ($Name -eq 'integration' -or ($Name -in 'json','spec' -and $source.StartsWith('tests/'))) { $leaf = $source }
        Copy-Production $source (Join-Path $dir.FullName $leaf)
    }
    Push-Location $dir
    try {
        $flags = @('-std=c++17','-Wall','-Wextra','--coverage','-I.')
        $flags += $profileFlags
        if ($Name -in 'button','integration') { $flags += "-DEXPECT_BUTTON_GPIO=$ButtonGpio" }
        if ($Name -eq 'manager') { $flags += "-DEXPECT_XSHUT_GPIO=$XshutGpio" }
        if ($Name -eq 'peripherals') {
            $flags += '-I' + (Join-Path $PSScriptRoot 'http')
            $flags += '-I' + (Join-Path $PSScriptRoot 'integration')
        }
        if ($Name -in 'json','spec') { $flags += '-Itests' }
        if ($Name -in 'extended','integration') {
            # Include the supplier interfaces directly, with controlled ST definitions and I2C.
            $flags += '-I' + (Join-Path $Firmware 'src\miles_vl53')
        }
        if ($Name -eq 'integration') {
            $flags += '-I' + (Join-Path $PSScriptRoot 'http')
            $flags += '-I' + (Join-Path $PSScriptRoot 'extended')
        }
        Invoke-Logged $gpp ($flags + $Units + @('-o','campaign.exe')) 'compile.txt'
        Invoke-Logged '.\campaign.exe' @() 'tests.txt'
        $results = 'tests.txt'
        if ($Name -in 'http','integration') {
            $verifyArgs = @('-B',("verify_$Name.py"),'tests.txt')
            if ($Name -eq 'integration') {
                Invoke-Logged '.\campaign.exe' @('--combined') 'combined.txt'
                $verifyArgs += @('--xshut', $XshutGpio, '--button', $ButtonGpio, '--combined', 'combined.txt')
                if ($VolumeTest) { $verifyArgs += '--portable' }
                if ($SinglePress) { $verifyArgs += '--single' }
            }
            Invoke-Logged $Python $verifyArgs 'assertions.txt'
            $results = 'assertions.txt'
        }
        if ($Coverage.Count) {
            $notes = $Coverage.ForEach({ 'campaign-' + [IO.Path]::GetFileNameWithoutExtension($_) + '.gcno' })
            if ($Name -eq 'json') { $notes = @('campaign-test_json_helpers.gcno') }
            Invoke-Logged $gcov (@('-b','-c') + $notes) 'gcov.txt'
            foreach ($file in $Coverage) {
                if (!(Test-Path -LiteralPath "$file.gcov")) { throw "Coverage missing for $file" }
            }
        }
        $counts = @(Get-Content -LiteralPath $results | Where-Object { $_ -match '^\s*(PASSED|FAILED|R.ussis|.chou.s)\s*:' })
        if (!$counts.Count) { throw "No assertion totals in $Name" }
        $line = "$Name | " + ($counts -join ' | ')
        Add-Content -LiteralPath $summary -Value $line
        Write-Host $line
    } finally { Pop-Location }
}

$oldPath = $env:Path
try {
    $env:Path = "$GccBin;$env:SystemRoot\System32;$env:SystemRoot"
    Invoke-Logged $gpp @('--version') (Join-Path $run.FullName 'gcc.txt')
    Invoke-Logged $gcov @('--version') (Join-Path $run.FullName 'gcov-version.txt')
    Invoke-Logged $Python @('--version') (Join-Path $run.FullName 'python.txt')
    Invoke-Campaign json @('tests/Arduino.h','tests/test_json_helpers.cpp','json_helpers.cpp','json_helpers.h') @('tests/test_json_helpers.cpp') @('json_helpers.cpp')
    Invoke-Campaign spec @('tests/test_m045ter_logic.cpp') @('tests/test_m045ter_logic.cpp') @()
    Invoke-Campaign button @('button_manager.cpp','button_manager.h','sensor_types.h','hardware_config.h') @('test_button.cpp','button_manager.cpp') @('button_manager.cpp')
    Invoke-Campaign manager @('vl53l3cx_manager.cpp','vl53l3cx_manager.h','sensor_types.h','hardware_config.h') @('test_vl53.cpp','vl53l3cx_manager.cpp') @('vl53l3cx_manager.cpp')
    Invoke-Campaign pilot @('vl53l3cx_pilot.cpp','vl53l3cx_pilot.h') @('test_pilot.cpp','vl53l3cx_pilot.cpp','mock_driver.cpp') @('vl53l3cx_pilot.cpp')
    $transport = @('src/miles_vl53/PWFusion_VL53L3C.cpp','src/miles_vl53/PWFusion_VL53L3C.h','src/miles_vl53/vl53lx_platform.cpp')
    $transportUnits = @('PWFusion_VL53L3C.cpp','vl53lx_platform.cpp')
    Invoke-Campaign transport $transport (@('test_transport.cpp') + $transportUnits) $transportUnits
    Invoke-Campaign extended $transport (@('test_transport_extended.cpp') + $transportUnits) $transportUnits
    Invoke-Campaign http @('http_server.cpp','http_server.h','wifi_manager.cpp','wifi_manager.h','wifi_config.example.h','json_helpers.cpp','json_helpers.h','sensor_types.h','hardware_config.h') @('test_http.cpp','http_server.cpp','wifi_manager.cpp','json_helpers.cpp') @('http_server.cpp','wifi_manager.cpp','json_helpers.cpp')
    $peripherals = @('motion_manager.cpp','ir_manager.cpp','led_manager.cpp')
    Invoke-Campaign peripherals ($peripherals + @('motion_manager.h','ir_manager.h','led_manager.h','sensor_types.h','hardware_config.h')) (@('test_peripherals.cpp') + $peripherals) $peripherals
    $integration = @('MILES_FIRMWARE.ino','motion_manager.h','motion_manager.cpp','ir_manager.h','led_manager.h','ir_manager.cpp','led_manager.cpp','button_manager.cpp','button_manager.h',
        'vl53l3cx_manager.cpp','vl53l3cx_manager.h','vl53l3cx_pilot.cpp','vl53l3cx_pilot.h',
        'http_server.cpp','http_server.h','wifi_manager.cpp','wifi_manager.h','wifi_config.example.h',
        'json_helpers.cpp','json_helpers.h','sensor_types.h','hardware_config.h')
    $integrationUnits = @('test_integration.cpp','motion_manager.cpp','ir_manager.cpp','led_manager.cpp','button_manager.cpp','vl53l3cx_manager.cpp','vl53l3cx_pilot.cpp',
        'http_server.cpp','wifi_manager.cpp','json_helpers.cpp')
    $integrationUnits += $transportUnits.ForEach({ 'src/miles_vl53/' + $_ })
    Invoke-Campaign integration ($integration + $transport) $integrationUnits @()
} finally { $env:Path = $oldPath }

if (!$NativeOnly) {
    $sketch = Join-Path $run.FullName 'MILES_FIRMWARE'
    # Explicit sketch inputs. In particular no local wifi_config.h or build flags.
    Get-ChildItem -LiteralPath $Firmware -File | Where-Object {
        $_.Extension -in '.ino','.cpp','.h' -and $_.Name -notin 'wifi_config.h','build_opt.h'
    } | ForEach-Object { Copy-Production $_.Name (Join-Path $sketch $_.Name) }
    $driver = Join-Path $Firmware 'src\miles_vl53'
    Get-ChildItem -LiteralPath $driver -File -Recurse | ForEach-Object {
        $relative = 'src/miles_vl53/' + $_.FullName.Substring($driver.Length + 1)
        Copy-Production $relative (Join-Path $sketch $relative)
    }
    foreach ($name in @('MILES_FIRMWARE.ino','wifi_manager.cpp')) {
        $text = Get-Content -Raw -LiteralPath (Join-Path $sketch $name)
        if ($text -notmatch '(?m)^#ifndef MILES_USE_WIFI_CONFIG\s+#include "wifi_config\.example\.h"') {
            throw "Could not verify the example Wi-Fi configuration in $name"
        }
    }
    if ($profileFlags.Count) {
        Set-Content -LiteralPath (Join-Path $sketch 'build_opt.h') -Value ($profileFlags -join ' ') -Encoding Ascii
    }
    Invoke-Logged $ArduinoCli @('version') (Join-Path $run.FullName 'arduino-version.txt')
    $build = Join-Path $run.FullName 'objects'
    $output = Join-Path $run.FullName 'firmware'
    foreach ($index in 'package_index.json','package_esp32_index.json','library_index.json') {
        if (!(Test-Path -LiteralPath (Join-Path $ArduinoData $index) -PathType Leaf)) {
            throw "Local Arduino index missing: $index"
        }
    }
    $settings = @{
        ARDUINO_DIRECTORIES_DATA = $ArduinoData
        ARDUINO_DIRECTORIES_USER = $ArduinoUser
        ARDUINO_DIRECTORIES_DOWNLOADS = (Join-Path $run.FullName 'downloads')
        ARDUINO_METRICS_ENABLED = 'false'
    }
    $previous = @{}
    try {
        foreach ($name in $settings.Keys) {
            $previous[$name] = [Environment]::GetEnvironmentVariable($name, 'Process')
            [Environment]::SetEnvironmentVariable($name, $settings[$name], 'Process')
            Add-Content -LiteralPath $journal -Value "$name=$($settings[$name])"
        }
        Invoke-Logged $ArduinoCli @('--config-file',$ArduinoConfig,'compile','--fqbn','esp32:esp32:esp32',
            '--clean','--build-path',$build,'--output-dir',$output,$sketch) (Join-Path $run.FullName 'arduino-build.txt')
    } finally {
        foreach ($name in $previous.Keys) {
            [Environment]::SetEnvironmentVariable($name, $previous[$name], 'Process')
        }
    }
    if ($profileFlags.Count -and (Get-Content -Raw -LiteralPath (Join-Path $build 'build_opt.h')).Trim() -ne ($profileFlags -join ' ')) {
        throw 'Requested test profile missing from build flags'
    }
    if (!(Test-Path -LiteralPath (Join-Path $output 'MILES_FIRMWARE.ino.bin') -PathType Leaf)) {
        throw 'Missing compiled firmware binary'
    }
    Get-ChildItem -LiteralPath $output -File | ForEach-Object {
        "$((Get-FileHash -LiteralPath $_.FullName).Hash) $($_.Length) $($_.Name)"
    } | Set-Content -LiteralPath (Join-Path $run.FullName 'artifacts.txt')
}
Write-Host "Completed. Evidence: $run"
