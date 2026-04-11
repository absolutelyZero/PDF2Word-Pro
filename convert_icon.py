#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
图标转换工具 - 将PNG转换为ICO格式
用于Windows应用程序图标
"""

from PIL import Image
import os


def convert_png_to_ico(png_path, ico_path=None, sizes=None):
    """
    将PNG图片转换为ICO格式
    
    :param png_path: 输入的PNG文件路径
    :param ico_path: 输出的ICO文件路径（默认为同名.ico文件）
    :param sizes: 图标尺寸列表，默认包含常用尺寸
    :return: 是否转换成功
    """
    if sizes is None:
        # Windows图标常用尺寸
        sizes = [(16, 16), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)]
    
    # 如果未指定输出路径，使用同名.ico文件
    if ico_path is None:
        base_name = os.path.splitext(png_path)[0]
        ico_path = base_name + '.ico'
    
    try:
        # 打开PNG图片
        img = Image.open(png_path)
        
        # 如果图片有透明通道，保持透明
        if img.mode in ('RGBA', 'LA', 'P'):
            # 转换为RGBA模式以支持透明
            img = img.convert('RGBA')
        else:
            img = img.convert('RGB')
        
        # 创建不同尺寸的图标
        icon_images = []
        for size in sizes:
            # 调整图片大小，保持比例
            resized_img = img.copy()
            resized_img.thumbnail(size, Image.Resampling.LANCZOS)
            
            # 创建透明背景的新图片
            new_img = Image.new('RGBA', size, (0, 0, 0, 0))
            
            # 计算居中位置
            x = (size[0] - resized_img.width) // 2
            y = (size[1] - resized_img.height) // 2
            
            # 粘贴调整后的图片
            if resized_img.mode == 'RGBA':
                new_img.paste(resized_img, (x, y), resized_img)
            else:
                new_img.paste(resized_img, (x, y))
            
            icon_images.append(new_img)
        
        # 保存为ICO文件
        icon_images[0].save(
            ico_path,
            format='ICO',
            sizes=[(img.width, img.height) for img in icon_images],
            append_images=icon_images[1:]
        )
        
        print(f"[OK] 图标转换成功!")
        print(f"  源文件: {png_path}")
        print(f"  目标文件: {ico_path}")
        print(f"  包含尺寸: {', '.join([f'{s[0]}x{s[1]}' for s in sizes])}")
        return True
        
    except Exception as e:
        print(f"[ERROR] 图标转换失败: {e}")
        return False


def main():
    """
    主函数 - 转换项目图标
    """
    # 项目图标路径
    png_path = "icon/pdf2doc.png"
    ico_path = "icon/pdf2doc.ico"
    
    # 检查源文件是否存在
    if not os.path.exists(png_path):
        print(f"错误: 源文件不存在: {png_path}")
        return False
    
    # 确保icon目录存在
    os.makedirs("icon", exist_ok=True)
    
    # 执行转换
    success = convert_png_to_ico(png_path, ico_path)
    
    if success:
        print("\n现在可以运行打包脚本，ICO图标将被自动使用。")
    
    return success


if __name__ == "__main__":
    main()
