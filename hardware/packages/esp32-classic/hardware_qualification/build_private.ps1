[CmdletBinding()]
param(
    [Parameter(Mandatory)][string]$WifiConfig,
    [Parameter(Mandatory)][string]$PrivateOutputRoot,
    [string]$Firmware,
    [string]$ArduinoCli = 'C:\Program Files\Arduino IDE\resources\app\lib\backend\resources\arduino-cli.exe',
    [string]$ArduinoData = (Join-Path $env:LOCALAPPDATA 'Arduino15'),
    [string]$ArduinoUser = (Join-Path ([Environment]::GetFolderPath('MyDocuments')) 'Arduino'),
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
$source = (Resolve-Path -LiteralPath $Firmware).Path
$out = (Resolve-Path -LiteralPath $PrivateOutputRoot).Path.TrimEnd('\')
$repo = git -C $source rev-parse --show-toplevel
if ($LASTEXITCODE) { throw 'The source must belong to the MILES firmware worktree.' }
$repo = [IO.Path]::GetFullPath($repo).TrimEnd('\')
if ($out -eq $repo -or $out.StartsWith($repo + '\', [StringComparison]::OrdinalIgnoreCase)) {
    throw 'Keep Wi-Fi build inputs and outputs outside the repository.'
}
$privateHeader = (Resolve-Path -LiteralPath $WifiConfig).Path
if (!(Test-Path -LiteralPath $privateHeader -PathType Leaf)) { throw 'The selected Wi-Fi header is unavailable.' }
foreach ($index in 'package_index.json','package_esp32_index.json','library_index.json','arduino-cli.yaml') {
    if (!(Test-Path -LiteralPath (Join-Path $ArduinoData $index) -PathType Leaf)) { throw "Local Arduino file missing: $index" }
}
$run = New-Item -ItemType Directory -Path (Join-Path $out ('miles-private-' + [guid]::NewGuid().ToString('N')))
$sketch = New-Item -ItemType Directory -Path (Join-Path $run.FullName 'MILES_FIRMWARE')
Get-ChildItem -LiteralPath $source -File | Where-Object {
    $_.Extension -in '.ino','.cpp','.h' -and $_.Name -notin 'wifi_config.h','build_opt.h'
} | ForEach-Object { Copy-Item -LiteralPath $_.FullName -Destination $sketch.FullName }
Copy-Item -LiteralPath (Join-Path $source 'src') -Destination $sketch.FullName -Recurse
Copy-Item -LiteralPath $privateHeader -Destination (Join-Path $sketch.FullName 'wifi_config.h')
$buildFlags = "-DMILES_USE_WIFI_CONFIG -DMILES_XSHUT_GPIO=$XshutGpio"
if ($ButtonGpio -ne '5') { $buildFlags += " -DMILES_BUTTON_GPIO=$ButtonGpio" }
if ($VolumeTest) { $buildFlags += ' -DMILES_VOLUME_TEST=1' }
if ($SinglePress) { $buildFlags += ' -DMILES_SINGLE_PRESS=1' }
Set-Content -LiteralPath (Join-Path $sketch.FullName 'build_opt.h') -Value $buildFlags -Encoding Ascii

$objects = Join-Path $run.FullName 'objects'
$binFolder = Join-Path $run.FullName 'firmware'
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
    }
    # Diagnostics can contain source lines from the private header.
    $ErrorActionPreference = 'Continue'
    $arguments = @('--config-file',(Join-Path $ArduinoData 'arduino-cli.yaml'),'compile',
        '--fqbn','esp32:esp32:esp32','--clean','--build-path',$objects,'--output-dir',$binFolder,$sketch.FullName)
    $result = & $ArduinoCli @arguments 2>&1
    $code = $LASTEXITCODE
    $ErrorActionPreference = 'Stop'
    if ($code -ne 0) { throw "Private compilation failed with code $code. Diagnostics withheld to protect the configuration." }
    $result | ForEach-Object { "$_" } | Where-Object {
        $_ -cmatch '^Sketch uses \d+ bytes .*Maximum is \d+ bytes\.$|^Global variables use \d+ bytes .*Maximum is \d+ bytes\.$'
    }
} finally {
    foreach ($name in $previous.Keys) {
        [Environment]::SetEnvironmentVariable($name, $previous[$name], 'Process')
    }
}
$activeFlags = Get-Content -Raw -LiteralPath (Join-Path $objects 'build_opt.h')
if ($activeFlags.Trim() -ne $buildFlags) { throw 'Private Wi-Fi or XSHUT options do not match the requested build.' }
"XSHUT GPIO: $XshutGpio"
"Button GPIO: $ButtonGpio"
"Button test: $($VolumeTest.IsPresent)"
"Single press: $($SinglePress.IsPresent)"
$binary = Get-Item -LiteralPath (Join-Path $binFolder 'MILES_FIRMWARE.ino.bin')
$partitions = Get-Content -LiteralPath (Join-Path $objects 'partitions.csv') | Where-Object { $_ -match '^app[01],\s*app,' }
foreach ($partition in $partitions) {
    $parts = $partition.Split(',').Trim()
    $limit = if ($parts[4].StartsWith('0x')) { [Convert]::ToInt64($parts[4].Substring(2),16) } else { [int64]$parts[4] }
    if ($binary.Length -gt $limit) { throw "Image does not fit into $($parts[0])." }
    "Partition $($parts[0]): $limit bytes"
}
if (@($partitions).Count -ne 2) { throw 'Unable to verify both application partitions.' }
"Binary bytes: $($binary.Length)"
"Local SHA-256: $((Get-FileHash -LiteralPath $binary.FullName).Hash)"
"Private build directory: $run"
