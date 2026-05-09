import sys
import os
import threading
import subprocess
import platform
from PyQt5.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QPushButton, QFileDialog, QListWidget, QListWidgetItem,
    QProgressBar, QMessageBox, QSpinBox, QCheckBox, QGroupBox,
    QAbstractItemView, QComboBox
)
from PyQt5.QtCore import Qt, QMimeData, QUrl, QSettings, pyqtSignal, QObject
from PyQt5.QtGui import QDragEnterEvent, QDropEvent, QCursor
from main import pdf_to_word_with_screenshots, pdf_to_word_with_pdf2docx
from ocr_converter import pdf_to_word_with_ocr, get_ocr_engine_info
from core.update_checker import UpdateChecker, UpdateDialog, check_updates_in_background


class UpdateSignalEmitter(QObject):
    """
    更新检查信号发射器，用于跨线程通信
    """
    update_checked = pyqtSignal(bool, str, bool)  # has_update, latest_version, should_prompt


class DragDropArea(QLabel):
    """
    拖放区域组件，支持拖入PDF文件
    """
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.parent = parent
        self.setAlignment(Qt.AlignCenter)
        self.setText("将PDF文件拖放到此处\n或点击选择文件")
        self.setStyleSheet("""
            QLabel {
                border: 2px dashed #aaa;
                border-radius: 10px;
                padding: 40px;
                background-color: #f9f9f9;
                color: #666;
                font-size: 14px;
            }
            QLabel:hover {
                background-color: #f0f0f0;
                border-color: #888;
            }
        """)
        self.setAcceptDrops(True)
    
    def dragEnterEvent(self, event: QDragEnterEvent):
        """
        处理拖入事件
        """
        if event.mimeData().hasUrls():
            # 检查是否包含PDF文件
            urls = event.mimeData().urls()
            for url in urls:
                if url.toLocalFile().lower().endswith('.pdf'):
                    event.acceptProposedAction()
                    self.setStyleSheet("""
                        QLabel {
                            border: 2px dashed #4CAF50;
                            border-radius: 10px;
                            padding: 40px;
                            background-color: #e8f5e8;
                            color: #2e7d32;
                            font-size: 14px;
                        }
                    """)
                    return
        event.ignore()
    
    def dragLeaveEvent(self, event):
        """
        处理拖出事件
        """
        self.setStyleSheet("""
            QLabel {
                border: 2px dashed #aaa;
                border-radius: 10px;
                padding: 40px;
                background-color: #f9f9f9;
                color: #666;
                font-size: 14px;
            }
            QLabel:hover {
                background-color: #f0f0f0;
                border-color: #888;
            }
        """)
    
    def dropEvent(self, event: QDropEvent):
        """
        处理放下事件
        """
        self.setStyleSheet("""
            QLabel {
                border: 2px dashed #aaa;
                border-radius: 10px;
                padding: 40px;
                background-color: #f9f9f9;
                color: #666;
                font-size: 14px;
            }
            QLabel:hover {
                background-color: #f0f0f0;
                border-color: #888;
            }
        """)
        
        if event.mimeData().hasUrls():
            pdf_files = []
            for url in event.mimeData().urls():
                file_path = url.toLocalFile()
                if file_path.lower().endswith('.pdf'):
                    pdf_files.append(file_path)
            
            if pdf_files and self.parent:
                self.parent.add_pdf_files(pdf_files)
            
            event.acceptProposedAction()
    
    def mousePressEvent(self, event):
        """
        处理鼠标点击事件，打开文件选择对话框
        """
        if self.parent:
            self.parent.select_pdf_files()


