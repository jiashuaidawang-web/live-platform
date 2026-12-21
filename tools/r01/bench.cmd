@echo off
setlocal
set "ROOT=%~dp0..\.."
if not exist "%ROOT%\infra\r01\compose.yaml" set "ROOT=D:\Development\IDEAWorkSpace\live-platform"
if not exist "%ROOT%\infra\r01\compose.yaml" (
  echo Cannot find R01 at %ROOT%
  pause
  exit /b 1
)
where py >nul 2>&1
if errorlevel 1 (
  python "%~dp0bench.py" --root "%ROOT%" %*
) else (
  py -3 "%~dp0bench.py" --root "%ROOT%" %*
)
set "rc=%errorlevel%"
echo Exit code %rc%. Results in %ROOT%\runs\R01
pause
exit /b %rc%
