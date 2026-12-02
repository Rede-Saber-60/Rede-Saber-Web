@echo off
cd /d "%~dp0"
py -3.13 -m pip install -r requirements-web.txt
if errorlevel 1 goto erro
py -3.13 app.py
pause
exit /b
:erro
echo Verifique a instalacao do Python 3.13.
pause
