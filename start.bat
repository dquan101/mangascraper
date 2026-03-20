@echo off
echo Installing dependencies...
pip install -r requirements.txt >nul 2>&1
echo Starting Manga Scraper server...
echo.
echo Open index.html in your browser to use the app.
echo Close this window to stop the server.
echo.
python -m uvicorn main:app
