@echo off
cd /d "%~dp0"
set PYTHONUTF8=1
call .venv\Scripts\activate.bat
python -m src.main >> logs\agendador.log 2>&1
exit /b %ERRORLEVEL%
