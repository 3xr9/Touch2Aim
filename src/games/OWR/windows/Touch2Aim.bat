@echo off
setlocal
pushd "%~dp0" || exit /b 1
if not defined TOUCH2AIM_PYTHON set "TOUCH2AIM_PYTHON=python"
"%TOUCH2AIM_PYTHON%" -B "%CD%\launch.py"
set "rc=%errorlevel%"
popd
exit /b %rc%
