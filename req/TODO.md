# PDF2Word Pro 功能开发记录

## 已完成功能

### 1. OCR 识别功能 ✅
**实现时间**: 2026-05-08

#### 功能描述
实现了基于 Umi-OCR 混合模式的 PDF OCR 识别功能，支持从 PDF 中的图片提取文字并转换为可编辑的 Word 文档。

#### 技术实现
- **OCR 引擎模块** (`ocr_engine.py`):
  - 支持 RapidOCR 和 PaddleOCR 两种引擎
  - 实现了 Umi-OCR 的混合模式：提取原有文本 + OCR 图片区域
  - 支持四种提取模式：mixed、fullPage、imageOnly、textOnly
  - 自动处理页面旋转和图片旋转
  - 坐标转换系统（图片坐标系 → 页面坐标系）

- **OCR 转换模块** (`ocr_converter.py`):
  - OCR 结果排序算法（按阅读顺序）
  - 文本块合并和段落重建
  - Word 文档生成
  - 支持页边距设置

- **GUI 界面修改** (`gui.py`):
  - 添加 OCR 启用复选框（仅文本模式可用）
  - 添加 OCR 引擎选择下拉框
  - 设置保存和加载功能
  - 集成到批量转换工作流

#### 使用方式
1. 选择"文本模式"
2. 勾选"启用OCR识别"（需要安装 OCR 引擎）
3. 选择 OCR 引擎（RapidOCR 或 PaddleOCR）
4. 开始转换

#### 依赖库
```
Pillow>=10.0.0
rapidocr-onnxruntime>=1.3.0
paddleocr>=2.7.0
paddlepaddle>=2.5.0
```

#### 引擎对比
| 引擎 | 特点 | 适用场景 |
|------|------|----------|
| RapidOCR | 轻量、快速、易部署 | 常规文档、追求速度 |
| PaddleOCR | 精度高、功能全 | 复杂文档、追求准确率 |

---

## 待开发功能

### 1. 双层PDF
**状态**: 待开发
**描述**: 生成双层可搜索 PDF（图片层 + 透明文字层）

