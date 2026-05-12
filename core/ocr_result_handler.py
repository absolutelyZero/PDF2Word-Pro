"""
OCR结果处理模块
处理OCR识别结果，生成Word文档
支持文本编辑、复制和导出功能
"""

import os
import logging
from typing import List, Dict, Any, Optional, Tuple
from docx import Document
from docx.shared import Pt, Inches, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
import numpy as np

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class OCRResultHandler:
    """
    OCR结果处理器
    将OCR识别结果转换为可编辑的Word文档
    """

    def __init__(self):
        """初始化OCR结果处理器"""
        pass

    @staticmethod
    def organize_by_layout(results: List[Dict[str, Any]],
                           page_width: int = 1000,
                           line_threshold: int = 20) -> List[List[Dict[str, Any]]]:
        """
        按文档布局组织识别结果
        将识别结果按行和段落组织，保持原文档布局

        :param results: OCR识别结果列表
        :param page_width: 页面宽度（像素）
        :param line_threshold: 行间距阈值
        :return: 按行组织的二维列表
        """
        if not results:
            return []

        def get_box_center_y(item):
            """获取文字框中心Y坐标"""
            pos = item.get('position', [])
            if isinstance(pos, list) and len(pos) >= 4:
                y_coords = [p[1] for p in pos]
                return sum(y_coords) / len(y_coords)
            return 0

        def get_box_center_x(item):
            """获取文字框中心X坐标"""
            pos = item.get('position', [])
            if isinstance(pos, list) and len(pos) >= 4:
                x_coords = [p[0] for p in pos]
                return sum(x_coords) / len(x_coords)
            return 0

        def get_box_width(item):
            """获取文字框宽度"""
            pos = item.get('position', [])
            if isinstance(pos, list) and len(pos) >= 4:
                x_coords = [p[0] for p in pos]
                return max(x_coords) - min(x_coords)
            return 0

        # 按Y坐标排序
        sorted_items = sorted(results, key=get_box_center_y)

        # 分行
        lines = []
        current_line = [sorted_items[0]] if sorted_items else []

        for item in sorted_items[1:]:
            current_y = get_box_center_y(item)
            last_y = get_box_center_y(current_line[-1]) if current_line else 0

            if abs(current_y - last_y) <= line_threshold:
                current_line.append(item)
            else:
                # 按X坐标排序当前行
                current_line.sort(key=get_box_center_x)
                lines.append(current_line)
                current_line = [item]

        # 处理最后一行
        if current_line:
            current_line.sort(key=get_box_center_x)
            lines.append(current_line)

        return lines

    @staticmethod
    def merge_line_text(line_items: List[Dict[str, Any]],
                        space_threshold: int = 30) -> str:
        """
        合并一行中的文字，根据位置添加空格

        :param line_items: 一行中的识别结果
        :param space_threshold: 添加空格的间距阈值
        :return: 合并后的文本
        """
        if not line_items:
            return ""

        def get_box_right_x(item):
            """获取文字框右侧X坐标"""
            pos = item.get('position', [])
            if isinstance(pos, list) and len(pos) >= 4:
                x_coords = [p[0] for p in pos]
                return max(x_coords)
            return 0

        def get_box_left_x(item):
            """获取文字框左侧X坐标"""
            pos = item.get('position', [])
            if isinstance(pos, list) and len(pos) >= 4:
                x_coords = [p[0] for p in pos]
                return min(x_coords)
            return 0

        texts = []
        for i, item in enumerate(line_items):
            text = item.get('text', '').strip()
            if not text:
                continue

            # 检查是否需要添加空格
            if i > 0:
                prev_right = get_box_right_x(line_items[i - 1])
                curr_left = get_box_left_x(item)
                if curr_left - prev_right > space_threshold:
                    texts.append(' ')

            texts.append(text)

        return ''.join(texts)

    def create_word_document(self,
                             pages_results: List[List[Dict[str, Any]]],
                             output_path: str,
                             preserve_layout: bool = True,
                             min_confidence: float = 0.6) -> bool:
        """
        创建Word文档

        :param pages_results: 每页的OCR识别结果列表
        :param output_path: 输出Word文件路径
        :param preserve_layout: 是否保留原文档布局
        :param min_confidence: 最小置信度阈值
        :return: 是否成功
        """
        try:
            doc = Document()

            # 设置默认字体
            style = doc.styles['Normal']
            style.font.name = '宋体'
            style._element.rPr.rFonts.set(qn('w:eastAsia'), '宋体')
            style.font.size = Pt(12)

            for page_idx, page_results in enumerate(pages_results):
                # 过滤低置信度结果
                filtered_results = [
                    r for r in page_results
                    if r.get('confidence', 0) >= min_confidence
                ]

                if not filtered_results:
                    continue

                if preserve_layout:
                    # 按布局组织
                    lines = self.organize_by_layout(filtered_results)

                    for line_items in lines:
                        line_text = self.merge_line_text(line_items)
                        if line_text.strip():
                            paragraph = doc.add_paragraph(line_text)
                            paragraph.paragraph_format.line_spacing = 1.5
                else:
                    # 简单合并所有文本
                    texts = [r.get('text', '') for r in filtered_results]
                    full_text = '\n'.join(texts)
                    doc.add_paragraph(full_text)

                # 添加分页符（除了最后一页）
                if page_idx < len(pages_results) - 1:
                    doc.add_page_break()

            # 保存文档
            doc.save(output_path)
            logger.info(f"Word文档创建成功: {output_path}")
            return True

        except Exception as e:
            logger.error(f"创建Word文档失败: {str(e)}")
            return False

    @staticmethod
    def export_to_txt(pages_results: List[List[Dict[str, Any]]],
                      output_path: str,
                      min_confidence: float = 0.6) -> bool:
        """
        导出为纯文本文件

        :param pages_results: 每页的OCR识别结果列表
        :param output_path: 输出TXT文件路径
        :param min_confidence: 最小置信度阈值
        :return: 是否成功
        """
        try:
            texts = []

            for page_results in pages_results:
                # 过滤低置信度结果
                filtered_results = [
                    r for r in page_results
                    if r.get('confidence', 0) >= min_confidence
                ]

                page_texts = [r.get('text', '') for r in filtered_results]
                texts.append('\n'.join(page_texts))

            # 写入文件
            with open(output_path, 'w', encoding='utf-8') as f:
                f.write('\n\n--- 分页 ---\n\n'.join(texts))

            logger.info(f"文本文件导出成功: {output_path}")
            return True

        except Exception as e:
            logger.error(f"导出文本文件失败: {str(e)}")
            return False

    @staticmethod
    def get_statistics(results: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        获取识别结果统计信息

        :param results: OCR识别结果列表
        :return: 统计信息字典
        """
        if not results:
            return {
                'total_chars': 0,
                'avg_confidence': 0,
                'min_confidence': 0,
                'max_confidence': 0,
                'low_confidence_count': 0
            }

        confidences = [r.get('confidence', 0) for r in results]
        texts = [r.get('text', '') for r in results]
        total_chars = sum(len(t) for t in texts)

        return {
            'total_chars': total_chars,
            'avg_confidence': sum(confidences) / len(confidences),
            'min_confidence': min(confidences),
            'max_confidence': max(confidences),
            'low_confidence_count': sum(1 for c in confidences if c < 0.6)
        }

    @staticmethod
    def filter_by_confidence(results: List[Dict[str, Any]],
                             threshold: float = 0.6) -> List[Dict[str, Any]]:
        """
        按置信度过滤识别结果

        :param results: OCR识别结果列表
        :param threshold: 置信度阈值
        :return: 过滤后的结果
        """
        return [r for r in results if r.get('confidence', 0) >= threshold]

    @staticmethod
    def merge_nearby_texts(results: List[Dict[str, Any]],
                           distance_threshold: int = 50) -> List[Dict[str, Any]]:
        """
        合并位置相近的文本块

        :param results: OCR识别结果列表
        :param distance_threshold: 距离阈值
        :return: 合并后的结果
        """
        if not results:
            return []

        def get_center(item):
            """获取文字框中心点"""
            pos = item.get('position', [])
            if isinstance(pos, list) and len(pos) >= 4:
                x_coords = [p[0] for p in pos]
                y_coords = [p[1] for p in pos]
                return (sum(x_coords) / len(x_coords), sum(y_coords) / len(y_coords))
            return (0, 0)

        def distance(p1, p2):
            """计算两点距离"""
            return ((p1[0] - p2[0]) ** 2 + (p1[1] - p2[1]) ** 2) ** 0.5

        merged = []
        used = set()

        for i, item1 in enumerate(results):
            if i in used:
                continue

            center1 = get_center(item1)
            merged_text = item1.get('text', '')
            merged_confidence = item1.get('confidence', 0)
            count = 1

            for j, item2 in enumerate(results[i + 1:], start=i + 1):
                if j in used:
                    continue

                center2 = get_center(item2)
                if distance(center1, center2) < distance_threshold:
                    merged_text += ' ' + item2.get('text', '')
                    merged_confidence = (merged_confidence * count + item2.get('confidence', 0)) / (count + 1)
                    count += 1
                    used.add(j)

            merged.append({
                'text': merged_text,
                'confidence': merged_confidence,
                'position': item1.get('position', [])
            })

        return merged


class OCRProgressTracker:
    """
    OCR进度跟踪器
    跟踪OCR处理进度并提供状态信息
    """

    def __init__(self, total_pages: int = 0):
        """
        初始化进度跟踪器

        :param total_pages: 总页数
        """
        self.total_pages = total_pages
        self.current_page = 0
        self.current_stage = ''
        self.stage_progress = 0

    def set_stage(self, stage: str):
        """
        设置当前处理阶段

        :param stage: 阶段名称
        """
        self.current_stage = stage
        self.stage_progress = 0

    def update_page(self, page: int):
        """
        更新当前页

        :param page: 当前页码
        """
        self.current_page = page

    def update_stage_progress(self, progress: int):
        """
        更新阶段进度

        :param progress: 进度百分比（0-100）
        """
        self.stage_progress = progress

    def get_status(self) -> Dict[str, Any]:
        """
        获取当前状态

        :return: 状态信息字典
        """
        total_progress = 0
        if self.total_pages > 0:
            page_progress = (self.current_page / self.total_pages) * 100
            stage_contribution = (self.stage_progress / 100) * (100 / self.total_pages)
            total_progress = page_progress + stage_contribution

        return {
            'total_pages': self.total_pages,
            'current_page': self.current_page,
            'current_stage': self.current_stage,
            'stage_progress': self.stage_progress,
            'total_progress': int(total_progress)
        }


# 全局处理器实例
_handler_instance = None


def get_result_handler() -> OCRResultHandler:
    """
    获取OCR结果处理器实例（单例模式）

    :return: OCRResultHandler实例
    """
    global _handler_instance

    if _handler_instance is None:
        _handler_instance = OCRResultHandler()

    return _handler_instance
