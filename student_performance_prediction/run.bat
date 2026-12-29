@echo off
cd /d %~dp0
python -m venv venv || goto :err
call venv\Scripts\activate
pip install -r requirements.txt || goto :err
python app.py
:err
pause
