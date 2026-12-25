@echo off
cd /d "%~dp0"
set PYTHONIOENCODING=utf-8
if not exist logs mkdir logs
echo ==== %date% %time% >> logs\load_stock_info.log
python load_stock_info.py >> logs\load_stock_info.log 2>&1
set RESULT=%errorlevel%
echo exit code: %RESULT% >> logs\load_stock_info.log
exit /b %RESULT%
