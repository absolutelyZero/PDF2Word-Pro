import fitz  # PyMuPDF
from docx import Document
from docx.shared import Inches, Cm
from pdf2docx import Converter
import os
import tempfile
import numpy as np
from typing import Optional, Dict, Any, Callable

from core.ocr_engine import get_ocr_engine, reset_ocr_engine
from core.image_preprocessor import get_preprocessor
from core.ocr_result_handler import get_result_handler

def pdf_to_word_with_pdf2docx(pdf_path, output_word_path, progress_callback=None):
    """
    使用pdf2docx库将PDF转换为Word（文本模式）
    :param pdf_path: PDF文件路径
    :param output_word_path: 输出Word文件路径
    :param progress_callback: 进度回调函数，接收当前页和总页数
    :return: 转换结果
    """
    try:
        # 先获取PDF总页数
        pdf_doc = fitz.open(pdf_path)
        total_pages = len(pdf_doc)
        pdf_doc.close()

        # 创建转换器并转换
        cv = Converter(pdf_path)
        cv.convert(output_word_path, start=0, end=total_pages)
        cv.close()

        # 调用进度回调
        if progress_callback:
            progress_callback(total_pages, total_pages)

        return True
    except Exception as e:
        print(f"转换失败: {str(e)}")
        return False


def pdf_to_word_with_screenshots(pdf_path, output_word_path, dpi=300, margins=None, progress_callback=None):
    """
    将PDF每页截图并插入Word文档
    :param pdf_path: PDF文件路径
    :param output_word_path: 输出Word文件路径
    :param dpi: 图片分辨率，默认300dpi
    :param margins: 页边距设置，字典格式 {'top': 0, 'bottom': 0, 'left': 0, 'right': 0}，单位厘米
    :param progress_callback: 进度回调函数，接收当前页和总页数
    :return: 转换结果
    """
    try:
        # 打开PDF文件
        doc = fitz.open(pdf_path)
        word_doc = Document()
        total_pages = len(doc)

        # 设置页边距
        if margins is None:
            margins = {'top': 0, 'bottom': 0, 'left': 0, 'right': 0}

        sections = word_doc.sections
        for section in sections:
            section.top_margin = Cm(margins.get('top', 0))
            section.bottom_margin = Cm(margins.get('bottom', 0))
            section.left_margin = Cm(margins.get('left', 0))
            section.right_margin = Cm(margins.get('right', 0))

        # A4纸宽度为21厘米
        A4_WIDTH_CM = 21.0

        # 计算可用宽度（减去左右边距）
        available_width_cm = A4_WIDTH_CM - margins.get('left', 0) - margins.get('right', 0)
        available_width_inches = available_width_cm / 2.54  # 转换为英寸

        # 创建临时目录存储图片
        with tempfile.TemporaryDirectory() as temp_dir:
            # 遍历每一页
            for page_num in range(total_pages):
                # 渲染页面为图片
                page = doc.load_page(page_num)
                pix = page.get_pixmap(dpi=dpi)
                image_path = os.path.join(temp_dir, f"page_{page_num + 1}.png")
                pix.save(image_path)

                # 将图片插入Word文档，根据可用宽度缩放
                word_doc.add_picture(image_path, width=Inches(available_width_inches))
                # 添加段落，控制分页行为
                last_paragraph = word_doc.paragraphs[-1]
                if page_num < total_pages - 1:
                    # 使用段落格式控制分页，避免强制分页符导致的空白页
                    last_paragraph.paragraph_format.page_break_before = False
                    last_paragraph.paragraph_format.keep_with_next = False

                # 调用进度回调
                if progress_callback:
                    progress_callback(page_num + 1, total_pages)

            # 保存Word文档
            word_doc.save(output_word_path)

        return True
    except Exception as e:
        print(f"转换失败: {str(e)}")
        return False


