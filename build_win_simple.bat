@echo off
echo ========================================
echo PDF2Word Pro - Windows Build Script
echo ========================================
echo.

echo Cleaning old build files...
if exist build rmdir /s /q build
if exist dist rmdir /s /q dist
echo Clean complete
echo.

echo Starting build...
echo This may take a few minutes...
echo.

REM 使用完整路径执行 PyInstaller
set PYINSTALLER_PATH=E:\tools\python3.14.4\Scripts\pyinstaller.exe

%PYINSTALLER_PATH% --clean --noconfirm "PDF2Word Pro.spec"

echo.
if exist "dist\PDF2Word Pro.exe" (
    echo ========================================
    echo Build Success!
    echo ========================================
    echo.
    echo Output: dist\PDF2Word Pro.exe
) else (
    echo Build Failed!
)

echo.
pause
