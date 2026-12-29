@echo off
cd /d "%~dp0"
python -X utf8 -B tests\test_local_stack.py -v
echo.
echo 测试结束：以上为本地全栈黑盒测试结果（B 的 url_check 简体摘要为已知缺口，会 Skip）。
pause
