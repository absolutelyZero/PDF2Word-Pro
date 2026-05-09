# PDF2Word Pro - PDF转Word工具

## 项目简介

PDF2Word Pro 是一个跨平台的 PDF 转 Word 工具，使用 Python + PyQt5 技术栈。支持多种转换模式，包括截图模式（保留原版式）、文本模式（可编辑文字）和 OCR 模式（识别图片中的文字）。

## 功能特性

### 转换模式

1. **截图模式** - 将 PDF 每页渲染为图片插入 Word，完全保持原始格式
2. **文本模式** - 使用 pdf2docx 提取可编辑文本
3. **OCR 模式** - 智能识别 PDF 中的图片文字，转换为可编辑 Word 文档

### OCR 功能

- 支持 **RapidOCR**（轻量快速）和 **PaddleOCR**（高精度）两种引擎
- 采用 Umi-OCR 混合模式：提取原有文本 + OCR 识别图片区域
- 自动处理页面旋转和图片旋转
- 智能排序文本块，保持正确阅读顺序

## 安装方法

### 基础安装

```bash
pip install -r requirements.txt
```

### OCR 功能安装（可选）

OCR 功能需要额外安装 OCR 引擎，选择以下任一方式：

#### 方式 1：使用安装脚本（推荐）

双击运行 `install_ocr.bat`，按提示选择要安装的引擎。

#### 方式 2：手动安装

**方案 A：TesseractOCR（推荐，无需VC++运行库）**

1. 下载并安装 Tesseract 软件：
   - 访问 https://github.com/UB-Mannheim/tesseract/wiki
   - 下载并安装（记住安装路径，如 `C:\Program Files\Tesseract-OCR`）
   - 安装中文语言包（chi_sim）

2. 将 Tesseract 添加到系统环境变量 PATH

3. 安装 Python 依赖：
```bash
pip install pytesseract Pillow
```

**方案 B：RapidOCR（快速，需要VC++运行库）**
```bash
pip install rapidocr-onnxruntime Pillow
```
注意：如果使用时出现 DLL 错误，需要安装 Visual C++ Redistributable：
https://aka.ms/vs/17/release/vc_redist.x64.exe

**方案 C：PaddleOCR（精度更高）**
```bash
pip install paddleocr paddlepaddle Pillow
```

**安装全部引擎：**
```bash
pip install pytesseract rapidocr-onnxruntime paddleocr paddlepaddle Pillow
```

## 使用方法

### 启动应用

```bash
python gui.py
```

### 基本操作

1. **添加 PDF 文件**：
   - 拖放 PDF 文件到程序窗口
   - 或点击拖放区域选择文件

2. **选择输出目录**：
   - 点击"选择输出目录"按钮设置保存位置

3. **设置转换选项**：
   - **转换模式**：选择截图模式、文本模式或 OCR 模式
   - **图片分辨率**（截图模式）：设置 DPI（100-600）
   - **页边距**（截图/OCR 模式）：设置上下左右边距
   - **OCR 引擎**（OCR 模式）：选择 RapidOCR 或 PaddleOCR

4. **开始转换**：
   - 点击"开始批量转换"按钮
   - 等待转换完成

### OCR 模式使用说明

1. 选择"文本模式"
2. 勾选"启用 OCR 识别"（需要提前安装 OCR 引擎）
3. 选择 OCR 引擎：
   - **RapidOCR**：启动快、体积小，适合常规文档
   - **PaddleOCR**：识别精度高，适合复杂文档
4. 点击"开始批量转换"

## 引擎对比

| 引擎 | 特点 | 适用场景 | 安装复杂度 |
|------|------|----------|-----------|
| TesseractOCR | 轻量、无需VC++运行库 | 常规文档、快速部署 | 中等（需单独安装软件）|
| RapidOCR | 快速、纯Python | 常规文档、追求速度 | 高（需要VC++运行库）|
| PaddleOCR | 精度高、功能全 | 复杂文档、追求准确率 | 高（体积大）|

## 项目结构

```
pdf2doc/
├── main.py              # 核心转换逻辑
├── gui.py               # PyQt5 用户界面
├── ocr_engine.py        # OCR 引擎模块
├── ocr_converter.py     # OCR 转换功能
├── requirements.txt     # Python 依赖库
├── install_ocr.bat      # OCR 引擎安装脚本
└── README.md            # 项目说明
```

## 依赖库

### 基础依赖
- PyMuPDF>=1.24.10 - PDF 处理
- python-docx==0.8.11 - Word 文档生成
- PyQt5==5.15.10 - GUI 界面
- pdf2docx>=0.5.0 - PDF 转 Word

### OCR 依赖（可选）
- Pillow>=10.0.0 - 图像处理
- rapidocr-onnxruntime>=1.3.0 - RapidOCR 引擎
- paddleocr>=2.7.0 - PaddleOCR 引擎
- paddlepaddle>=2.5.0 - PaddlePaddle 框架

## 技术特点

- **多种转换模式**：截图、文本、OCR 三种模式满足不同需求
- **Umi-OCR 混合模式**：智能提取原有文本 + OCR 识别图片区域
- **双引擎支持**：RapidOCR 和 PaddleOCR 可选
- **跨平台**：支持 Windows 和 macOS
- **用户友好**：直观的图形界面和实时进度显示
- **格式保持**：截图模式完全保持 PDF 原始格式
- **可编辑输出**：OCR 模式生成可编辑的 Word 文档

## 注意事项

1. **OCR 功能**：需要额外安装 OCR 引擎才能使用
2. **转换时间**：OCR 模式需要较长时间，请耐心等待
3. **识别精度**：OCR 识别精度受图片质量影响，建议使用清晰的 PDF
4. **内存占用**：大文件转换可能需要较多内存

## 更新日志

### 2026-05-08
- ✅ 新增 OCR 识别功能
- ✅ 支持 RapidOCR 和 PaddleOCR 双引擎
- ✅ 实现 Umi-OCR 混合模式
- ✅ 添加 OCR 引擎安装脚本

### 2026-04-08
- ✅ 初始版本发布
- ✅ 支持截图模式和文本模式
- ✅ 实现批量转换功能

## 许可证

MIT License
