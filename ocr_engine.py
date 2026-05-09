"""
OCR 引擎模块
支持 RapidOCR 和 PaddleOCR 两种引擎
参考 Umi-OCR 的混合模式实现
"""

import os
import sys
import io
import math
import tempfile
from abc import ABC, abstractmethod
from typing import List, Dict, Tuple, Optional
from dataclasses import dataclass
from PIL import Image
import fitz  # PyMuPDF


@dataclass
class OCRResult:
    """OCR 识别结果"""
    text: str
    box: List[List[float]]  # 四个角的坐标 [[x1,y1], [x2,y2], [x3,y3], [x4,y4]]
    score: float  # 置信度


class OCREngine(ABC):
    """OCR 引擎抽象基类"""
    
    @abstractmethod
    def recognize(self, image_bytes: bytes) -> List[OCRResult]:
        """
        识别图片中的文字
        :param image_bytes: 图片字节数据
        :return: OCR 结果列表
        """
        pass
    
    @abstractmethod
    def get_name(self) -> str:
        """获取引擎名称"""
        pass
    
    @abstractmethod
    def is_available(self) -> bool:
        """检查引擎是否可用"""
        pass


class RapidOCREngine(OCREngine):
    """RapidOCR 引擎实现"""
    
    def __init__(self):
        self.engine = None
        self.error_msg = ""
        self._init_engine()
    
    def _init_engine(self):
        """初始化 RapidOCR 引擎"""
        try:
            from rapidocr_onnxruntime import RapidOCR
            self.engine = RapidOCR()
        except ImportError as e:
            self.engine = None
            self.error_msg = f"RapidOCR 未安装: {str(e)}"
        except Exception as e:
            self.engine = None
            self.error_msg = f"RapidOCR 初始化失败: {str(e)}"
    
    def get_name(self) -> str:
        return "RapidOCR"
    
    def is_available(self) -> bool:
        return self.engine is not None
    
    def recognize(self, image_bytes: bytes) -> List[OCRResult]:
        """
        使用 RapidOCR 识别图片
        """
        if not self.is_available():
            raise RuntimeError("RapidOCR 引擎未初始化")
        
        try:
            # 将字节转换为 PIL Image
            image = Image.open(io.BytesIO(image_bytes))
            
            # 调用 RapidOCR 进行识别
            result, elapse = self.engine(image)
            
            ocr_results = []
            if result:
                for item in result:
                    # RapidOCR 返回格式: [box, text, score]
                    box = item[0]  # 四个角的坐标
                    text = item[1]  # 识别文本
                    score = item[2]  # 置信度
                    
                    ocr_results.append(OCRResult(
                        text=text,
                        box=box,
                        score=score
                    ))
            
            return ocr_results
        except Exception as e:
            print(f"RapidOCR 识别失败: {str(e)}")
            return []


class TesseractOCREngine(OCREngine):
    """Tesseract OCR 引擎实现 - 轻量级方案"""
    
    def __init__(self, lang: str = 'chi_sim+eng'):
        self.engine = None
        self.lang = lang
        self.error_msg = ""
        self._init_engine()
    
    def _init_engine(self):
        """初始化 Tesseract OCR 引擎"""
        try:
            import pytesseract
            from PIL import Image
            # 测试 Tesseract 是否可用
            pytesseract.get_tesseract_version()
            self.engine = pytesseract
        except ImportError as e:
            self.engine = None
            self.error_msg = f"pytesseract 未安装: {str(e)}"
        except Exception as e:
            self.engine = None
            self.error_msg = f"Tesseract 初始化失败: {str(e)}"
    
    def get_name(self) -> str:
        return "TesseractOCR"
    
    def is_available(self) -> bool:
        return self.engine is not None
    
    def recognize(self, image_bytes: bytes) -> List[OCRResult]:
        """
        使用 Tesseract OCR 识别图片
        """
        if not self.is_available():
            raise RuntimeError("Tesseract OCR 引擎未初始化")
        
        try:
            # 将字节转换为 PIL Image
            image = Image.open(io.BytesIO(image_bytes))
            
            # 获取图片尺寸
            width, height = image.size
            
            # 使用 Tesseract 进行识别，获取详细数据
            data = self.engine.image_to_data(
                image,
                lang=self.lang,
                output_type=self.engine.Output.DICT
            )
            
            ocr_results = []
            n_boxes = len(data['text'])
            
            for i in range(n_boxes):
                text = data['text'][i].strip()
                conf = int(data['conf'][i])
                
                # 跳过空文本和低置信度的结果
                if not text or conf < 30:
                    continue
                
                # 获取边界框坐标
                x = data['left'][i]
                y = data['top'][i]
                w = data['width'][i]
                h = data['height'][i]
                
                # 构建四个角的坐标
                box = [
                    [x, y],
                    [x + w, y],
                    [x + w, y + h],
                    [x, y + h]
                ]
                
                # 置信度转换为 0-1 范围
                score = conf / 100.0
                
                ocr_results.append(OCRResult(
                    text=text,
                    box=box,
                    score=score
                ))
            
            return ocr_results
        except Exception as e:
            print(f"Tesseract OCR 识别失败: {str(e)}")
            return []


