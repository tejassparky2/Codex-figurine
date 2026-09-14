@echo off
REM ===================================================================
REM  figurines -- live end-to-end test, Stages 3-6
REM
REM  *** THIS SPENDS TRIPO CREDITS (~35 per model) ***
REM
REM  It refuses to run unless projects\livetest\approved\ contains the
REM  render you chose from review.pdf. That gate is the point: copy the
REM  approved PNG in first.
REM ===================================================================
setlocal
chcp 65001 >nul 2>&1
set PYTHONIOENCODING=utf-8
set PYTHONUTF8=1
cd /d "%~dp0"

echo.
echo === figurines live test: Stages 3-6  (SPENDS CREDITS) ===
echo.

set "PY="
py -3 -c "import sys" >nul 2>&1
if %ERRORLEVEL%==0 set "PY=py -3"
if defined PY goto havepy
python -c "import sys" >nul 2>&1
if %ERRORLEVEL%==0 set "PY=python"
:havepy
if not defined PY (
  echo ERROR: no Python found on PATH.
  goto hold
)

if not exist "projects\livetest\approved" (
  echo projects\livetest\approved does not exist yet.
  echo.
  echo Open projects\livetest\review.pdf, pick the option you want, and copy
  echo that PNG from projects\livetest\renders_fixed\ into an "approved"
  echo folder next to it. Then run this again.
  goto hold
)

%PY% scripts\live_test.py --stage 3456 --slug livetest --height 120

echo.
echo === finished. Full log: projects\livetest\live_log.txt ===

:hold
echo.
echo Press any key to close.
pause >nul
endlocal