def pdf_to_word_with_ocr(pdf_path: str,
                         output_word_path: str,
                         ocr_config: Optional[Dict[str, Any]] = None,
                         progress_callback: Optional[Callable] = None) -> bool:
    """
    使用OCR将PDF转换为Word（OCR模式）
    将PDF每页渲染为图片，使用PP-OCRv5识别文字，生成可编辑的Word文档

    :param pdf_path: PDF文件路径
    :param output_word_path: 输出Word文件路径
    :param ocr_config: OCR配置参数，包含以下选项：
        - lang: 识别语言，'ch'中文，'en'英文，默认'ch'
        - precision: 识别精度，'fast'快速，'standard'标准，'precise'精确，默认'standard'
        - enable_deskew: 是否启用倾斜校正，默认True
        - enable_denoise: 是否启用降噪，默认True
        - enable_enhance: 是否启用图像增强，默认True
        - confidence_threshold: 置信度阈值，默认0.6
        - preserve_layout: 是否保留原文档布局，默认True
        - dpi: 渲染分辨率，默认300
    :param progress_callback: 进度回调函数，接收(current_page, total_pages, stage)
    :return: 转换结果，True表示成功，False表示失败
    """
    try:
        # 默认配置
        if ocr_config is None:
            ocr_config = {}

        lang = ocr_config.get('lang', 'ch')
        precision = ocr_config.get('precision', 'standard')
        enable_deskew = ocr_config.get('enable_deskew', True)
        enable_denoise = ocr_config.get('enable_denoise', True)
        enable_enhance = ocr_config.get('enable_enhance', True)
        confidence_threshold = ocr_config.get('confidence_threshold', 0.6)
        preserve_layout = ocr_config.get('preserve_layout', True)
        dpi = ocr_config.get('dpi', 300)

        print(f"开始OCR转换: {pdf_path}")
        print(f"OCR配置: 语言={lang}, 精度={precision}, 倾斜校正={enable_deskew}, "
              f"降噪={enable_denoise}, 增强={enable_enhance}")

        # 打开PDF文件
        doc = fitz.open(pdf_path)
        total_pages = len(doc)
        print(f"PDF总页数: {total_pages}")

        # 获取OCR引擎和预处理器
        ocr_engine = get_ocr_engine(lang=lang, precision=precision)
        preprocessor = get_preprocessor()
        result_handler = get_result_handler()

        # 存储每页的识别结果
        all_pages_results = []

        # 处理每一页
        for page_num in range(total_pages):
            if progress_callback:
                progress_callback(page_num, total_pages, f"正在处理第 {page_num + 1}/{total_pages} 页...")

            print(f"\n处理第 {page_num + 1}/{total_pages} 页...")

            # 渲染页面为图片
            page = doc.load_page(page_num)
            pix = page.get_pixmap(dpi=dpi)

            # 转换为numpy数组
            img_data = np.frombuffer(pix.samples, dtype=np.uint8)
            img = img_data.reshape(pix.height, pix.width, pix.n)

            # 如果是RGBA，转换为RGB
            if img.shape[2] == 4:
                img = img[:, :, :3]

            # 图像预处理
            if progress_callback:
                progress_callback(page_num, total_pages, f"第 {page_num + 1} 页: 图像预处理...")

            preprocessed_img = preprocessor.preprocess_for_ocr(
                img,
                config={
                    'enable_deskew': enable_deskew,
                    'enable_denoise': enable_denoise,
                    'enable_enhance': enable_enhance,
                    'denoise_method': 'gaussian',
                    'enhance_method': 'clahe'
                }
            )

            # OCR识别
            if progress_callback:
                progress_callback(page_num, total_pages, f"第 {page_num + 1} 页: OCR识别...")

            ocr_results = ocr_engine.recognize_array(preprocessed_img, return_position=True)

            print(f"  识别到 {len(ocr_results)} 个文本块")

            # 添加到结果列表
            all_pages_results.append(ocr_results)

            # 更新进度
            if progress_callback:
                progress_callback(page_num + 1, total_pages, f"第 {page_num + 1} 页: 完成")

        # 关闭PDF
        doc.close()

        # 生成Word文档
        if progress_callback:
            progress_callback(total_pages, total_pages, "正在生成Word文档...")

        print("\n生成Word文档...")
        success = result_handler.create_word_document(
            all_pages_results,
            output_word_path,
            preserve_layout=preserve_layout,
            min_confidence=confidence_threshold
        )

        if success:
            print(f"OCR转换完成: {output_word_path}")
        else:
            print("生成Word文档失败")

        return success

    except Exception as e:
        print(f"OCR转换失败: {str(e)}")
        import traceback
        traceback.print_exc()
        return False