class PaddleOCREngine(OCREngine):
    """PaddleOCR 引擎实现"""
    
    def __init__(self, use_gpu: bool = False):
        self.engine = None
        self.use_gpu = use_gpu
        self.error_msg = ""
        self._init_engine()
    
    def _init_engine(self):
        """初始化 PaddleOCR 引擎"""
        try:
            from paddleocr import PaddleOCR
            self.engine = PaddleOCR(
                use_angle_cls=True,
                lang='ch',
                use_gpu=self.use_gpu,
                show_log=False
            )
        except ImportError as e:
            self.engine = None
            self.error_msg = f"PaddleOCR 未安装: {str(e)}"
        except Exception as e:
            self.engine = None
            self.error_msg = f"PaddleOCR 初始化失败: {str(e)}"
    
    def get_name(self) -> str:
        return "PaddleOCR"
    
    def is_available(self) -> bool:
        return self.engine is not None
    
    def recognize(self, image_bytes: bytes) -> List[OCRResult]:
        """
        使用 PaddleOCR 识别图片
        """
        if not self.is_available():
            raise RuntimeError("PaddleOCR 引擎未初始化")
        
        try:
            # 创建临时文件保存图片
            with tempfile.NamedTemporaryFile(suffix='.png', delete=False) as tmp:
                tmp.write(image_bytes)
                tmp_path = tmp.name
            
            try:
                # 调用 PaddleOCR 进行识别
                result = self.engine.ocr(tmp_path, cls=True)
                
                ocr_results = []
                if result and result[0]:
                    for line in result[0]:
                        # PaddleOCR 返回格式: [box, (text, score)]
                        box = line[0]  # 四个角的坐标
                        text = line[1][0]  # 识别文本
                        score = line[1][1]  # 置信度
                        
                        ocr_results.append(OCRResult(
                            text=text,
                            box=box,
                            score=score
                        ))
                
                return ocr_results
            finally:
                # 清理临时文件
                if os.path.exists(tmp_path):
                    os.remove(tmp_path)
        except Exception as e:
            print(f"PaddleOCR 识别失败: {str(e)}")
            return []


class OCREngineFactory:
    """OCR 引擎工厂类"""
    
    _engines = {}
    
    @classmethod
    def get_engine(cls, engine_name: str) -> Optional[OCREngine]:
        """
        获取指定名称的 OCR 引擎
        :param engine_name: 引擎名称 ('rapidocr', 'paddleocr', 或 'tesseract')
        :return: OCR 引擎实例
        """
        engine_name = engine_name.lower()
        
        if engine_name not in cls._engines:
            if engine_name == 'rapidocr':
                cls._engines[engine_name] = RapidOCREngine()
            elif engine_name == 'paddleocr':
                cls._engines[engine_name] = PaddleOCREngine()
            elif engine_name == 'tesseract':
                cls._engines[engine_name] = TesseractOCREngine()
            else:
                return None
        
        return cls._engines[engine_name]
    
    @classmethod
    def get_available_engines(cls) -> List[str]:
        """
        获取所有可用的 OCR 引擎名称列表
        """
        available = []
        
        # 检查 TesseractOCR (轻量级，优先推荐)
        tesseract_engine = cls.get_engine('tesseract')
        if tesseract_engine and tesseract_engine.is_available():
            available.append('TesseractOCR')
        
        # 检查 RapidOCR
        rapid_engine = cls.get_engine('rapidocr')
        if rapid_engine and rapid_engine.is_available():
            available.append('RapidOCR')
        
        # 检查 PaddleOCR
        paddle_engine = cls.get_engine('paddleocr')
        if paddle_engine and paddle_engine.is_available():
            available.append('PaddleOCR')
        
        return available
    
    @classmethod
    def has_available_engine(cls) -> bool:
        """检查是否有可用的 OCR 引擎"""
        return len(cls.get_available_engines()) > 0


