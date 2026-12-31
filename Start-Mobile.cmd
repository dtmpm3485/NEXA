@echo off
cd /d "%~dp0"
python -I mobile\serve.py --lan
pause
