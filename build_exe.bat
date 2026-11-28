@echo off
chcp 65001 >nul
where python >nul 2>nul || (echo Python نصب نیست. از python.org نصب کنید و Add to PATH را بزنید & pause & exit /b)
python -m venv venv
call venv\Scripts\activate
python -m pip install --upgrade pip
pip install -r requirements.txt pyinstaller
pyinstaller --noconfirm --onedir --windowed --name FarsiVoice --uac-admin ^
  --collect-all faster_whisper --collect-all ctranslate2 --collect-all av ^
  --collect-all edge_tts --collect-all pystray --hidden-import=pystray --hidden-import=pystray._win32 --hidden-import=PIL.Image --hidden-import=PIL.ImageDraw --hidden-import=six --hidden-import=sounddevice run.py --hidden-import=farsi_voice --hidden-import=textproc
echo.
echo انجام شد: dist\FarsiVoice\FarsiVoice.exe
pause
