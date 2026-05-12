"""
图像预处理模块
提供图像预处理功能，提升OCR识别准确率
包括：倾斜校正、降噪处理、图像增强、二值化等
"""

import cv2
import numpy as np
from typing import Tuple, Optional
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class ImagePreprocessor:
    """
    图像预处理器
    提供多种图像预处理方法，用于提升OCR识别效果
    """

    def __init__(self):
        """初始化图像预处理器"""
        pass

    @staticmethod
    def to_grayscale(image: np.ndarray) -> np.ndarray:
        """
        将图像转换为灰度图

        :param image: 输入图像 (H, W, C) 或 (H, W)
        :return: 灰度图像 (H, W)
        """
        if len(image.shape) == 3:
            return cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        return image

    @staticmethod
    def deskew_image(image: np.ndarray,
                     angle_threshold: float = 0.5,
                     max_angle: float = 15.0) -> Tuple[np.ndarray, float]:
        """
        倾斜校正
        使用霍夫变换检测图像中的直线，计算倾斜角度并旋转校正

        :param image: 输入图像
        :param angle_threshold: 角度阈值，小于此值不进行校正
        :param max_angle: 最大校正角度
        :return: (校正后的图像, 旋转角度)
        """
        try:
            # 转换为灰度图
            if len(image.shape) == 3:
                gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
            else:
                gray = image.copy()

            # 二值化
            _, binary = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)

            # 检测边缘
            edges = cv2.Canny(binary, 50, 150, apertureSize=3)

            # 霍夫变换检测直线
            lines = cv2.HoughLinesP(edges, 1, np.pi / 180, 100,
                                    minLineLength=100, maxLineGap=10)

            if lines is None or len(lines) == 0:
                return image, 0.0

            # 计算所有直线的角度
            angles = []
            for line in lines:
                x1, y1, x2, y2 = line[0]
                if x2 != x1:
                    angle = np.degrees(np.arctan2(y2 - y1, x2 - x1))
                    # 只考虑接近水平的角度
                    if abs(angle) < max_angle:
                        angles.append(angle)

            if len(angles) == 0:
                return image, 0.0

            # 计算中位数角度
            median_angle = np.median(angles)

            # 如果角度小于阈值，不进行校正
            if abs(median_angle) < angle_threshold:
                return image, 0.0

            # 旋转图像
            (h, w) = image.shape[:2]
            center = (w // 2, h // 2)
            M = cv2.getRotationMatrix2D(center, median_angle, 1.0)
            rotated = cv2.warpAffine(image, M, (w, h),
                                     flags=cv2.INTER_CUBIC,
                                     borderMode=cv2.BORDER_CONSTANT,
                                     borderValue=(255, 255, 255))

            logger.info(f"图像倾斜校正完成，旋转角度: {median_angle:.2f}°")
            return rotated, median_angle

        except Exception as e:
            logger.error(f"倾斜校正失败: {str(e)}")
            return image, 0.0

    @staticmethod
    def denoise_image(image: np.ndarray,
                      method: str = 'gaussian',
                      kernel_size: int = 5) -> np.ndarray:
        """
        降噪处理

        :param image: 输入图像
        :param method: 降噪方法，'gaussian'高斯滤波，'median'中值滤波，'bilateral'双边滤波
        :param kernel_size: 滤波核大小
        :return: 降噪后的图像
        """
        try:
            if method == 'gaussian':
                # 高斯滤波
                return cv2.GaussianBlur(image, (kernel_size, kernel_size), 0)
            elif method == 'median':
                # 中值滤波（对椒盐噪声效果好）
                return cv2.medianBlur(image, kernel_size)
            elif method == 'bilateral':
                # 双边滤波（保留边缘）
                return cv2.bilateralFilter(image, kernel_size, 75, 75)
            else:
                return image
        except Exception as e:
            logger.error(f"降噪处理失败: {str(e)}")
            return image

    @staticmethod
    def enhance_contrast(image: np.ndarray,
                         method: str = 'clahe',
                         clip_limit: float = 2.0,
                         tile_grid_size: Tuple[int, int] = (8, 8)) -> np.ndarray:
        """
        对比度增强

        :param image: 输入图像
        :param method: 增强方法，'clahe'自适应直方图均衡化，'histogram'普通直方图均衡化
        :param clip_limit: CLAHE裁剪限制
        :param tile_grid_size: CLAHE网格大小
        :return: 增强后的图像
        """
        try:
            # 转换为灰度图（如果是彩色图）
            if len(image.shape) == 3:
                lab = cv2.cvtColor(image, cv2.COLOR_BGR2LAB)
                l, a, b = cv2.split(lab)
            else:
                l = image

            if method == 'clahe':
                # 自适应直方图均衡化
                clahe = cv2.createCLAHE(clipLimit=clip_limit, tileGridSize=tile_grid_size)
                l = clahe.apply(l.astype(np.uint8))
            elif method == 'histogram':
                # 普通直方图均衡化
                l = cv2.equalizeHist(l.astype(np.uint8))

            if len(image.shape) == 3:
                enhanced = cv2.merge([l, a, b])
                return cv2.cvtColor(enhanced, cv2.COLOR_LAB2BGR)
            else:
                return l

        except Exception as e:
            logger.error(f"对比度增强失败: {str(e)}")
            return image

    @staticmethod
    def sharpen_image(image: np.ndarray,
                      method: str = 'unsharp',
                      amount: float = 1.5) -> np.ndarray:
        """
        图像锐化

        :param image: 输入图像
        :param method: 锐化方法，'unsharp'非锐化掩膜，'kernel'核卷积
        :param amount: 锐化强度
        :return: 锐化后的图像
        """
        try:
            if method == 'unsharp':
                # 非锐化掩膜
                gaussian = cv2.GaussianBlur(image, (0, 0), 3)
                return cv2.addWeighted(image, 1 + amount, gaussian, -amount, 0)
            elif method == 'kernel':
                # 使用锐化核
                kernel = np.array([[-1, -1, -1],
                                   [-1, 9, -1],
                                   [-1, -1, -1]])
                return cv2.filter2D(image, -1, kernel)
            else:
                return image
        except Exception as e:
            logger.error(f"图像锐化失败: {str(e)}")
            return image

    @staticmethod
    def binarize_image(image: np.ndarray,
                       method: str = 'otsu',
                       block_size: int = 11,
                       c: int = 2) -> np.ndarray:
        """
        二值化处理

        :param image: 输入图像
        :param method: 二值化方法，'otsu'Otsu阈值，'adaptive'自适应阈值，'simple'简单阈值
        :param block_size: 自适应阈值块大小
        :param c: 自适应阈值常数
        :return: 二值化图像
        """
        try:
            # 转换为灰度图
            if len(image.shape) == 3:
                gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
            else:
                gray = image.copy()

            if method == 'otsu':
                # Otsu自动阈值
                _, binary = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
                return binary
            elif method == 'adaptive':
                # 自适应阈值
                return cv2.adaptiveThreshold(gray, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
                                             cv2.THRESH_BINARY, block_size, c)
            elif method == 'simple':
                # 简单阈值
                _, binary = cv2.threshold(gray, 127, 255, cv2.THRESH_BINARY)
                return binary
            else:
                return gray
        except Exception as e:
            logger.error(f"二值化处理失败: {str(e)}")
            return image

    @staticmethod
    def remove_borders(image: np.ndarray,
                       border_size: int = 10) -> np.ndarray:
        """
        去除图像边框

        :param image: 输入图像
        :param border_size: 边框大小（像素）
        :return: 去除边框后的图像
        """
        try:
            h, w = image.shape[:2]
            if h <= 2 * border_size or w <= 2 * border_size:
                return image

            # 裁剪边框
            return image[border_size:h-border_size, border_size:w-border_size]
        except Exception as e:
            logger.error(f"去除边框失败: {str(e)}")
            return image

    @staticmethod
    def resize_image(image: np.ndarray,
                     max_size: int = 4096,
                     min_size: int = 32) -> Tuple[np.ndarray, float]:
        """
        调整图像大小
        保持宽高比，限制最大和最小尺寸

        :param image: 输入图像
        :param max_size: 最大边长
        :param min_size: 最小边长
        :return: (调整后的图像, 缩放比例)
        """
        try:
            h, w = image.shape[:2]
            max_dim = max(h, w)

            if max_dim > max_size:
                scale = max_size / max_dim
            elif max_dim < min_size:
                scale = min_size / max_dim
            else:
                return image, 1.0

            new_w = int(w * scale)
            new_h = int(h * scale)

            resized = cv2.resize(image, (new_w, new_h), interpolation=cv2.INTER_AREA if scale < 1 else cv2.INTER_LINEAR)
            return resized, scale
        except Exception as e:
            logger.error(f"调整图像大小失败: {str(e)}")
            return image, 1.0

    def preprocess(self,
                   image: np.ndarray,
                   enable_deskew: bool = True,
                   enable_denoise: bool = True,
                   enable_enhance: bool = True,
                   enable_binarize: bool = False,
                   denoise_method: str = 'gaussian',
                   enhance_method: str = 'clahe') -> np.ndarray:
        """
        综合图像预处理流程

        :param image: 输入图像
        :param enable_deskew: 是否启用倾斜校正
        :param enable_denoise: 是否启用降噪
        :param enable_enhance: 是否启用图像增强
        :param enable_binarize: 是否启用二值化
        :param denoise_method: 降噪方法
        :param enhance_method: 增强方法
        :return: 预处理后的图像
        """
        processed = image.copy()

        try:
            # 1. 调整图像大小（如果太大或太小）
            processed, _ = self.resize_image(processed)

            # 2. 倾斜校正
            if enable_deskew:
                processed, _ = self.deskew_image(processed)

            # 3. 降噪处理
            if enable_denoise:
                processed = self.denoise_image(processed, method=denoise_method)

            # 4. 对比度增强
            if enable_enhance:
                processed = self.enhance_contrast(processed, method=enhance_method)
                processed = self.sharpen_image(processed)

            # 5. 二值化（可选，OCR通常不需要）
            if enable_binarize:
                processed = self.binarize_image(processed)

            logger.info("图像预处理完成")
            return processed

        except Exception as e:
            logger.error(f"图像预处理失败: {str(e)}")
            return image

    def preprocess_for_ocr(self,
                           image: np.ndarray,
                           config: Optional[dict] = None) -> np.ndarray:
        """
        专为OCR优化的预处理流程

        :param image: 输入图像
        :param config: 预处理配置字典
        :return: 预处理后的图像
        """
        if config is None:
            config = {}

        return self.preprocess(
            image,
            enable_deskew=config.get('enable_deskew', True),
            enable_denoise=config.get('enable_denoise', True),
            enable_enhance=config.get('enable_enhance', True),
            enable_binarize=config.get('enable_binarize', False),
            denoise_method=config.get('denoise_method', 'gaussian'),
            enhance_method=config.get('enhance_method', 'clahe')
        )


# 全局预处理器实例
_preprocessor_instance = None


def get_preprocessor() -> ImagePreprocessor:
    """
    获取图像预处理器实例（单例模式）

    :return: ImagePreprocessor实例
    """
    global _preprocessor_instance

    if _preprocessor_instance is None:
        _preprocessor_instance = ImagePreprocessor()

    return _preprocessor_instance
