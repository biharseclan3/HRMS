@echo off
echo Starting Network Support 3.0 HRMS...
cd hrms_python
if not exist "hrms.db" (
    echo Initializing Database...
    python init_db.py
)
echo Database ready. Starting Server...
start chrome http://127.0.0.1:5000
python app.py
pause
