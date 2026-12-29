@echo off
cd /d "%~dp0app"
python -X utf8 -B serve.py
if errorlevel 1 pause
