@echo off
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
    python -m venv .venv || goto fail
)
call .venv\Scripts\activate.bat || goto fail
if not exist ".venv\installed-studio" (
    python -m pip install -r requirements.txt || goto fail
    echo ready > .venv\installed-studio
)
python manage.py migrate || goto fail
python manage.py demo || goto fail
python manage.py collectstatic --noinput || goto fail
start "RoadSense Studio AI Worker" cmd /k worker.bat
echo Open http://127.0.0.1:8012/ and create an account.
echo Keep BOTH terminal windows open. Ctrl+C in each window to stop.
start "Opening RoadSense Studio" powershell -NoProfile -Command "Start-Sleep -Seconds 3; Start-Process 'http://127.0.0.1:8012/'"
python manage.py runserver 127.0.0.1:8012 --noreload
:fail
pause
