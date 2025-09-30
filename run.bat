@echo off
echo Installing dependencies...
pip install -r requirements.txt

echo.
echo Checking Java installation for full functionality...
java -version >nul 2>&1
if %errorlevel% neq 0 (
    echo WARNING: Java not found. Some table extraction features may be limited.
    echo Run 'install_java.bat' to install Java for full tabula-py functionality.
    echo.
    echo The app will still work with PyPDF2, pdfplumber, and camelot extraction methods.
    echo.
)

echo Starting PDF Data Extractor...
echo Open http://127.0.0.1:5000 in your browser
echo.
python app.py

pause