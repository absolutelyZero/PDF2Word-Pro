@echo off
echo ========================================
echo PDF2Word Pro - Windows Build Script
echo ========================================
echo.

echo Cleaning old build files...
if exist build rmdir /s /q build
if exist dist rmdir /s /q dist
if exist *.spec del /q *.spec
echo Clean complete
echo.

echo Starting build...
echo This may take a few minutes...
echo.

REM 使用完整路径执行 PyInstaller
set PYINSTALLER_PATH=C:\Users\Administrator\.pyenv\pyenv-win\versions\3.9.12\Scripts\pyinstaller.exe

%PYINSTALLER_PATH% --name "PDF2Word Pro" --windowed --onefile --clean --noconfirm --add-data "main.py;." --add-data "icon\pdf2doc.ico;icon" --hidden-import fitz --hidden-import docx --hidden-import PyQt5 --hidden-import PyQt5.QtWidgets --hidden-import PyQt5.QtCore --hidden-import PyQt5.QtGui --icon=icon\pdf2doc.ico gui.py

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
