# chase-studio (Antigravity launcher)
# Usage: right-click -> Run with PowerShell, or:  powershell -ExecutionPolicy Bypass -File .\start-antigravity.ps1
$ErrorActionPreference = 'Stop'
$repo  = 'D:\Main Pipeline\Claude\chase-studio'
$media = 'D:\YT videos\Police Chase'
$agy   = "$env:LOCALAPPDATA\agy\bin\agy.exe"

Set-Location $repo
if (-not (Test-Path $agy)) { throw "agy.exe nahi mila: $agy" }
Write-Host "Antigravity project: chase-studio" -ForegroundColor Cyan
Write-Host "Repo : $repo"
Write-Host "Media: $media" -ForegroundColor DarkGray
& $agy --project chase-studio --add-dir $media --prompt-interactive "START-HERE-ANTIGRAVITY.md parho, phir PROGRESS.md dekh kar state confirm karo. Koi command khud chalao, mujhse mat pucho. Owner ke jawab ka intezar hai template approval (template-hooks\T13-T24.mp4) par."
