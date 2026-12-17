@echo off
rem donga? – start the app (Windows). Double-click this file.
cd /d "%~dp0"

set "PY=python"
where py >nul 2>nul && set "PY=py -3"
%PY% -c "import sys; sys.exit(sys.version_info < (3, 10))" >nul 2>nul
if errorlevel 1 goto nopython

if not exist ".venv\Scripts\python.exe" (
  echo Forste gang: installerer donga? ^(tar 1-3 minutter^)...
  %PY% -m venv .venv || goto failed
  ".venv\Scripts\python.exe" -m pip install -q --upgrade pip
)
".venv\Scripts\python.exe" -m pip install -q -r requirements.txt || goto failed

echo Starter donga? - apner http://localhost:8501 i nettleseren. Lukk dette vinduet for a stoppe.
".venv\Scripts\python.exe" -m streamlit run app.py %*
goto :eof

:nopython
echo Fant ikke Python 3.10 eller nyere.
echo Installer fra https://www.python.org/downloads/ og huk av "Add python.exe to PATH".
pause
goto :eof

:failed
echo Installasjonen feilet. Se feilmeldingen over.
pause
