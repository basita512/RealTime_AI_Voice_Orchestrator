@echo off
echo Installing dependencies using uv...

REM Install uv if not present (optional, but good for self-contained setup)
pip install uv

cd backend
uv venv
call .venv\Scripts\activate

echo Installing dependencies from pyproject.toml...
uv sync

echo.
echo Setup complete.
echo.
echo Make sure to set your .env file before running!
pause
