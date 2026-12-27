@echo off
setlocal
pushd "%~dp0" || exit /b 1
where py >nul 2>&1
if errorlevel 1 (
    python install.py install
) else (
    py -3 install.py install
)
set "result=%errorlevel%"
popd
if not "%result%"=="0" echo Setup failed. Check Python 3.11+ and Git. See docs\setup.md for help.
if /i not "%~1"=="--no-pause" pause
exit /b %result%
