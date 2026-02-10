@echo off
setlocal

if not exist .venv (
  python -m venv .venv
)

call .venv\Scripts\activate
python -m pip install --upgrade pip
pip install -r requirements.txt pyinstaller

pyinstaller --noconfirm --onefile --name excel-auto-clipboard excel_auto_clipboard.py

echo.
echo Build complete: dist\excel-auto-clipboard.exe
pause