class PDF2WordConverter(QMainWindow):
    """
    PDF转Word转换器主窗口
    """
    
    def __init__(self):
        super().__init__()
        self.pdf_files = []  # 存储PDF文件路径列表
        self.output_dir = ""  # 输出目录
        # 初始化设置
        self.settings = QSettings('PDF2WordConverter', 'Settings')
        # 初始化UpdateChecker，从本地version.json获取版本号
        self.update_checker = UpdateChecker()
        # 获取当前版本号
        self.current_version = self.update_checker.current_version
        # 创建信号发射器
        self.update_signal_emitter = UpdateSignalEmitter()
        self.update_signal_emitter.update_checked.connect(self.on_update_checked)
        # 获取OCR引擎信息
        self.ocr_engine_info = get_ocr_engine_info()
        self.init_ui()
        self.load_settings()  # 加载上次保存的设置
        # 后台检查更新
        self.check_updates()
        # 检查版本状态并更新版本标签
        self.check_update_status()
    
    def init_ui(self):
        """
        初始化用户界面
        """
        self.setWindowTitle('PDF2WordPro - 批量转换')
        self.setGeometry(100, 100, 700, 600)
        
        # 中心部件
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        
        # 主布局
        main_layout = QVBoxLayout()
        central_widget.setLayout(main_layout)
        
        # 标题
        # title_label = QLabel('PDF2WordPro - 批量转换')
        # title_label.setAlignment(Qt.AlignCenter)
        # title_label.setStyleSheet('font-size: 20px; font-weight: bold; margin: 10px;')
        # main_layout.addWidget(title_label)
        
        # 拖放区域
        self.drag_drop_area = DragDropArea(self)
        main_layout.addWidget(self.drag_drop_area)
        
        # 文件列表区域
        file_list_group = QGroupBox('待转换文件列表')
        file_list_layout = QVBoxLayout()
        file_list_group.setLayout(file_list_layout)
        
        # 文件列表
        self.file_list_widget = QListWidget()
        self.file_list_widget.setSelectionMode(QAbstractItemView.ExtendedSelection)
        self.file_list_widget.setMinimumHeight(150)
        file_list_layout.addWidget(self.file_list_widget)
        
        # 文件操作按钮
        file_buttons_layout = QHBoxLayout()
        
        self.remove_button = QPushButton('移除选中')
        self.remove_button.clicked.connect(self.remove_selected_files)
        self.remove_button.setEnabled(False)
        file_buttons_layout.addWidget(self.remove_button)
        
        self.clear_button = QPushButton('清空列表')
        self.clear_button.clicked.connect(self.clear_all_files)
        self.clear_button.setEnabled(False)
        file_buttons_layout.addWidget(self.clear_button)
        
        file_list_layout.addLayout(file_buttons_layout)
        main_layout.addWidget(file_list_group)
        
        # 输出设置区域
        output_group = QGroupBox('输出设置')
        output_layout = QVBoxLayout()
        output_group.setLayout(output_layout)
        
        # 输出目录
        output_dir_layout = QHBoxLayout()
        self.output_dir_label = QLabel('输出目录: 未设置')
        self.output_dir_label.setStyleSheet('color: gray;')
        output_dir_layout.addWidget(self.output_dir_label)
        
        self.select_output_button = QPushButton('选择输出目录')
        self.select_output_button.clicked.connect(self.select_output_directory)
        output_dir_layout.addWidget(self.select_output_button)
        
        output_layout.addLayout(output_dir_layout)
        
        # 转换选项
        options_layout = QHBoxLayout()

        # 转换模式选择
        mode_label = QLabel('转换模式:')
        self.mode_combo = QComboBox()
        self.mode_combo.addItem('截图模式（保留原版式）', 'screenshot')
        self.mode_combo.addItem('文本模式（可编辑文字）', 'text')
        self.mode_combo.setCurrentIndex(0)
        self.mode_combo.currentIndexChanged.connect(self.on_conversion_mode_changed)
        options_layout.addWidget(mode_label)
        options_layout.addWidget(self.mode_combo)

        # DPI设置（仅截图模式有效）
        dpi_label = QLabel('图片分辨率 (DPI):')
        self.dpi_spinbox = QSpinBox()
        self.dpi_spinbox.setMinimum(100)
        self.dpi_spinbox.setMaximum(600)
        self.dpi_spinbox.setValue(300)
        options_layout.addWidget(dpi_label)
        options_layout.addWidget(self.dpi_spinbox)

        # OCR选项（仅文本模式可用）
        self.ocr_checkbox = QCheckBox('启用OCR识别')
        self.ocr_checkbox.setChecked(False)
        self.ocr_checkbox.setEnabled(False)  # 默认禁用，仅在文本模式启用
        self.ocr_checkbox.stateChanged.connect(self.on_ocr_state_changed)
        options_layout.addWidget(self.ocr_checkbox)

        # OCR引擎选择
        ocr_engine_label = QLabel('OCR引擎:')
        self.ocr_engine_combo = QComboBox()
        self._init_ocr_engine_combo()
        self.ocr_engine_combo.setEnabled(False)  # 默认禁用
        options_layout.addWidget(ocr_engine_label)
        options_layout.addWidget(self.ocr_engine_combo)

        # 自动打开文件选项
        self.auto_open_checkbox = QCheckBox('转换完成后自动打开文件')
        self.auto_open_checkbox.setChecked(True)
        options_layout.addWidget(self.auto_open_checkbox)

        options_layout.addStretch()
        output_layout.addLayout(options_layout)
        
        # 页边距设置
        margin_group = QGroupBox('页边距设置 (厘米)')
        margin_layout = QHBoxLayout()
        margin_group.setLayout(margin_layout)
        
        # 上边距
        margin_top_label = QLabel('上:')
        self.margin_top_spinbox = QSpinBox()
        self.margin_top_spinbox.setMinimum(0)
        self.margin_top_spinbox.setMaximum(10)
        self.margin_top_spinbox.setValue(0)
        self.margin_top_spinbox.setSuffix(' cm')
        margin_layout.addWidget(margin_top_label)
        margin_layout.addWidget(self.margin_top_spinbox)
        
        # 下边距
        margin_bottom_label = QLabel('下:')
        self.margin_bottom_spinbox = QSpinBox()
        self.margin_bottom_spinbox.setMinimum(0)
        self.margin_bottom_spinbox.setMaximum(10)
        self.margin_bottom_spinbox.setValue(0)
        self.margin_bottom_spinbox.setSuffix(' cm')
        margin_layout.addWidget(margin_bottom_label)
        margin_layout.addWidget(self.margin_bottom_spinbox)
        
        # 左边距
        margin_left_label = QLabel('左:')
        self.margin_left_spinbox = QSpinBox()
        self.margin_left_spinbox.setMinimum(0)
        self.margin_left_spinbox.setMaximum(10)
        self.margin_left_spinbox.setValue(0)
        self.margin_left_spinbox.setSuffix(' cm')
        margin_layout.addWidget(margin_left_label)
        margin_layout.addWidget(self.margin_left_spinbox)
        
        # 右边距
        margin_right_label = QLabel('右:')
        self.margin_right_spinbox = QSpinBox()
        self.margin_right_spinbox.setMinimum(0)
        self.margin_right_spinbox.setMaximum(10)
        self.margin_right_spinbox.setValue(0)
        self.margin_right_spinbox.setSuffix(' cm')
        margin_layout.addWidget(margin_right_label)
        margin_layout.addWidget(self.margin_right_spinbox)
        
        margin_layout.addStretch()
        output_layout.addWidget(margin_group)
        
        main_layout.addWidget(output_group)
        
        # 转换按钮
        self.convert_button = QPushButton('开始批量转换')
        self.convert_button.clicked.connect(self.start_batch_conversion)
        self.convert_button.setEnabled(False)
        self.convert_button.setStyleSheet("""
            QPushButton {
                background-color: #4CAF50;
                color: white;
                font-size: 16px;
                font-weight: bold;
                padding: 15px;
                border-radius: 5px;
            }
            QPushButton:hover {
                background-color: #45a049;
            }
            QPushButton:disabled {
                background-color: #cccccc;
                color: #666666;
            }
        """)
        main_layout.addWidget(self.convert_button)
        
        # 进度条
        self.progress_bar = QProgressBar()
        self.progress_bar.setValue(0)
        self.progress_bar.setVisible(False)
        main_layout.addWidget(self.progress_bar)
        
        # 状态标签
        self.status_label = QLabel('就绪 - 请拖入PDF文件或点击上方区域选择文件')
        self.status_label.setAlignment(Qt.AlignCenter)
        main_layout.addWidget(self.status_label)
        
        # 版本标签
        self.version_label = QLabel(f'版本: {self.current_version}')
        self.version_label.setAlignment(Qt.AlignRight)
        self.version_label.setStyleSheet('font-size: 12px; color: gray; margin: 5px;')
        self.version_label.setCursor(QCursor(Qt.ArrowCursor))
        self.version_label.mousePressEvent = self.on_version_label_clicked
        main_layout.addWidget(self.version_label)
        
        # 连接文件列表选择信号
        self.file_list_widget.itemSelectionChanged.connect(self.on_selection_changed)
    
    def select_pdf_files(self):
        """
        选择PDF文件（支持多选）
        """
        file_paths, _ = QFileDialog.getOpenFileNames(
            self, '选择PDF文件', '', 'PDF文件 (*.pdf)'
        )
        if file_paths:
            self.add_pdf_files(file_paths)
    
    def add_pdf_files(self, file_paths):
        """
        添加PDF文件到列表
        :param file_paths: PDF文件路径列表
        """
        added_count = 0
        for file_path in file_paths:
            # 检查文件是否已存在
            if file_path not in self.pdf_files:
                self.pdf_files.append(file_path)
                item = QListWidgetItem(os.path.basename(file_path))
                item.setToolTip(file_path)
                self.file_list_widget.addItem(item)
                added_count += 1
        
        if added_count > 0:
            # 设置默认输出目录为第一个文件所在目录
            if not self.output_dir and self.pdf_files:
                self.output_dir = os.path.dirname(self.pdf_files[0])
                self.output_dir_label.setText(f'输出目录: {self.output_dir}')
                self.output_dir_label.setStyleSheet('color: black;')
            
            self.update_ui_state()
            self.status_label.setText(f'已添加 {len(self.pdf_files)} 个文件')
    
    def remove_selected_files(self):
        """
        移除选中的文件
        """
        selected_items = self.file_list_widget.selectedItems()
        for item in selected_items:
            index = self.file_list_widget.row(item)
            self.file_list_widget.takeItem(index)
            del self.pdf_files[index]
        
        self.update_ui_state()
        self.status_label.setText(f'已移除选中文件，剩余 {len(self.pdf_files)} 个文件')
    
    def clear_all_files(self):
        """
        清空所有文件
        """
        self.pdf_files.clear()
        self.file_list_widget.clear()
        self.output_dir = ""
        self.output_dir_label.setText('输出目录: 未设置')
        self.output_dir_label.setStyleSheet('color: gray;')
        self.update_ui_state()
        self.status_label.setText('已清空文件列表')
    
    def on_selection_changed(self):
        """
        文件列表选择变化时的处理
        """
        has_selection = len(self.file_list_widget.selectedItems()) > 0
        self.remove_button.setEnabled(has_selection)
    
    def select_output_directory(self):
        """
        选择输出目录
        """
        dir_path = QFileDialog.getExistingDirectory(
            self, '选择输出目录', self.output_dir if self.output_dir else ''
        )
        if dir_path:
            self.output_dir = dir_path
            self.output_dir_label.setText(f'输出目录: {self.output_dir}')
            self.output_dir_label.setStyleSheet('color: black;')
    
    def update_ui_state(self):
        """
        更新UI状态
        """
        has_files = len(self.pdf_files) > 0
        has_output_dir = bool(self.output_dir)
        self.convert_button.setEnabled(has_files and has_output_dir)
        self.clear_button.setEnabled(has_files)
        self.remove_button.setEnabled(len(self.file_list_widget.selectedItems()) > 0)
    
    def load_settings(self):
        """
        加载保存的设置
        """
        # 加载转换模式
        conversion_mode = self.settings.value('conversion_mode', 'screenshot')
        index = self.mode_combo.findData(conversion_mode)
        if index >= 0:
            self.mode_combo.setCurrentIndex(index)
            self.on_conversion_mode_changed(index)

        # 加载DPI设置
        dpi = self.settings.value('dpi', 300, type=int)
        self.dpi_spinbox.setValue(dpi)

        # 加载OCR设置
        ocr_enabled = self.settings.value('ocr_enabled', False, type=bool)
        self.ocr_checkbox.setChecked(ocr_enabled)
        
        ocr_engine = self.settings.value('ocr_engine', 'rapidocr')
        engine_index = self.ocr_engine_combo.findData(ocr_engine)
        if engine_index >= 0:
            self.ocr_engine_combo.setCurrentIndex(engine_index)

        # 加载自动打开文件选项
        auto_open = self.settings.value('auto_open', True, type=bool)
        self.auto_open_checkbox.setChecked(auto_open)

        # 加载页边距设置
        margin_top = self.settings.value('margin_top', 0, type=int)
        margin_bottom = self.settings.value('margin_bottom', 0, type=int)
        margin_left = self.settings.value('margin_left', 0, type=int)
        margin_right = self.settings.value('margin_right', 0, type=int)

        self.margin_top_spinbox.setValue(margin_top)
        self.margin_bottom_spinbox.setValue(margin_bottom)
        self.margin_left_spinbox.setValue(margin_left)
        self.margin_right_spinbox.setValue(margin_right)

    def save_settings(self):
        """
        保存当前设置
        """
        # 保存转换模式
        conversion_mode = self.mode_combo.itemData(self.mode_combo.currentIndex())
        self.settings.setValue('conversion_mode', conversion_mode)

        # 保存DPI设置
        self.settings.setValue('dpi', self.dpi_spinbox.value())

        # 保存OCR设置
        self.settings.setValue('ocr_enabled', self.ocr_checkbox.isChecked())
        ocr_engine = self.ocr_engine_combo.itemData(self.ocr_engine_combo.currentIndex())
        if ocr_engine:
            self.settings.setValue('ocr_engine', ocr_engine)

        # 保存自动打开文件选项
        self.settings.setValue('auto_open', self.auto_open_checkbox.isChecked())

        # 保存页边距设置
        self.settings.setValue('margin_top', self.margin_top_spinbox.value())
        self.settings.setValue('margin_bottom', self.margin_bottom_spinbox.value())
        self.settings.setValue('margin_left', self.margin_left_spinbox.value())
        self.settings.setValue('margin_right', self.margin_right_spinbox.value())
    
    def closeEvent(self, event):
        """
        窗口关闭事件，保存设置
        """
        self.save_settings()
        event.accept()
    
    def generate_output_path(self, pdf_path, index=0, used_paths=None):
        """
        生成输出文件路径，处理文件名冲突
        :param pdf_path: 输入PDF文件路径
        :param index: 冲突时的索引
        :param used_paths: 已使用的输出路径集合，用于避免同批次冲突
        :return: 输出Word文件路径
        """
        base_name = os.path.splitext(os.path.basename(pdf_path))[0]
        if index > 0:
            output_name = f"{base_name}_{index}.docx"
        else:
            output_name = f"{base_name}.docx"
        
        output_path = os.path.join(self.output_dir, output_name)
        
        # 检查文件是否已存在于磁盘上，或在同批次中已被使用
        if os.path.exists(output_path) or (used_paths and output_path in used_paths):
            return self.generate_output_path(pdf_path, index + 1, used_paths)
        
        # 调试信息
        print(f"[DEBUG] PDF: {pdf_path} -> Output: {output_path}")
        
        return output_path
    
    def update_progress(self, current, total, file_name=""):
        """
        更新进度条
        """
        progress = int((current / total) * 100)
        self.progress_bar.setValue(progress)
        if file_name:
            self.status_label.setText(f'正在转换: {file_name} ({current}/{total})')
        else:
            self.status_label.setText(f'转换进度: {current}/{total}')
    
    def start_batch_conversion(self):
        """
        开始批量转换
        """
        if not self.pdf_files:
            QMessageBox.warning(self, '警告', '请先添加PDF文件')
            return

        if not self.output_dir:
            QMessageBox.warning(self, '警告', '请先设置输出目录')
            return

        # 获取转换模式
        conversion_mode = self.mode_combo.itemData(self.mode_combo.currentIndex())

        # 获取DPI设置（仅截图模式使用）
        dpi = self.dpi_spinbox.value() if conversion_mode == 'screenshot' else 300

        # 获取页边距设置（截图模式和OCR模式使用）
        margins = {
            'top': self.margin_top_spinbox.value(),
            'bottom': self.margin_bottom_spinbox.value(),
            'left': self.margin_left_spinbox.value(),
            'right': self.margin_right_spinbox.value()
        }

        # 获取OCR设置（仅文本模式）
        use_ocr = False
        ocr_engine = 'rapidocr'
        if conversion_mode == 'text' and self.ocr_checkbox.isChecked():
            ocr_engine = self.ocr_engine_combo.itemData(self.ocr_engine_combo.currentIndex())
            if ocr_engine and self.ocr_engine_info['has_engine']:
                use_ocr = True
            else:
                # 引擎不可用，提示用户
                error_detail = ''
                if 'errors' in self.ocr_engine_info and self.ocr_engine_info['errors']:
                    error_detail = '\n\n错误详情:\n'
                    for engine, error in self.ocr_engine_info['errors'].items():
                        error_detail += f'{engine}: {error[:100]}...\n'
                
                QMessageBox.information(
                    self,
                    'OCR引擎未安装或初始化失败',
                    'OCR功能需要安装额外的库。\n\n'
                    '推荐方案（无需VC++运行库）：\n'
                    '1. 安装 Tesseract 软件：\n'
                    '   https://github.com/UB-Mannheim/tesseract/wiki\n'
                    '2. 安装 Python 依赖：\n'
                    '   pip install pytesseract Pillow\n\n'
                    '其他方案：\n'
                    'pip install rapidocr-onnxruntime（需要VC++运行库）\n'
                    'pip install paddleocr paddlepaddle\n\n'
                    '安装完成后重新启动程序即可使用OCR功能。'
                    + error_detail
                )
                use_ocr = False

        # 显示进度条
        self.progress_bar.setVisible(True)
        self.progress_bar.setValue(0)
        self.convert_button.setEnabled(False)

        # 转换统计
        success_count = 0
        failed_count = 0
        failed_files = []

        # 跟踪已使用的输出路径，避免同批次文件名冲突
        used_output_paths = set()

        total_files = len(self.pdf_files)
        
        # 显示开始批量转换的提示
        if conversion_mode == 'text':
            if use_ocr:
                mode_name = "OCR模式"
            else:
                mode_name = "文本模式"
        else:
            mode_name = "截图模式"
        self.status_label.setText(f'开始{mode_name}批量转换，共 {total_files} 个文件...')
        QApplication.processEvents()  # 保持UI响应

        for i, pdf_path in enumerate(self.pdf_files):
            file_name = os.path.basename(pdf_path)
            self.status_label.setText(f'正在转换 ({i+1}/{total_files}): {file_name}')

            # 生成输出路径（传入已使用路径集合避免冲突）
            output_path = self.generate_output_path(pdf_path, used_paths=used_output_paths)
            used_output_paths.add(output_path)

            try:
                # 根据转换模式调用不同的转换函数
                if conversion_mode == 'text':
                    if use_ocr:
                        # OCR模式
                        self.status_label.setText(f'正在转换 (OCR模式) ({i+1}/{total_files}): {file_name}')
                        self.progress_bar.setValue(0)
                        QApplication.processEvents()
                        
                        # 创建线程执行OCR转换
                        conversion_result = [False]
                        
                        def convert_ocr_in_thread():
                            nonlocal conversion_result
                            conversion_result[0] = pdf_to_word_with_ocr(
                                pdf_path,
                                output_path,
                                engine_name=ocr_engine,
                                extraction_mode='mixed',
                                margins=margins,
                                progress_callback=lambda c, t, fn=file_name: self.update_progress(c, t, fn)
                            )
                        
                        # 启动转换线程
                        convert_thread = threading.Thread(target=convert_ocr_in_thread)
                        convert_thread.daemon = True
                        convert_thread.start()
                        
                        # 等待转换完成，同时更新UI
                        while convert_thread.is_alive():
                            QApplication.processEvents()
                            import time
                            time.sleep(0.1)
                            self.status_label.setText(f'正在转换 (OCR模式) ({i+1}/{total_files}): {file_name}')
                            # 模拟进度更新
                            current_progress = self.progress_bar.value()
                            if current_progress < 95:
                                self.progress_bar.setValue(current_progress + 5)
                        
                        success = conversion_result[0]
                        self.progress_bar.setValue(100)
                        QApplication.processEvents()
                    else:
                        # 普通文本模式（pdf2docx）- 使用后台线程避免UI卡住
                        self.status_label.setText(f'正在转换 (文本模式) ({i+1}/{total_files}): {file_name}')
                        self.progress_bar.setValue(0)
                        QApplication.processEvents()  # 保持UI响应
                        
                        # 创建一个线程来执行转换
                        conversion_result = [False]
                        
                        def convert_in_thread():
                            nonlocal conversion_result
                            conversion_result[0] = pdf_to_word_with_pdf2docx(
                                pdf_path,
                                output_path,
                                progress_callback=lambda c, t, fn=file_name: self.update_progress(c, t, fn)
                            )
                        
                        # 启动转换线程
                        convert_thread = threading.Thread(target=convert_in_thread)
                        convert_thread.daemon = True
                        convert_thread.start()
                        
                        # 等待转换完成，同时更新UI
                        while convert_thread.is_alive():
                            # 每100毫秒更新一次UI
                            QApplication.processEvents()
                            import time
                            time.sleep(0.1)
                            # 显示处理中的状态
                            self.status_label.setText(f'正在转换 (文本模式) ({i+1}/{total_files}): {file_name}')
                            # 模拟进度更新
                            current_progress = self.progress_bar.value()
                            if current_progress < 95:
                                self.progress_bar.setValue(current_progress + 5)
                        
                        success = conversion_result[0]
                        # 转换完成，设置进度为100%
                        self.progress_bar.setValue(100)
                        QApplication.processEvents()
                else:
                    # 截图模式
                    success = pdf_to_word_with_screenshots(
                        pdf_path,
                        output_path,
                        dpi=dpi,
                        margins=margins,
                        progress_callback=lambda c, t, fn=file_name: self.update_progress(c, t, fn)
                    )

                if success:
                    success_count += 1
                    # 自动打开文件（如果用户选择）
                    if self.auto_open_checkbox.isChecked() and i == total_files - 1:
                        try:
                            self.open_file(output_path)
                        except Exception as e:
                            print(f'打开文件失败: {str(e)}')
                else:
                    failed_count += 1
                    failed_files.append(file_name)

            except Exception as e:
                failed_count += 1
                failed_files.append(file_name)
                print(f'转换失败 {file_name}: {str(e)}')

            # 更新总进度
            total_progress = int(((i + 1) / total_files) * 100)
            self.progress_bar.setValue(total_progress)

        # 显示结果
        if conversion_mode == 'text':
            if use_ocr:
                mode_name = "OCR模式"
            else:
                mode_name = "文本模式"
        else:
            mode_name = "截图模式"
        result_msg = f"{mode_name}批量转换完成！\n\n成功: {success_count} 个\n失败: {failed_count} 个"
        if failed_files:
            result_msg += f"\n\n失败的文件:\n" + "\n".join(failed_files)

        if failed_count == 0:
            QMessageBox.information(self, '转换完成', result_msg)
        else:
            QMessageBox.warning(self, '转换完成（部分失败）', result_msg)

        self.status_label.setText(f'转换完成 - 成功: {success_count}, 失败: {failed_count}')
        self.progress_bar.setVisible(False)
        self.convert_button.setEnabled(True)
    
    def check_updates(self):
        """
        后台检查更新
        """
        def update_callback(has_update, latest_version, should_prompt):
            # 通过信号发射器将结果发送到主线程
            self.update_signal_emitter.update_checked.emit(has_update, latest_version, should_prompt)
        
        thread = threading.Thread(
            target=check_updates_in_background,
            args=(self.update_checker, update_callback)
        )
        thread.daemon = True
        thread.start()
    
    def on_update_checked(self, has_update, latest_version, should_prompt):
        """
        更新检查完成后的回调（在主线程中执行）
        :param has_update: 是否有更新
        :param latest_version: 最新版本号
        :param should_prompt: 是否应该提示更新
        """
        if has_update and should_prompt:
            # 显示更新提示对话框
            dialog = UpdateDialog(
                self,
                current_version=self.current_version,
                latest_version=latest_version,
                qr_code_url="https://static-mp-3141b5af-f962-41dd-a6cd-4a4a7aecff39.next.bspapp.com/pdf2wordpro/updatelog.png"
            )
            dialog.exec_()
        # 更新版本标签状态
        self.check_update_status()
    
    def check_update_status(self):
        """
        检查版本状态并更新版本标签
        """
        has_update, latest_version = self.update_checker.check_update_status()
        if has_update:
            # 有更新时：显示蓝色，设置手形光标，可点击
            self.version_label.setText(f'版本: {self.current_version} (有更新)')
            self.version_label.setStyleSheet('font-size: 12px; color: blue; margin: 5px; text-decoration: underline;')
            self.version_label.setCursor(QCursor(Qt.PointingHandCursor))
        else:
            # 无更新时：显示灰色，设置默认光标，不可点击
            self.version_label.setText(f'版本: {self.current_version}')
            self.version_label.setStyleSheet('font-size: 12px; color: gray; margin: 5px;')
            self.version_label.setCursor(QCursor(Qt.ArrowCursor))

    def _init_ocr_engine_combo(self):
        """
        初始化OCR引擎下拉框
        """
        self.ocr_engine_combo.clear()
        
        if self.ocr_engine_info['has_engine']:
            for engine_name in self.ocr_engine_info['available']:
                self.ocr_engine_combo.addItem(engine_name, engine_name.lower())
        else:
            self.ocr_engine_combo.addItem('无可用引擎（请安装OCR库）', '')
            # 显示安装提示
            tooltip_text = 'OCR功能需要安装额外的库。\n\n'
            
            # 显示具体的错误信息
            if hasattr(self, 'ocr_engine_info') and 'errors' in self.ocr_engine_info:
                tooltip_text += '错误信息:\n'
                for engine, error in self.ocr_engine_info['errors'].items():
                    tooltip_text += f'{engine}: {error}\n'
                tooltip_text += '\n'
            
            tooltip_text += '推荐方案（无需VC++运行库）：\n'
            tooltip_text += '1. 安装 Tesseract 软件：\n'
            tooltip_text += '   https://github.com/UB-Mannheim/tesseract/wiki\n'
            tooltip_text += '2. pip install pytesseract Pillow\n\n'
            tooltip_text += '其他方案：\n'
            tooltip_text += 'pip install rapidocr-onnxruntime（需要VC++运行库）\n'
            tooltip_text += 'pip install paddleocr paddlepaddle'
            
            self.ocr_checkbox.setToolTip(tooltip_text)
    
    def on_conversion_mode_changed(self, index):
        """
        转换模式切换事件
        :param index: 选择的模式索引
        """
        mode = self.mode_combo.itemData(index)
        if mode == 'text':
            # 文本模式：禁用DPI和页边距设置，启用OCR选项
            self.dpi_spinbox.setEnabled(False)
            self.margin_top_spinbox.setEnabled(False)
            self.margin_bottom_spinbox.setEnabled(False)
            self.margin_left_spinbox.setEnabled(False)
            self.margin_right_spinbox.setEnabled(False)
            
            # 启用OCR选项（如果有可用引擎）
            if self.ocr_engine_info['has_engine']:
                self.ocr_checkbox.setEnabled(True)
        else:
            # 截图模式：启用DPI和页边距设置，禁用OCR选项
            self.dpi_spinbox.setEnabled(True)
            self.margin_top_spinbox.setEnabled(True)
            self.margin_bottom_spinbox.setEnabled(True)
            self.margin_left_spinbox.setEnabled(True)
            self.margin_right_spinbox.setEnabled(True)
            
            # 禁用OCR选项
            self.ocr_checkbox.setEnabled(False)
            self.ocr_checkbox.setChecked(False)
            self.ocr_engine_combo.setEnabled(False)
    
    def on_ocr_state_changed(self, state):
        """
        OCR复选框状态改变事件
        :param state: 复选框状态
        """
        is_checked = state == Qt.Checked
        self.ocr_engine_combo.setEnabled(is_checked)

    def on_version_label_clicked(self, event):
        """
        版本标签点击事件
        """
        has_update, latest_version = self.update_checker.check_update_status()
        if has_update:
            # 显示更新提示对话框
            dialog = UpdateDialog(
                self,
                current_version=self.current_version,
                latest_version=latest_version,
                qr_code_url="https://static-mp-3141b5af-f962-41dd-a6cd-4a4a7aecff39.next.bspapp.com/pdf2wordpro/updatelog.png"
            )
            dialog.exec_()
            # 重新检查版本状态
            self.check_update_status()
    
    def open_file(self, file_path):
        """
        跨平台打开文件
        :param file_path: 文件路径
        """
        system = platform.system()
        try:
            if system == 'Windows':
                os.startfile(file_path)
            elif system == 'Darwin':  # macOS
                subprocess.call(['open', file_path])
            else:  # Linux
                subprocess.call(['xdg-open', file_path])
        except Exception as e:
            print(f'打开文件失败: {str(e)}')


if __name__ == '__main__':
    app = QApplication(sys.argv)
    app.setStyle('Fusion')  # 使用Fusion风格，看起来更现代
    window = PDF2WordConverter()
    window.show()
    sys.exit(app.exec_())
