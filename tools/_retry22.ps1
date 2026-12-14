$ErrorActionPreference = 'Continue'
$proj = 'D:\YT videos\Police Chase\videos\22-ch01-r2'
Set-Location 'D:\Main Pipeline\Claude\chase-studio'
$env:PYTHONIOENCODING = 'utf-8'

for ($i = 1; $i -le 8; $i++) {
    Write-Host "== voice attempt $i $(Get-Date -Format HH:mm:ss)"
    $out = python tools\voice.py $proj 2>&1 | Select-Object -Last 2
    Write-Host ($out -join ' | ')
    if (($out -join ' ') -match 'blocks') { Write-Host 'VOICE_OK'; break }
    Start-Sleep -Seconds 120
}

for ($i = 1; $i -le 8; $i++) {
    $n = (Get-ChildItem (Join-Path $proj 'clips') -Filter 'case*_main.mp4' -ErrorAction SilentlyContinue | Measure-Object).Count
    Write-Host "== clips $n/6 attempt $i $(Get-Date -Format HH:mm:ss)"
    if ($n -ge 6) { Write-Host 'CLIPS_OK'; break }
    python tools\get_clips.py $proj --connections 16 2>&1 | Select-Object -Last 2 | ForEach-Object { Write-Host $_ }
    Start-Sleep -Seconds 60
}
Write-Host 'RETRY_DONE'
