param([Parameter(Mandatory=$true)][string]$Proj, [int]$Tries = 12, [int]$WaitSec = 90)
$ErrorActionPreference = 'Continue'
Set-Location 'D:\Main Pipeline\Claude\chase-studio'
$env:PYTHONIOENCODING = 'utf-8'
for ($i = 1; $i -le $Tries; $i++) {
    $n = (Get-ChildItem (Join-Path $Proj 'audio\vo') -Filter '*.mp3' -ErrorAction SilentlyContinue | Measure-Object).Count
    Write-Host "== voice $i blocks=$n $(Get-Date -Format HH:mm:ss)"
    $out = python tools\voice.py $Proj 2>&1 | Select-Object -Last 2
    Write-Host ($out -join ' | ')
    if (($out -join ' ') -match 'blocks') { Write-Host 'VOICE_OK'; break }
    Start-Sleep -Seconds $WaitSec
}
Write-Host 'VOICE_RETRY_DONE'