def transform_to_rotation(matrix):
    """
    从变换矩阵中提取角度值，返回 0~359 整数
    参考 Umi-OCR 的实现
    """
    a, b, c, d, _, _ = matrix
    
    # 处理缩放和反射
    scale = math.sqrt(a**2 + b**2)
    if scale < 1e-6:
        return 0
    
    # 归一化以消除缩放影响
    cos_theta = a / scale
    sin_theta = b / scale
    
    # 检查反射
    determinant = a * d - b * c
    if determinant < 0:
        cos_theta = -cos_theta
    
    theta_rad = math.atan2(sin_theta, cos_theta)
    theta_deg = math.degrees(theta_rad)
    rounded_deg = round(theta_deg) % 360
    
    return rounded_deg


class PDFOCRProcessor:
    """
    PDF OCR 处理器
    实现 Umi-OCR 的混合模式：提取原有文本 + OCR 图片区域
    """
    
    def __init__(self, engine: OCREngine, min_size: int = 1080):
        """
        初始化处理器
        :param engine: OCR 引擎实例
        :param min_size: 最小渲染分辨率
        """
        self.engine = engine
        self.min_size = min_size
    
    def process_page(self, page: fitz.Page, extraction_mode: str = 'mixed') -> List[OCRResult]:
        """
        处理 PDF 页面，提取文本
        :param page: PyMuPDF 页面对象
        :param extraction_mode: 提取模式 ('mixed', 'fullPage', 'imageOnly', 'textOnly')
        :return: OCR 结果列表
        """
        if not self.engine or not self.engine.is_available():
            raise RuntimeError("OCR 引擎未初始化")
        
        results = []
        page_rotation = page.rotation
        
        if extraction_mode == 'fullPage':
            # 整页强制 OCR 模式
            results = self._process_full_page(page)
        else:
            # 获取页面元素
            blocks = page.get_text("dict", clip=fitz.INFINITE_RECT)["blocks"]
            
            for block in blocks:
                # 处理图片块
                if block["type"] == 1 and extraction_mode in ['imageOnly', 'mixed']:
                    ocr_results = self._process_image_block(block, page_rotation)
                    results.extend(ocr_results)
                
                # 处理文本块
                elif block["type"] == 0 and extraction_mode in ['textOnly', 'mixed']:
                    text_results = self._process_text_block(block, page_rotation, page)
                    results.extend(text_results)
        
        return results
    
    def _process_full_page(self, page: fitz.Page) -> List[OCRResult]:
        """处理整页 OCR"""
        rect = page.rect
        w, h = abs(rect[2] - rect[0]), abs(rect[3] - rect[1])
        m = min(w, h)
        
        # 如果页面太小，增加放大系数
        if m < self.min_size:
            zoom = self.min_size / max(m, 1)
            matrix = fitz.Matrix(zoom, zoom)
        else:
            zoom = 1
            matrix = fitz.Identity
        
        # 渲染页面为图片
        pix = page.get_pixmap(matrix=matrix)
        image_bytes = pix.tobytes("png")
        
        # OCR 识别
        ocr_results = self.engine.recognize(image_bytes)
        
        # 坐标转换（从图片坐标系到页面坐标系）
        scale = 1 / zoom
        for result in ocr_results:
            for i in range(4):
                result.box[i][0] *= scale
                result.box[i][1] *= scale
        
        return ocr_results
    
    def _process_image_block(self, block: dict, page_rotation: float) -> List[OCRResult]:
        """处理图片块"""
        try:
            # 提取图片信息
            transform = block["transform"]
            img_rotation = transform_to_rotation(transform)
            abs_rotation = round(page_rotation + img_rotation) % 360
            
            image_bytes = block["image"]
            bbox = block["bbox"]
            
            # 计算缩放比例
            w1, h1 = bbox[2] - bbox[0], bbox[3] - bbox[1]
            w2, h2 = block["width"], block["height"]
            
            if w2 <= 0 or h2 <= 0:
                return []
            
            scale_w = w1 / w2
            scale_h = h1 / h2
            
            # 处理旋转
            if abs_rotation != 0:
                image = Image.open(io.BytesIO(image_bytes))
                # PDF 旋转是顺时针，需要逆时针旋转图片
                image = image.rotate(-abs_rotation, expand=True)
                
                buffered = io.BytesIO()
                image.save(buffered, format="PNG")
                image_bytes = buffered.getvalue()
            
            # OCR 识别
            ocr_results = self.engine.recognize(image_bytes)
            
            # 坐标转换
            x, y = bbox[0], bbox[1]
            for result in ocr_results:
                for i in range(4):
                    result.box[i][0] = result.box[i][0] * scale_w + x
                    result.box[i][1] = result.box[i][1] * scale_h + y
            
            return ocr_results
        except Exception as e:
            print(f"处理图片块失败: {str(e)}")
            return []
    
    def _process_text_block(self, block: dict, page_rotation: float, page: fitz.Page) -> List[OCRResult]:
        """处理文本块"""
        results = []
        
        for line in block["lines"]:
            # 拼接该行所有子文本块的内容
            text = ""
            for span in line["spans"]:
                text += span["text"]
            
            if not text.strip():
                continue
            
            # 获取该行的包围盒
            b = line["bbox"]
            
            if page_rotation == 0:
                # 页面没有旋转，直接提取
                box = [
                    [b[0], b[1]],
                    [b[2], b[1]],
                    [b[2], b[3]],
                    [b[0], b[3]],
                ]
            else:
                # 页面有旋转，使用旋转矩阵消除旋转
                rotation_matrix = page.rotation_matrix
                b01 = fitz.Point(b[0], b[1]) * rotation_matrix
                b23 = fitz.Point(b[2], b[3]) * rotation_matrix
                
                x0 = min(b01.x, b23.x)
                x1 = max(b01.x, b23.x)
                y0 = min(b01.y, b23.y)
                y1 = max(b01.y, b23.y)
                
                box = [
                    [x0, y0],
                    [x1, y0],
                    [x1, y1],
                    [x0, y1],
                ]
            
            results.append(OCRResult(
                text=text,
                box=box,
                score=1.0  # 直接提取的文本置信度设为 1.0
            ))
        
        return results


