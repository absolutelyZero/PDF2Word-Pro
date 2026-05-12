"""
OCR引擎模块
封装PP-OCRv5模型，提供文字识别接口
"""

import os
import logging
from typing import List, Tuple, Optional, Dict, Any
from PIL import Image
import numpy as np

# 配置日志
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class OCREngine:
    """
    OCR引擎类
    封装PaddleOCR，提供统一的文字识别接口
    """

    def __init__(self,
                 lang: str = 'ch',
                 use_angle_cls: bool = True,
                 det_db_thresh: float = 0.3,
                 det_db_box_thresh: float = 0.5,
                 rec_batch_num: int = 6,
                 max_text_length: int = 25,
                 use_gpu: bool = False,
                 precision: str = 'standard'):
        """
        初始化OCR引擎

        :param lang: 识别语言，'ch'为中文，'en'为英文
        :param use_angle_cls: 是否启用方向分类器
        :param det_db_thresh: 检测阈值
        :param det_db_box_thresh: 检测框阈值
        :param rec_batch_num: 识别batch大小
        :param max_text_length: 最大文本长度
        :param use_gpu: 是否使用GPU
        :param precision: 识别精度，'fast'快速，'standard'标准，'precise'精确
        """
        self.lang = lang
        self.use_angle_cls = use_angle_cls
        self.use_gpu = use_gpu
        self.precision = precision
        self.ocr = None

        # 根据精度调整参数
        if precision == 'fast':
            self.det_db_thresh = 0.4
            self.det_db_box_thresh = 0.6
            self.rec_batch_num = 10
        elif precision == 'precise':
            self.det_db_thresh = 0.2
            self.det_db_box_thresh = 0.4
            self.rec_batch_num = 4
        else:  # standard
            self.det_db_thresh = det_db_thresh
            self.det_db_box_thresh = det_db_box_thresh
            self.rec_batch_num = rec_batch_num

        self.max_text_length = max_text_length

        # 初始化OCR引擎
        self._init_ocr()

    def _init_ocr(self):
        """初始化PaddleOCR引擎"""
        try:
            from paddleocr import PaddleOCR

            logger.info(f"正在初始化OCR引擎，语言: {self.lang}, 精度: {self.precision}")

            self.ocr = PaddleOCR(
                use_angle_cls=self.use_angle_cls,
                lang=self.lang,
                det_db_thresh=self.det_db_thresh,
                det_db_box_thresh=self.det_db_box_thresh,
                rec_batch_num=self.rec_batch_num,
                max_text_length=self.max_text_length,
                use_gpu=self.use_gpu,
                show_log=False  # 关闭冗余日志
            )

            logger.info("OCR引擎初始化成功")
        except Exception as e:
            logger.error(f"OCR引擎初始化失败: {str(e)}")
            raise

    def recognize_image(self,
                        image_path: str,
                        return_position: bool = True) -> List[Dict[str, Any]]:
        """
        识别单张图片中的文字

        :param image_path: 图片文件路径
        :param return_position: 是否返回文字位置信息
        :return: 识别结果列表，每个元素包含text、confidence、position等信息
        """
        if not os.path.exists(image_path):
            raise FileNotFoundError(f"图片文件不存在: {image_path}")

        try:
            result = self.ocr.ocr(image_path, cls=self.use_angle_cls)

            if result is None or len(result) == 0:
                return []

            # 解析结果
            parsed_results = []

            # PaddleOCR返回的结果格式为 [[line1], [line2], ...]
            # 每个line包含 [[box], (text, confidence)]
            for line in result[0]:
                if line is None:
                    continue

                box = line[0]  # 文字框坐标
                text_info = line[1]  # (text, confidence)

                if isinstance(text_info, tuple) and len(text_info) >= 2:
                    text = text_info[0]
                    confidence = text_info[1]
                else:
                    continue

                item = {
                    'text': text,
                    'confidence': confidence
                }

                if return_position:
                    item['position'] = box

                parsed_results.append(item)

            return parsed_results

        except Exception as e:
            logger.error(f"图片识别失败 {image_path}: {str(e)}")
            return []

    def recognize_array(self,
                        image_array: np.ndarray,
                        return_position: bool = True) -> List[Dict[str, Any]]:
        """
        识别numpy数组格式的图片

        :param image_array: 图片numpy数组 (H, W, C) 或 (H, W)
        :param return_position: 是否返回文字位置信息
        :return: 识别结果列表
        """
        try:
            result = self.ocr.ocr(image_array, cls=self.use_angle_cls)

            if result is None or len(result) == 0:
                return []

            parsed_results = []

            for line in result[0]:
                if line is None:
                    continue

                box = line[0]
                text_info = line[1]

                if isinstance(text_info, tuple) and len(text_info) >= 2:
                    text = text_info[0]
                    confidence = text_info[1]
                else:
                    continue

                item = {
                    'text': text,
                    'confidence': confidence
                }

                if return_position:
                    item['position'] = box

                parsed_results.append(item)

            return parsed_results

        except Exception as e:
            logger.error(f"数组识别失败: {str(e)}")
            return []

    def recognize_pdf_page(self,
                           pdf_page_image: np.ndarray,
                           confidence_threshold: float = 0.6) -> str:
        """
        识别PDF页面图片，返回合并后的文本

        :param pdf_page_image: PDF页面渲染的图片数组
        :param confidence_threshold: 置信度阈值，低于此值的识别结果将被过滤
        :return: 识别出的文本内容
        """
        results = self.recognize_array(pdf_page_image, return_position=True)

        if not results:
            return ""

        # 按位置排序（从上到下，从左到右）
        sorted_results = self._sort_by_reading_order(results)

        # 过滤低置信度结果并合并文本
        texts = []
        for item in sorted_results:
            if item['confidence'] >= confidence_threshold:
                texts.append(item['text'])

        return '\n'.join(texts)

    def _sort_by_reading_order(self, results: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        按阅读顺序排序识别结果（从上到下，从左到右）

        :param results: 识别结果列表
        :return: 排序后的结果列表
        """
        if not results or 'position' not in results[0]:
            return results

        def get_center_y(item):
            """获取文字框的中心Y坐标"""
            pos = item['position']
            if isinstance(pos, list) and len(pos) >= 4:
                # pos格式: [[x1,y1], [x2,y2], [x3,y3], [x4,y4]]
                y_coords = [p[1] for p in pos]
                return sum(y_coords) / len(y_coords)
            return 0

        def get_center_x(item):
            """获取文字框的中心X坐标"""
            pos = item['position']
            if isinstance(pos, list) and len(pos) >= 4:
                x_coords = [p[0] for p in pos]
                return sum(x_coords) / len(x_coords)
            return 0

        # 先按Y坐标分组（行），再按X坐标排序（列）
        # 使用聚类思想，Y坐标相近的视为同一行
        y_threshold = 20  # Y坐标差异阈值

        # 按Y坐标排序
        sorted_by_y = sorted(results, key=get_center_y)

        # 分组
        lines = []
        current_line = [sorted_by_y[0]] if sorted_by_y else []

        for item in sorted_by_y[1:]:
            current_y = get_center_y(item)
            last_y = get_center_y(current_line[-1]) if current_line else 0

            if abs(current_y - last_y) <= y_threshold:
                current_line.append(item)
            else:
                # 对当前行按X坐标排序
                current_line.sort(key=get_center_x)
                lines.append(current_line)
                current_line = [item]

        # 处理最后一行
        if current_line:
            current_line.sort(key=get_center_x)
            lines.append(current_line)

        # 合并所有行
        sorted_results = []
        for line in lines:
            sorted_results.extend(line)

        return sorted_results

    def batch_recognize(self,
                        image_paths: List[str],
                        progress_callback=None) -> Dict[str, List[Dict[str, Any]]]:
        """
        批量识别多张图片

        :param image_paths: 图片路径列表
        :param progress_callback: 进度回调函数，接收(current, total)
        :return: 字典，key为图片路径，value为识别结果
        """
        results = {}
        total = len(image_paths)

        for i, image_path in enumerate(image_paths):
            try:
                result = self.recognize_image(image_path)
                results[image_path] = result

                if progress_callback:
                    progress_callback(i + 1, total)

            except Exception as e:
                logger.error(f"批量识别失败 {image_path}: {str(e)}")
                results[image_path] = []

        return results

    def get_model_info(self) -> Dict[str, Any]:
        """
        获取当前OCR模型信息

        :return: 模型配置信息字典
        """
        return {
            'lang': self.lang,
            'use_angle_cls': self.use_angle_cls,
            'use_gpu': self.use_gpu,
            'precision': self.precision,
            'det_db_thresh': self.det_db_thresh,
            'det_db_box_thresh': self.det_db_box_thresh,
            'rec_batch_num': self.rec_batch_num,
            'max_text_length': self.max_text_length
        }


# 全局OCR引擎实例（单例模式）
_ocr_engine_instance = None


def get_ocr_engine(lang: str = 'ch',
                   precision: str = 'standard',
                   **kwargs) -> OCREngine:
    """
    获取OCR引擎实例（单例模式）

    :param lang: 识别语言
    :param precision: 识别精度
    :param kwargs: 其他参数
    :return: OCREngine实例
    """
    global _ocr_engine_instance

    if _ocr_engine_instance is None:
        _ocr_engine_instance = OCREngine(lang=lang, precision=precision, **kwargs)

    return _ocr_engine_instance


def reset_ocr_engine():
    """重置OCR引擎实例"""
    global _ocr_engine_instance
    _ocr_engine_instance = None
