@echo off
REM ===================================================================
REM  figurines -- live end-to-end test, Stages 1-2
REM
REM  Double-click this file, or run it from a terminal.
REM  It installs dependencies, runs the 25 offline checks, then executes
REM  the pipeline's Section 11 block against the real fal.ai API.
REM
REM  Stage 1-2 costs cents. It STOPS at the approval gate and spends no
REM  Tripo credits. Stage 3 onward is RUN_LIVE_TEST_STAGE3.bat.
REM ===================================================================
setlocal
chcp 65001 >nul 2>&1
set PYTHONIOENCODING=utf-8
set PYTHONUTF8=1
cd /d "%~dp0"

echo.
echo === figurines live test: Stages 1-2 ===
echo working directory: %CD%
echo.

if not exist ".env" (
  echo ERROR: .env is missing. Copy .env.example to .env and add your keys.
  goto hold
)

REM --- locate a python -------------------------------------------------
set "PY="
py -3 -c "import sys" >nul 2>&1
if %ERRORLEVEL%==0 set "PY=py -3"
if defined PY goto havepy
python -c "import sys" >nul 2>&1
if %ERRORLEVEL%==0 set "PY=python"
if defined PY goto havepy
python3 -c "import sys" >nul 2>&1
if %ERRORLEVEL%==0 set "PY=python3"
:havepy

if not defined PY (
  echo ERROR: no Python found on PATH.
  echo Install Python 3.10+ from https://www.python.org/downloads/
  echo and tick "Add python.exe to PATH" during setup.
  goto hold
)

echo using: %PY%
%PY% -c "import sys;print('python', sys.version)"
echo.

echo --- installing dependencies -----------------------------------------
%PY% -m pip install --disable-pip-version-check -q -r scripts\requirements.txt
if not %ERRORLEVEL%==0 (
  echo.
  echo pip install FAILED. Check your internet connection and try again.
  goto hold
)
echo dependencies ok
echo.

echo --- offline self-test (no keys, no network, no credits) --------------
%PY% scripts\selftest.py
if not %ERRORLEVEL%==0 (
  echo.
  echo SELF-TEST FAILED. Stopping before any API call.
  goto hold
)
echo.

echo --- live run: Stages 1-2 --------------------------------------------
%PY% scripts\live_test.py --stage 12 --slug livetest -q medium -v 2

echo.
echo === finished. Full log: projects\livetest\live_log.txt ===

:hold
echo.
echo This window stays open so you can read the output.
echo Press any key to close it.
pause >nul
endlocal
