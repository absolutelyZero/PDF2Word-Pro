@echo off
chcp 65001 >nul
echo ========================================
echo PDF2Word Pro - OCR 引擎安装工具
echo ========================================
echo.
echo 请选择要安装的 OCR 引擎：
echo.
echo 1. TesseractOCR（推荐，轻量无需VC++运行库）
echo 2. RapidOCR（快速，需要VC++运行库）
echo 3. PaddleOCR（精度高，体积大）
echo 4. 安装全部引擎
echo 0. 退出
echo.
echo 提示：TesseractOCR 是最轻量的方案，
echo       不需要安装 Visual C++ 运行库。
echo.

set /p choice="请输入选项 (0-4): "

if "%choice%"=="1" goto install_tesseract
if "%choice%"=="2" goto install_rapid
if "%choice%"=="3" goto install_paddle
if "%choice%"=="4" goto install_all
if "%choice%"=="0" goto exit
echo 无效选项，请重新运行脚本
goto end

:install_tesseract
echo.
echo 正在安装 TesseractOCR...
echo.
echo 注意：TesseractOCR 需要单独安装 Tesseract 软件。
echo.
echo 请按以下步骤操作：
echo 1. 下载 Tesseract 安装包：
echo    https://github.com/UB-Mannheim/tesseract/wiki
echo 2. 安装时记住安装路径（如 C:\Program Files\Tesseract-OCR）
echo 3. 将安装路径添加到系统环境变量 PATH 中
echo 4. 安装中文语言包（chi_sim）
echo.
echo 安装 Python 依赖...
pip install pytesseract Pillow
if %errorlevel%==0 (
    echo.
    echo Python 依赖安装成功！
    echo 请按照上述步骤安装 Tesseract 软件本身。
) else (
    echo.
    echo 安装失败，请检查网络连接或手动运行：
    echo pip install pytesseract Pillow
)
goto end

:install_rapid
echo.
echo 正在安装 RapidOCR...
pip install rapidocr-onnxruntime Pillow
if %errorlevel%==0 (
    echo.
    echo RapidOCR 安装成功！
    echo.
    echo 注意：RapidOCR 需要 Visual C++ 运行库。
    echo 如果使用时出现 DLL 错误，请下载安装：
    echo https://aka.ms/vs/17/release/vc_redist.x64.exe
) else (
    echo.
    echo 安装失败，请检查网络连接或手动运行：
    echo pip install rapidocr-onnxruntime Pillow
)
goto end

:install_paddle
echo.
echo 正在安装 PaddleOCR...
pip install paddleocr paddlepaddle Pillow
if %errorlevel%==0 (
    echo.
    echo PaddleOCR 安装成功！
) else (
    echo.
    echo 安装失败，请检查网络连接或手动运行：
    echo pip install paddleocr paddlepaddle Pillow
)
goto end

:install_all
echo.
echo 正在安装全部 OCR 引擎...
echo.
echo 注意：这将安装所有引擎的 Python 依赖。
echo TesseractOCR 还需要单独安装 Tesseract 软件。
echo.
pip install pytesseract rapidocr-onnxruntime paddleocr paddlepaddle Pillow
if %errorlevel%==0 (
    echo.
    echo Python 依赖安装成功！
    echo.
    echo 提示：
    echo 1. TesseractOCR 需要单独安装 Tesseract 软件
echo    https://github.com/UB-Mannheim/tesseract/wiki
echo 2. RapidOCR 可能需要 Visual C++ 运行库
echo    https://aka.ms/vs/17/release/vc_redist.x64.exe
) else (
    echo.
    echo 安装失败，请检查网络连接
)
goto end

:exit
echo 已取消安装

:end
echo.
echo ========================================
echo 安装完成提示
echo ========================================
echo.
echo 各引擎特点：
echo - TesseractOCR：轻量，无需VC++运行库，需单独安装软件
echo - RapidOCR：快速，需要VC++运行库
echo - PaddleOCR：高精度，体积较大
echo.
echo 按任意键退出...
pause >nul
