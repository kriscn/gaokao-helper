@echo off
set PYTHON=F:\TraeProject\gaokao-helper\.venv\Scripts\python.exe
set SCRIPT=F:\TraeProject\gaokao-helper\scriptsuto_crawl.py

echo Installing GaokaoHelperDaily (19:30 daily)...
schtasks /CREATE /TN "GaokaoHelperDaily" /TR "%PYTHON% %SCRIPT%" /SC DAILY /ST 19:30 /F

echo Installing GaokaoHelperWeekly (Sun 2:00 weekly)...
schtasks /CREATE /TN "GaokaoHelperWeekly" /TR "%PYTHON% %SCRIPT% --full" /SC WEEKLY /D SUN /ST 02:00 /F

echo.
echo Done! Two tasks created.
pause
