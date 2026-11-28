# 2〜3 台の受け渡しを確かめる（手順は ../../BRINGUP_JA.md）。
#   .\tools\exchange.ps1            # 全部
#   .\tools\exchange.ps1 --only 4   # 4 番だけ
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
$env:PYTHONIOENCODING = 'utf-8'
$py = Join-Path $HOME '.platformio\penv\Scripts\python.exe'
& $py (Join-Path $PSScriptRoot 'orb_exchange.py') @args
