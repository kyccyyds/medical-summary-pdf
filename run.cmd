@echo off
setlocal
cd /d "%~dp0"
where py >nul 2>nul
if errorlevel 1 (
    python scripts\generate_from_json.py --input examples\demo_intake.json %*
) else (
    py -3 scripts\generate_from_json.py --input examples\demo_intake.json %*
)
set "RESULT=%errorlevel%"
echo.
pause
exit /b %RESULT%
