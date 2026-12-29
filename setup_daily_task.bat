@echo off
chcp 65001 >nul
set "REPO=%~dp0"
if "%REPO:~-1%"=="\" set "REPO=%REPO:~0,-1%"

echo Setting up ChaseStudio-DailyDesk (Daily 8:00 AM automatic fresh-cases refresh)...
echo Repo folder: %REPO%

(
echo @echo off
echo chcp 65001 ^>nul
echo cd /d "%REPO%"
echo python -X utf8 "%REPO%\tools\daily_refresh.py" --days 14 ^> "%REPO%\library\daily_refresh_last.log" 2^>^&1
) > "%REPO%\tools\run_daily_refresh.bat"

(
echo Set sh = CreateObject("WScript.Shell"^)
echo sh.Run "cmd /c """"%REPO%\tools\run_daily_refresh.bat""""", 0, True
) > "%REPO%\tools\run_daily_refresh.vbs"

powershell -NoProfile -Command "$action = New-ScheduledTaskAction -Execute 'wscript.exe' -Argument '//B //Nologo \"%REPO%\tools\run_daily_refresh.vbs\"' -WorkingDirectory '%REPO%'; $trigger = New-ScheduledTaskTrigger -Daily -At 8:00AM; $settings = New-ScheduledTaskSettingsSet -StartWhenAvailable -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -ExecutionTimeLimit (New-TimeSpan -Hours 1); Register-ScheduledTask -TaskName 'ChaseStudio-DailyDesk' -Action $action -Trigger $trigger -Settings $settings -Description 'Daily automatic fresh police-chase scan, index re-score, dedupe, audit & FRESH-CASES-REPORT.md' -Force | Format-Table TaskName, State -AutoSize"

echo.
echo DONE! ChaseStudio-DailyDesk will run silently every day at 8:00 AM.
echo To run a fresh scan right now: python -X utf8 tools\daily_refresh.py --days 14
pause
