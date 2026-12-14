$ErrorActionPreference = 'Continue'
$proj = 'D:\YT videos\Police Chase\videos\22-ch01-r2'
Set-Location 'D:\Main Pipeline\Claude\chase-studio'
$env:PYTHONIOENCODING = 'utf-8'
$need = ([regex]::Matches((Get-Content (Join-Path $proj 'script_voice.txt') -Raw), "(?m)^\S") ).Count
Write-Host "target blocks approx: $need"
for ($i = 1; $i -le 20; $i++) {
    $n = (Get-ChildItem (Join-Path $proj 'audio\vo') -Filter '*.mp3' -ErrorAction SilentlyContinue | Measure-Object).Count
    Write-Host "== voice attempt $i at $(Get-Date -Format HH:mm:ss) blocks=$n"
    if (Test-Path (Join-Path $proj 'audio\vo\manifest.json')) { Write-Host 'MANIFEST_OK'; break }
    $out = python tools\voice.py $proj 2>&1 | Select-Object -Last 2
    Write-Host ($out -join ' | ')
    if (Test-Path (Join-Path $proj 'audio\vo\manifest.json')) { Write-Host 'MANIFEST_OK'; break }
    Start-Sleep -Seconds 90
}
Write-Host 'VOICE_RETRY_DONE'
