param([ValidateSet('Full', 'Bench')][string]$Mode = 'Bench',
      [ValidateSet('MPU', 'LSM')][string]$Imu = 'MPU')
$ErrorActionPreference = 'Stop'
$taskRepo = (Resolve-Path (Join-Path $PSScriptRoot '../..')).Path
$taskCliCommand = Get-Command arduino-cli -ErrorAction SilentlyContinue
$taskCli = if ($taskCliCommand) { $taskCliCommand.Source } else {
    Join-Path $env:LOCALAPPDATA 'Programs/Arduino IDE/resources/app/lib/backend/resources/arduino-cli.exe'
}
if (-not (Test-Path -LiteralPath $taskCli)) { throw 'Arduino CLI was not found.' }
$taskName = if ($Mode -eq 'Full') { "RGBPowerCheck$Imu" } else { "RGBSwitchCheck$Imu" }
$taskSource = if ($Mode -eq 'Full') { 'src/main.cpp' } else { 'src/power_switch_bench.cpp' }
$taskSketch = Join-Path $PSScriptRoot "arduino/$taskName"
New-Item -ItemType Directory -Force -Path $taskSketch | Out-Null
Copy-Item -LiteralPath (Join-Path $taskRepo $taskSource) -Destination (Join-Path $taskSketch 'app.inc')
Copy-Item -Path (Join-Path $taskRepo 'include/*.h') -Destination $taskSketch
$taskImuDefine = if ($Imu -eq 'LSM') { 'IMU_LSM6DS3TR_C' } else { 'IMU_MPU6050_MODULE' }
$taskDefines = if ($Mode -eq 'Full') {
    "#define NUM_LEDS 8`n#define WS2812B_V6_DIRECT_BATTERY 1`n#define $taskImuDefine 1"
} else { "#define POWER_SWITCH_BENCH 1`n#define $taskImuDefine 1" }
[IO.File]::WriteAllText((Join-Path $taskSketch "$taskName.ino"), "$taskDefines`n#include `"app.inc`"`n")
$taskTemp = Join-Path $taskRepo '.pio/power-check-tmp'
New-Item -ItemType Directory -Force -Path $taskTemp | Out-Null
$env:TEMP = $taskTemp
$env:TMP = $taskTemp
$taskBuild = Join-Path $taskRepo ".pio/power-$Mode-$Imu-build"
$taskOut = Join-Path $taskRepo ".pio/power-$Mode-$Imu-output"
$taskBoard = 'esp32:esp32:XIAO_ESP32S3:CDCOnBoot=default,USBMode=hwcdc,PSRAM=opi'
$taskArgs = @('compile', '--fqbn', $taskBoard, '--build-path', $taskBuild, '--output-dir', $taskOut)
if ($Mode -eq 'Full') {
    $taskLibrary = Join-Path $taskRepo '.pio/verification-libraries'
    if ($Imu -eq 'LSM' -and -not (Test-Path -LiteralPath (Join-Path $taskLibrary 'Adafruit_LSM6DS/library.properties'))) {
        throw 'Adafruit LSM6DS 4.7.4 is required. Install it in Arduino IDE or the verification-libraries folder.'
    }
    $taskArgs += @('--libraries', $taskLibrary)
    $taskArgs += @('--build-property', "compiler.cpp.extra_flags=-DNUM_LEDS=8 -DWS2812B_V6_DIRECT_BATTERY=1 -D$taskImuDefine=1")
}
$taskArgs += $taskSketch
& $taskCli @taskArgs
if ($LASTEXITCODE -ne 0) { throw "Build failed: $LASTEXITCODE" }
$taskCompiled = Join-Path $PSScriptRoot "compiled/$Mode$Imu"
New-Item -ItemType Directory -Force -Path $taskCompiled | Out-Null
Copy-Item -Path (Join-Path $taskOut '*.bin') -Destination $taskCompiled
# Only compile/export. This script never uploads to a connected board.
Write-Output "PASS: $Mode built. No upload performed."
