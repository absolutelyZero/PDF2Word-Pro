#!/usr/bin/env python3
"""
测试PDF转Word功能的命令行脚本
"""
import sys
import os
from main import pdf_to_word_with_screenshots

def test_conversion():
    """
    测试PDF转Word转换功能
    """
    if len(sys.argv) != 3:
        print("用法: python test_conversion.py <input_pdf> <output_word>")
        print("示例: python test_conversion.py sample.pdf output.docx")
        return
    
    pdf_path = sys.argv[1]
    word_path = sys.argv[2]
    
    if not os.path.exists(pdf_path):
        print(f"错误: PDF文件不存在: {pdf_path}")
        return
    
    print(f"开始转换: {pdf_path} -> {word_path}")
    
    def progress_callback(current, total):
        """进度回调函数"""
        print(f"转换进度: {current}/{total}页")
    
    success = pdf_to_word_with_screenshots(
        pdf_path, 
        word_path, 
        dpi=300,
        progress_callback=progress_callback
    )
    
    if success:
        print(f"转换成功! 输出文件: {word_path}")
    else:
        print("转换失败!")

if __name__ == "__main__":
    test_conversion()
