@echo off
REM Re-runs just the NHL algo, then syncs and pushes the site.
cd /d "%~dp0"
python run_all.py nhl
echo.
echo Done. Check logs\run_all_%date:~10,4%-%date:~4,2%-%date:~7,2%.log if NHL shows an error.
pause
