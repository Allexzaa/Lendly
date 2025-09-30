@echo off
echo Installing Java for tabula-py functionality...
echo.

echo Checking if Java is already installed...
java -version >nul 2>&1
if %errorlevel% == 0 (
    echo Java is already installed!
    java -version
    pause
    exit /b 0
)

echo Java not found. Attempting to install...
echo.

echo Method 1: Trying winget...
winget install Microsoft.OpenJDK.17
if %errorlevel% == 0 (
    echo Java installed successfully via winget!
    echo Please restart your command prompt and run the app again.
    pause
    exit /b 0
)

echo.
echo Method 2: Downloading Java manually...
echo Opening Java download page in your browser...
echo Please download and install Java 17 or later from:
echo https://adoptium.net/temurin/releases/
start https://adoptium.net/temurin/releases/

echo.
echo After installing Java:
echo 1. Restart your command prompt
echo 2. Run 'java -version' to verify installation
echo 3. Run the PDF extractor app again

pause