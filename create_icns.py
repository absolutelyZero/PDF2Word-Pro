#!/usr/bin/env python3
"""
从PNG文件生成macOS ICNS图标文件
"""
from PIL import Image
import os
import struct

def create_icns(png_path, icns_path):
    """
    从PNG文件创建ICNS文件
    :param png_path: 源PNG文件路径
    :param icns_path: 目标ICNS文件路径
    """
    # 打开源图片
    img = Image.open(png_path)
    
    # 确保图片是RGBA模式（支持透明）
    if img.mode != 'RGBA':
        img = img.convert('RGBA')
    
    # ICNS文件包含的图标尺寸和对应的类型标识
    icon_types = {
        16: b'icp4',      # 16x16
        32: b'icp5',      # 32x32
        64: b'icp6',      # 64x64 (32@2x)
        128: b'ic07',     # 128x128
        256: b'ic08',     # 256x256
        512: b'ic09',     # 512x512
        1024: b'ic10',    # 1024x1024 (512@2x)
    }
    
    sizes = [16, 32, 64, 128, 256, 512, 1024]
    
    # 创建图标数据
    icon_data_list = []
    
    for size in sizes:
        if size not in icon_types:
            continue
            
        # 调整图片大小
        resized = img.resize((size, size), Image.Resampling.LANCZOS)
        
        # 保存为PNG格式到内存
        from io import BytesIO
        png_buffer = BytesIO()
        resized.save(png_buffer, format='PNG')
        png_data = png_buffer.getvalue()
        
        icon_type = icon_types[size]
        data_len = len(png_data)
        
        # 图标条目: 类型(4字节) + 长度(4字节) + 数据
        icon_entry = icon_type + struct.pack('>I', 8 + data_len) + png_data
        icon_data_list.append(icon_entry)
    
    # 计算总数据长度
    total_data_len = sum(len(entry) for entry in icon_data_list)
    
    # ICNS文件头: 'icns' + 文件总长度(4字节)
    file_header = b'icns' + struct.pack('>I', 8 + total_data_len)
    
    # 组合ICNS文件
    icns_data = file_header + b''.join(icon_data_list)
    
    # 写入文件
    with open(icns_path, 'wb') as f:
        f.write(icns_data)
    
    print(f"ICNS文件已创建: {icns_path}")
    print(f"包含尺寸: {sizes}")
    print(f"文件大小: {os.path.getsize(icns_path)} 字节")

if __name__ == '__main__':
    # 源PNG文件路径
    png_file = 'icon/pdf2doc.png'
    # 目标ICNS文件路径
    icns_file = 'icon.icns'
    
    if os.path.exists(png_file):
        create_icns(png_file, icns_file)
    else:
        print(f"错误: 找不到文件 {png_file}")
