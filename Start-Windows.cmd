@echo off
setlocal
cd /d "%~dp0"
echo SarkariPulse AI local setup
echo 1. Practice with sample notices
echo 2. Monitor real SSC and BPSC notices on this computer
choice /c 12 /n /m "Choose 1 or 2: "
if errorlevel 3 exit /b 1
set "MODE="
if errorlevel 2 set "MODE=--live"
node -e "if(parseInt(process.versions.node) < 22) process.exit(1)" >nul 2>&1
if errorlevel 1 (
  echo Install Node.js 24 with npm and run this file again.
  goto fail
)
where npm.cmd >nul 2>&1
if errorlevel 1 (
  echo npm is missing. Reinstall Node.js 24 with npm.
  goto fail
)
if not exist ".venv\Scripts\python.exe" (
  py -3.12 -m venv .venv
  if errorlevel 1 (
    echo Install Python 3.12 including the Python Launcher and run this file again.
    goto fail
  )
)
".venv\Scripts\python.exe" -m pip install --disable-pip-version-check -r requirements.txt
if errorlevel 1 goto fail
".venv\Scripts\python.exe" preview.py --open %MODE%
if errorlevel 1 goto fail
exit /b 0
:fail
echo Setup stopped. Check the message above. Do not share your reviewer token.
pause
exit /b 1
