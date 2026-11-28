$ErrorActionPreference = 'Stop'
$workRoot = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
$firmwareRoot = (Resolve-Path (Join-Path $workRoot '..')).Path
$outRoot = Join-Path $firmwareRoot 'validation/host'
New-Item -ItemType Directory -Force -Path $outRoot | Out-Null
$jobs = @(
    @{ Name='orb_test'; Source='test/orb_logic/host_test.cpp'; Fake=$false },
    @{ Name='power_test'; Source='test/power_switch_revd/host_test.cpp'; Fake=$true },
    @{ Name='waveform_test'; Source='test/power_switch_revd/v6_waveform_test.cpp'; Fake=$false }
)
foreach ($job in $jobs) {
    $argsForCompiler = @('-std=c++17','-Wall','-Wextra','-Werror','-I',(Join-Path $workRoot 'include'))
    if ($job.Fake) { $argsForCompiler += @('-I',(Join-Path $workRoot 'test/power_switch_revd/fakes')) }
    $outputPath = Join-Path $outRoot ($job.Name+'.exe')
    $argsForCompiler += @((Join-Path $workRoot $job.Source),'-o',$outputPath)
    & g++ @argsForCompiler
    if ($LASTEXITCODE -ne 0) { throw "Compile failed: $($job.Name)" }
    & $outputPath
    if ($LASTEXITCODE -ne 0) { throw "Test failed: $($job.Name)" }
}
