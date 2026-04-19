#!/usr/bin/env python3
"""
从PNG文件生成ICO图标文件
"""
from PIL import Image
import os

def create_ico(png_path, ico_path):
    """
    从PNG文件创建ICO文件
    :param png_path: 源PNG文件路径
    :param ico_path: 目标ICO文件路径
    """
    # 打开源图片
    img = Image.open(png_path)
    
    # 确保图片是RGBA模式（支持透明）
    if img.mode != 'RGBA':
        img = img.convert('RGBA')
    
    # ICO文件包含的图标尺寸列表
    sizes = [16, 32, 48, 64, 128, 256]
    
    # 创建不同尺寸的图标
    icons = []
    for size in sizes:
        # 调整图片大小
        resized = img.resize((size, size), Image.Resampling.LANCZOS)
        icons.append(resized)
    
    # 保存为ICO文件
    icons[0].save(
        ico_path,
        format='ICO',
        sizes=[(size, size) for size in sizes],
        append_images=icons[1:]
    )
    
    print(f"ICO文件已创建: {ico_path}")
    print(f"包含尺寸: {sizes}")

if __name__ == '__main__':
    # 源PNG文件路径
    png_file = 'icon/pdf2doc.png'
    # 目标ICO文件路径
    ico_file = 'icon/pdf2doc.ico'
    
    if os.path.exists(png_file):
        create_ico(png_file, ico_file)
    else:
        print(f"错误: 找不到文件 {png_file}")
