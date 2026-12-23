@echo off
uv run --project "%~dp0." python "%~dp0main.py"
if errorlevel 1 pause
