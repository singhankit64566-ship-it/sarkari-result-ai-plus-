@echo off
setlocal
cd /d "%~dp0"
echo SarkariPulse AI local setup
echo 1. Practice with sample notices
echo 2. Monitor real SSC, BPSC and NTA notices on this computer
echo 3. Process cloud queue (requires restricted pulse_worker login)
choice /c 123 /n /m "Choose 1, 2 or 3: "
if errorlevel 4 exit /b 1
set "MODE="
if errorlevel 2 set "MODE=--live"
if errorlevel 3 set "MODE=--managed"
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
  py -3.12 -m venv .venv 2>nul
  if errorlevel 1 (
    python -c "import sys; sys.exit(sys.version_info[:2] != (3,12))" >nul 2>&1 && python -m venv .venv
  )
  if not exist ".venv\Scripts\python.exe" (
    echo Python 3.12 was not detected. Run this command in PowerShell and restart VS Code:
    echo winget install --id Python.Python.3.12 -e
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
