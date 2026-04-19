#!/bin/bash
# macOS 打包脚本
# 使用 PyInstaller 打包 PDF2WordPro 为 macOS 应用程序

echo -e "\033[32m========================================\033[0m"
echo -e "\033[32mPDF2WordPro - macOS打包脚本\033[0m"
echo -e "\033[32m========================================\033[0m"
echo ""

# 检查是否在 macOS 上运行
if [[ "$OSTYPE" != "darwin"* ]]; then
    echo -e "\033[33m警告: 当前不是 macOS 系统\033[0m"
    echo -e "\033[33m此脚本需要在 macOS 上运行才能正确打包\033[0m"
    echo ""
    read -p "是否继续? (y/n): " -n 1 -r
    echo
    if [[ ! $REPLY =~ ^[Yy]$ ]]; then
        exit 1
    fi
fi

# 检查是否安装了 PyInstaller
echo -e "\033[33m检查 PyInstaller...\033[0m"
if ! command -v pyinstaller &> /dev/null; then
    echo -e "\033[33m正在安装 PyInstaller...\033[0m"
    pip3 install pyinstaller
else
    echo -e "\033[32mPyInstaller 已安装\033[0m"
fi

echo ""

# 清理旧的构建文件
echo -e "\033[33m清理旧的构建文件...\033[0m"
rm -rf build dist *.spec
if [ -d "PDF2WordPro.app" ]; then
    rm -rf "PDF2WordPro.app"
fi
echo -e "\033[32m清理完成\033[0m"
echo ""

# 创建图标（如果没有的话）
if [ ! -f "icon.icns" ]; then
    echo -e "\033[33m创建默认图标...\033[0m"
    echo -e "\033[36m提示: 请将 icon.icns 文件放在项目根目录\033[0m"
    echo -e "\033[36m可以使用以下命令转换 PNG 到 ICNS:\033[0m"
    echo -e "\033[36m  sips -s format icns icon.png --out icon.icns\033[0m"
fi

echo ""

# 执行 PyInstaller 打包
echo -e "\033[33m开始打包应用程序...\033[0m"
echo -e "\033[36m这可能需要几分钟时间...\033[0m"
echo ""

ICON_PARAM=""
if [ -f "icon.icns" ]; then
    ICON_PARAM="--icon=icon.icns"
fi

pyinstaller \
    --name "PDF2WordPro" \
    --windowed \
    --onefile \
    --clean \
    --noconfirm \
    $ICON_PARAM \
    --add-data "main.py:." \
    --hidden-import fitz \
    --hidden-import docx \
    --hidden-import PyQt5 \
    --hidden-import PyQt5.QtWidgets \
    --hidden-import PyQt5.QtCore \
    --hidden-import PyQt5.QtGui \
    gui.py

echo ""

# 检查打包结果
if [ -f "dist/PDF2WordPro" ]; then
    echo -e "\033[32m========================================\033[0m"
    echo -e "\033[32m打包成功！\033[0m"
    echo -e "\033[32m========================================\033[0m"
    echo ""
    echo -e "\033[36m可执行文件位置:\033[0m"
    echo -e "  \033[37mdist/PDF2WordPro\033[0m"
    echo ""
    echo -e "\033[36m文件大小:\033[0m"
    ls -lh "dist/PDF2WordPro" | awk '{print "  " $5}'
    echo ""
    echo -e "\033[33m使用说明:\033[0m"
    echo -e "  \033[37m1. 将 dist/PDF2WordPro 复制到目标位置\033[0m"
    echo -e "  \033[37m2. 双击运行或在终端中执行 ./PDF2WordPro\033[0m"
    echo ""
    echo -e "\033[33m可选: 创建应用程序包 (.app)\033[0m"
    echo -e "  \033[37m运行以下命令创建 .app 包:\033[0m"
    echo -e "  \033[37m  pyinstaller --name \"PDF2WordPro\" --windowed --onefile --icon=icon.icns gui.py\033[0m"
    echo ""
else
    echo -e "\033[31m========================================\033[0m"
    echo -e "\033[31m打包失败！\033[0m"
    echo -e "\033[31m========================================\033[0m"
    echo ""
    echo -e "\033[33m请检查错误信息并解决问题后重试\033[0m"
fi

echo ""
read -p "按回车键退出..."
