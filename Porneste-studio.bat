@echo off
rem Porneste panoul studioului si deschide pagina. Inchide fereastra ca sa-l opresti.
cd /d "%~dp0"
set PYTHONUTF8=1
".venv\Scripts\python.exe" -m studio.web --open
pause
