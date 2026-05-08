import fitz  # PyMuPDF
from docx import Document
from docx.shared import Inches, Cm
from pdf2docx import Converter
import os
import tempfile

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
