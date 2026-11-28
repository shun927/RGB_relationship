# 1 台ずつの実機確認を始める（手順は ../../BRINGUP_JA.md）。
#   .\tools\bringup.ps1 green            # 最初から
#   .\tools\bringup.ps1 green --from 6   # 6 番から
#   .\tools\bringup.ps1 green --list     # 手順の一覧
param([Parameter(Mandatory = $true)][ValidateSet('red', 'green', 'blue')][string]$Orb,
      [Parameter(ValueFromRemainingArguments = $true)][string[]]$Rest)
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
$env:PYTHONIOENCODING = 'utf-8'
$py = Join-Path $HOME '.platformio\penv\Scripts\python.exe'
& $py (Join-Path $PSScriptRoot 'orb_bringup.py') $Orb @Rest
