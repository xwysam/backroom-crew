@echo off
rem Run from source. Uses the engine that BackroomCrew-Setup.exe or Hermes itself installed.
cd /d "%~dp0"
title Backroom Crew
set "HERMES_PY="
for %%r in ("%LOCALAPPDATA%\hermes" "%LOCALAPPDATA%\BackroomCrew\engine") do for /d %%a in ("%%~r\installs\*") do for /d %%b in ("%%a\environments\*") do if exist "%%b\venv\Scripts\python.exe" set "HERMES_PY=%%b\venv\Scripts\python.exe"
if not defined HERMES_PY (
  echo  The Hermes engine is not installed yet. Run BackroomCrew-Setup.exe once, then open this file again.
  pause
  exit /b 1
)
if "%~1"=="check" ( echo %HERMES_PY% & exit /b )
echo  Keep this window open while you use it. Close it to stop.
"%HERMES_PY%" -X utf8 panel.py --open
pause
