param(
    [ValidateSet('red','green','blue')][string]$Orb = 'red',
    [string]$ArduinoCli = '',
    [string]$ArduinoData = "$env:LOCALAPPDATA/Arduino15",
    [string]$Libraries = 'C:/Arduino/libraries'
)
$ErrorActionPreference = 'Stop'
$workRoot = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
$firmwareRoot = (Resolve-Path (Join-Path $workRoot '..')).Path
$validationRoot = Join-Path $firmwareRoot 'validation'
if (!$ArduinoCli) {
    $found = Get-Command arduino-cli -ErrorAction SilentlyContinue
    if ($found) { $ArduinoCli = $found.Source }
    else { $ArduinoCli = Join-Path $env:LOCALAPPDATA 'Programs/Arduino IDE/resources/app/lib/backend/resources/arduino-cli.exe' }
}
if (!(Test-Path -LiteralPath $ArduinoCli)) { throw 'Arduino CLI not found. Specify -ArduinoCli.' }
if (!(Test-Path -LiteralPath (Join-Path $ArduinoData 'packages/esp32/hardware/esp32/3.3.2'))) {
    throw 'This build was validated with Arduino ESP32 3.3.2. Install/select that core first.'
}
$taskSketch = Join-Path $validationRoot "$Orb-sketch"
$taskBuild = Join-Path $validationRoot "$Orb-build"
New-Item -ItemType Directory -Force -Path $taskSketch | Out-Null
Copy-Item -LiteralPath (Join-Path $workRoot 'src/main.cpp') -Destination (Join-Path $taskSketch 'main.cpp')
Get-ChildItem -LiteralPath (Join-Path $workRoot 'include') -Filter '*.h' | ForEach-Object {
    Copy-Item -LiteralPath $_.FullName -Destination $taskSketch
}
Set-Content -LiteralPath (Join-Path $taskSketch "$Orb-sketch.ino") -Value '// main.cpp is compiled alongside this empty sketch.'
$orbId = @{ red=0; green=1; blue=2 }[$Orb]
$savedData = $env:ARDUINO_DIRECTORIES_DATA
$savedDownloads = $env:ARDUINO_DIRECTORIES_DOWNLOADS
$savedUser = $env:ARDUINO_DIRECTORIES_USER
try {
    $env:ARDUINO_DIRECTORIES_DATA = $ArduinoData
    $env:ARDUINO_DIRECTORIES_DOWNLOADS = Join-Path $validationRoot 'downloads'
    $env:ARDUINO_DIRECTORIES_USER = Split-Path $Libraries -Parent
    & $ArduinoCli compile --fqbn 'esp32:esp32:XIAO_ESP32S3:CDCOnBoot=default,USBMode=hwcdc,PSRAM=opi' `
        --libraries $Libraries --build-path $taskBuild `
        --build-property "compiler.cpp.extra_flags=-DNUM_LEDS=8 -DWS2812B_V6_DIRECT_BATTERY=1 -DIMU_MPU6050_MODULE=1 -DORB_ID=$orbId" `
        $taskSketch
    if ($LASTEXITCODE -ne 0) { throw "Compile failed for $Orb (exit $LASTEXITCODE)." }
    $sourceHashes = @{}
    Get-ChildItem -LiteralPath $taskSketch -File | Where-Object { $_.Extension -in @('.h','.cpp') } | ForEach-Object {
        $sourceHashes[$_.Name] = (Get-FileHash -LiteralPath $_.FullName -Algorithm SHA256).Hash
    }
    @{ Orb=$Orb; OrbId=$orbId; Core='3.3.2'; Fqbn='esp32:esp32:XIAO_ESP32S3:CDCOnBoot=default,USBMode=hwcdc,PSRAM=opi';
       SourceSHA256=$sourceHashes; CompilePassed=$true; UploadPerformed=$false } |
       ConvertTo-Json -Depth 5 | Set-Content -LiteralPath (Join-Path $taskBuild 'build-record.json')
} finally {
    $env:ARDUINO_DIRECTORIES_DATA = $savedData
    $env:ARDUINO_DIRECTORIES_DOWNLOADS = $savedDownloads
    $env:ARDUINO_DIRECTORIES_USER = $savedUser
}
# Compile only: no serial port selection, upload, erase, or device reset.