def process_pdf_with_ocr(pdf_path: str, engine_name: str = 'rapidocr', 
                         extraction_mode: str = 'mixed',
                         progress_callback=None) -> Dict[int, List[OCRResult]]:
    """
    处理 PDF 文件，使用 OCR 提取文本
    :param pdf_path: PDF 文件路径
    :param engine_name: OCR 引擎名称
    :param extraction_mode: 提取模式
    :param progress_callback: 进度回调函数
    :return: 字典，键为页码（从1开始），值为该页的 OCR 结果列表
    """
    # 获取 OCR 引擎
    engine = OCREngineFactory.get_engine(engine_name)
    if not engine or not engine.is_available():
        raise RuntimeError(f"OCR 引擎 {engine_name} 不可用")
    
    # 创建处理器
    processor = PDFOCRProcessor(engine)
    
    # 打开 PDF
    doc = fitz.open(pdf_path)
    total_pages = len(doc)
    
    results = {}
    
    try:
        for page_num in range(total_pages):
            page = doc[page_num]
            
            # 处理页面
            page_results = processor.process_page(page, extraction_mode)
            results[page_num + 1] = page_results  # 页码从1开始
            
            # 调用进度回调
            if progress_callback:
                progress_callback(page_num + 1, total_pages)
    finally:
        doc.close()
    
    return results
