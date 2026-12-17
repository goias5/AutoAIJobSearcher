@echo off
cd /d "%~dp0"
set "PY=.runtime\Scripts\python.exe"
if exist "%PY%" (
  "%PY%" -c "import main,assist,uvicorn,selenium,reportlab" 2>nul && goto ready
)
set "PY=.venv\Scripts\python.exe"
if not exist "%PY%" py -3.11 -m venv .venv
"%PY%" -c "import main,assist,uvicorn,selenium,reportlab" 2>nul || "%PY%" -m pip install --disable-pip-version-check -r requirements.txt
if errorlevel 1 goto erro
:ready
"%PY%" -c "import os,urllib.request as u; url='http://127.0.0.1:8765/'; r=u.build_opener(u.ProxyHandler({})).open(url,timeout=2); assert b'AutoAIJobSearcher</title>' in r.read(512); os.startfile(url)" 2>nul
if not errorlevel 1 exit /b
echo Painel local em http://127.0.0.1:8765
echo Mantenha esta janela aberta. Para sair, use Ctrl+C.
"%PY%" main.py
if not errorlevel 1 exit /b
:erro
echo Verifique Python 3.11, a rede e se o painel ja esta aberto.
pause
