@echo off
cd /d "%~dp0app"
python -c "import pypdf" >nul 2>nul
if errorlevel 1 echo [提示] 未安裝 pypdf：PDF 文件檢查會停用，TXT / DOCX 不受影響。可執行 python -m pip install pypdf
python -X utf8 -B serve.py
if errorlevel 1 pause
