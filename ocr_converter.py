"""
OCR 转换模块
将 OCR 结果转换为 Word 文档
"""

import os
from typing import Dict, List, Optional
from docx import Document
from docx.shared import Pt, Inches, Cm
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
import fitz  # PyMuPDF

from ocr_engine import process_pdf_with_ocr, OCRResult, OCREngineFactory


def sort_ocr_results(results: List[OCRResult]) -> List[OCRResult]:
    """
    对 OCR 结果进行排序，按照阅读顺序（从上到下，从左到右）
    :param results: OCR 结果列表
    :return: 排序后的结果列表
    """
    if not results:
        return []
    
    # 计算每个文本块的中心点 y 坐标
    def get_center_y(result: OCRResult) -> float:
        """获取文本块的中心 y 坐标"""
        return sum(point[1] for point in result.box) / 4
    
    def get_center_x(result: OCRResult) -> float:
        """获取文本块的中心 x 坐标"""
        return sum(point[0] for point in result.box) / 4
    
    # 先按 y 坐标分组（同一行的文本）
    # 使用聚类算法将 y 坐标相近的文本归为一行
    line_threshold = 20  # 行间距阈值
    
    # 按 y 坐标排序
    sorted_by_y = sorted(results, key=get_center_y)
    
    # 分组为行
    lines = []
    current_line = [sorted_by_y[0]]
    current_y = get_center_y(sorted_by_y[0])
    
    for result in sorted_by_y[1:]:
        y = get_center_y(result)
        if abs(y - current_y) < line_threshold:
            current_line.append(result)
        else:
            # 对当前行按 x 坐标排序
            current_line.sort(key=get_center_x)
            lines.append(current_line)
            current_line = [result]
            current_y = y
    
    # 添加最后一行
    if current_line:
        current_line.sort(key=get_center_x)
        lines.append(current_line)
    
    # 合并所有行
    sorted_results = []
    for line in lines:
        sorted_results.extend(line)
    
    return sorted_results


def results_to_text(results: List[OCRResult]) -> str:
    """
    将 OCR 结果转换为文本字符串
    :param results: OCR 结果列表
    :return: 文本字符串
    """
    if not results:
        return ""
    
    # 对结果进行排序
    sorted_results = sort_ocr_results(results)
    
    # 构建文本
    lines = []
    current_line = []
    last_y = None
    line_threshold = 20
    
    for result in sorted_results:
        # 计算当前文本块的中心 y 坐标
        center_y = sum(point[1] for point in result.box) / 4
        
        # 如果 y 坐标变化较大，认为是新行
        if last_y is not None and abs(center_y - last_y) > line_threshold:
            if current_line:
                lines.append(" ".join(current_line))
                current_line = []
        
        current_line.append(result.text)
        last_y = center_y
    
    # 添加最后一行
    if current_line:
        lines.append(" ".join(current_line))
    
    return "\n".join(lines)


def create_word_from_ocr_results(
    ocr_results_by_page: Dict[int, List[OCRResult]],
    output_path: str,
    margins: Optional[Dict[str, int]] = None
) -> bool:
    """
    从 OCR 结果创建 Word 文档
    :param ocr_results_by_page: 每页的 OCR 结果字典
    :param output_path: 输出 Word 文件路径
    :param margins: 页边距设置
    :return: 是否成功
    """
    try:
        doc = Document()
        
        # 设置页边距
        if margins is None:
            margins = {'top': 2, 'bottom': 2, 'left': 2, 'right': 2}
        
        sections = doc.sections
        for section in sections:
            section.top_margin = Cm(margins.get('top', 2))
            section.bottom_margin = Cm(margins.get('bottom', 2))
            section.left_margin = Cm(margins.get('left', 2))
            section.right_margin = Cm(margins.get('right', 2))
        
        # 设置默认字体
        style = doc.styles['Normal']
        style.font.name = '宋体'
        style._element.rPr.rFonts.set(qn('w:eastAsia'), '宋体')
        style.font.size = Pt(12)
        
        # 按页码排序
        sorted_pages = sorted(ocr_results_by_page.keys())
        
        for i, page_num in enumerate(sorted_pages):
            results = ocr_results_by_page[page_num]
            
            if results:
                # 将 OCR 结果转换为文本
                text = results_to_text(results)
                
                # 添加段落
                paragraphs = text.split('\n')
                for para_text in paragraphs:
                    if para_text.strip():
                        para = doc.add_paragraph(para_text.strip())
                        para.paragraph_format.space_after = Pt(6)
            
            # 如果不是最后一页，添加分页符
            if i < len(sorted_pages) - 1:
                doc.add_page_break()
        
        # 保存文档
        doc.save(output_path)
        return True
        
    except Exception as e:
        print(f"创建 Word 文档失败: {str(e)}")
        return False


def pdf_to_word_with_ocr(
    pdf_path: str,
    output_word_path: str,
    engine_name: str = 'rapidocr',
    extraction_mode: str = 'mixed',
    margins: Optional[Dict[str, int]] = None,
    progress_callback=None
) -> bool:
    """
    使用 OCR 将 PDF 转换为 Word
    :param pdf_path: PDF 文件路径
    :param output_word_path: 输出 Word 文件路径
    :param engine_name: OCR 引擎名称
    :param extraction_mode: 提取模式 ('mixed', 'fullPage', 'imageOnly', 'textOnly')
    :param margins: 页边距设置
    :param progress_callback: 进度回调函数
    :return: 是否成功
    """
    try:
        # 检查 OCR 引擎是否可用
        if not OCREngineFactory.has_available_engine():
            print("没有可用的 OCR 引擎")
            return False
        
        # 使用 OCR 处理 PDF
        ocr_results = process_pdf_with_ocr(
            pdf_path=pdf_path,
            engine_name=engine_name,
            extraction_mode=extraction_mode,
            progress_callback=progress_callback
        )
        
        if not ocr_results:
            print("OCR 识别结果为空")
            return False
        
        # 创建 Word 文档
        success = create_word_from_ocr_results(
            ocr_results_by_page=ocr_results,
            output_path=output_word_path,
            margins=margins
        )
        
        return success
        
    except Exception as e:
        print(f"OCR 转换失败: {str(e)}")
        return False


def get_ocr_engine_info() -> Dict[str, any]:
    """
    获取 OCR 引擎信息
    :return: 引擎信息字典
    """
    available_engines = OCREngineFactory.get_available_engines()
    
    # 收集错误信息
    errors = {}
    
    # 检查 TesseractOCR
    tesseract_engine = OCREngineFactory.get_engine('tesseract')
    if tesseract_engine and not tesseract_engine.is_available() and tesseract_engine.error_msg:
        errors['TesseractOCR'] = tesseract_engine.error_msg
    
    # 检查 RapidOCR
    rapid_engine = OCREngineFactory.get_engine('rapidocr')
    if rapid_engine and not rapid_engine.is_available() and rapid_engine.error_msg:
        errors['RapidOCR'] = rapid_engine.error_msg
    
    # 检查 PaddleOCR
    paddle_engine = OCREngineFactory.get_engine('paddleocr')
    if paddle_engine and not paddle_engine.is_available() and paddle_engine.error_msg:
        errors['PaddleOCR'] = paddle_engine.error_msg
    
    return {
        'available': available_engines,
        'has_engine': len(available_engines) > 0,
        'default_engine': available_engines[0] if available_engines else None,
        'errors': errors
    }
