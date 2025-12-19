@echo off
echo Starting Financial App...
C:\Users\romul\miniforge3\envs\financial-app\Scripts\uvicorn.exe app.main:app --reload
pause
