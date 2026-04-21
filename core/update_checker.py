import json
import os
import sys
import threading
import requests
from PyQt5.QtWidgets import QDialog, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QApplication
from PyQt5.QtCore import Qt, QSettings
from PyQt5.QtGui import QPixmap


class UpdateChecker:
    """
    版本检查和更新管理类
    """
    
    def __init__(self, current_version=None):
        """
        初始化UpdateChecker
        :param current_version: 当前版本号，如果为None则从本地version.json获取
        """
        self.version_url = "https://static-mp-3141b5af-f962-41dd-a6cd-4a4a7aecff39.next.bspapp.com/pdf2wordpro/version.json"
        self.qr_code_url = "https://static-mp-3141b5af-f962-41dd-a6cd-4a4a7aecff39.next.bspapp.com/pdf2wordpro/updatelog.png"
        self.settings = QSettings('PDF2WordConverter', 'Settings')
        if current_version:
            self.current_version = current_version
        else:
            # 从本地version.json获取版本号
            self.current_version = self._get_local_version()
    
    def _get_local_version(self):
        """
        从本地version.json获取当前版本号
        :return: 当前版本号
        """
        try:
            # 尝试从多个可能的路径读取version.json
            possible_paths = []
            
            if getattr(sys, 'frozen', False):
                # 打包后的路径
                application_path = sys._MEIPASS
                possible_paths.append(os.path.join(application_path, 'version.json'))
                # 也尝试从exe所在目录读取
                exe_dir = os.path.dirname(os.path.abspath(sys.executable))
                possible_paths.append(os.path.join(exe_dir, 'version.json'))
            else:
                # 开发环境路径
                current_dir = os.path.dirname(os.path.abspath(__file__))
                project_dir = os.path.dirname(current_dir)
                possible_paths.append(os.path.join(project_dir, 'version.json'))
            
            # 尝试从所有可能的路径读取
            for version_file in possible_paths:
                if os.path.exists(version_file):
                    with open(version_file, 'r', encoding='utf-8') as f:
                        version_info = json.load(f)
                        return version_info.get('version', '0.0.1')
            
            # 如果所有路径都找不到，返回默认版本
            print("所有路径都找不到version.json文件")
            return '0.0.1'
        except Exception as e:
            print(f"获取本地版本号失败: {str(e)}")
            return '0.0.1'
    
    def check_for_updates(self, ignore_ignored=True):
        """
        检查是否有更新
        :param ignore_ignored: 是否忽略已忽略的版本
        :return: (has_update, latest_version, should_prompt) 元组
        """
        try:
            # 获取远程版本信息
            response = requests.get(self.version_url, timeout=5)
            response.raise_for_status()
            version_info = response.json()
            latest_version = version_info.get('version', '0.0.0')
            
            # 检查本地版本是否低于远程版本
            has_update = self._is_newer_version(latest_version, self.current_version)
            
            if not has_update:
                # 本地版本已是最新或更高，不需要提示
                return False, latest_version, False
            
            # 本地版本低于远程版本，需要判断是否提示
            if not ignore_ignored:
                return True, latest_version, True
            
            # 获取已忽略的版本号
            ignored_version = self.settings.value('ignored_version', '', type=str)
            
            if not ignored_version:
                # 没有忽略过任何版本，需要提示
                return True, latest_version, True
            
            # 比较忽略的版本号与远程版本号
            # 如果忽略的版本号 >= 远程版本号，不提示
            # 如果忽略的版本号 < 远程版本号，提示
            if self._is_newer_version(latest_version, ignored_version) or latest_version == ignored_version:
                # 远程版本号 > 忽略的版本号，需要提示
                return True, latest_version, True
            else:
                # 忽略的版本号 >= 远程版本号，不需要提示
                return True, latest_version, False
                
        except Exception as e:
            print(f"检查更新失败: {str(e)}")
            return False, self.current_version, False
    
    def _is_newer_version(self, version1, version2):
        """
        比较版本号
        :param version1: 版本号1
        :param version2: 版本号2
        :return: version1是否比version2新（version1 > version2）
        """
        try:
            v1_parts = list(map(int, version1.split('.')))
            v2_parts = list(map(int, version2.split('.')))
            
            # 对齐版本号长度
            max_length = max(len(v1_parts), len(v2_parts))
            v1_parts.extend([0] * (max_length - len(v1_parts)))
            v2_parts.extend([0] * (max_length - len(v2_parts)))
            
            # 逐位比较
            for i in range(max_length):
                if v1_parts[i] > v2_parts[i]:
                    return True
                elif v1_parts[i] < v2_parts[i]:
                    return False
            return False
        except Exception:
            # 版本号格式异常时，默认返回False
            return False
    
    def ignore_version(self, version):
        """
        忽略指定版本
        :param version: 要忽略的版本号
        """
        self.settings.setValue('ignored_version', version)
    
    def check_update_status(self):
        """
        直接比较本地和远程版本号
        :return: (has_update, latest_version)
        """
        try:
            response = requests.get(self.version_url, timeout=5)
            response.raise_for_status()
            version_info = response.json()
            latest_version = version_info.get('version', '0.0.0')
            has_update = self._is_newer_version(latest_version, self.current_version)
            return has_update, latest_version
        except Exception as e:
            print(f"检查更新状态失败: {str(e)}")
            return False, self.current_version


class UpdateDialog(QDialog):
    """
    更新提示对话框
    """
    
    def __init__(self, parent=None, current_version=None, latest_version=None, qr_code_url=None):
        """
        初始化UpdateDialog
        :param parent: 父窗口
        :param current_version: 当前版本号
        :param latest_version: 最新版本号
        :param qr_code_url: 二维码图片URL
        """
        super().__init__(parent)
        self.current_version = current_version
        self.latest_version = latest_version
        self.qr_code_url = qr_code_url
        self.update_checker = UpdateChecker(current_version)
        self.init_ui()
    
    def init_ui(self):
        """
        初始化用户界面
        """
        self.setWindowTitle('发现新版本')
        self.setFixedSize(400, 200)
        
        layout = QVBoxLayout()
        
        # 标题
        title_label = QLabel('发现新版本！')
        title_label.setAlignment(Qt.AlignCenter)
        title_label.setStyleSheet('font-size: 18px; font-weight: bold; margin: 10px;')
        layout.addWidget(title_label)
        
        # 版本信息
        version_info = QLabel(f'当前版本: {self.current_version}\n最新版本: {self.latest_version}')
        version_info.setAlignment(Qt.AlignCenter)
        version_info.setStyleSheet('margin: 10px;')
        layout.addWidget(version_info)
        
        # 按钮布局
        button_layout = QHBoxLayout()
        
        # 查看更新按钮
        self.view_button = QPushButton('查看更新')
        self.view_button.clicked.connect(self.view_update)
        button_layout.addWidget(self.view_button)
        
        # 忽略版本按钮
        self.ignore_button = QPushButton('忽略当前版本')
        self.ignore_button.clicked.connect(self.ignore_current_version)
        button_layout.addWidget(self.ignore_button)
        
        # 稍后提醒按钮
        self.later_button = QPushButton('稍后提醒')
        self.later_button.clicked.connect(self.close)
        button_layout.addWidget(self.later_button)
        
        layout.addLayout(button_layout)
        self.setLayout(layout)
    
    def view_update(self):
        """
        查看更新内容（显示二维码）
        """
        qr_dialog = QRCodeDialog(self, self.qr_code_url)
        qr_dialog.exec_()
    
    def ignore_current_version(self):
        """
        忽略当前版本
        """
        self.update_checker.ignore_version(self.latest_version)
        self.close()


class QRCodeDialog(QDialog):
    """
    二维码对话框
    """
    
    def __init__(self, parent=None, qr_code_url=None):
        """
        初始化QRCodeDialog
        :param parent: 父窗口
        :param qr_code_url: 二维码图片URL
        """
        super().__init__(parent)
        self.qr_code_url = qr_code_url
        self.init_ui()
    
    def init_ui(self):
        """
        初始化用户界面
        """
        self.setWindowTitle('更新内容')
        self.setFixedSize(300, 350)
        
        layout = QVBoxLayout()
        
        # 提示文本
        hint_label = QLabel('请扫描二维码查看更新内容')
        hint_label.setAlignment(Qt.AlignCenter)
        hint_label.setStyleSheet('margin: 10px;')
        layout.addWidget(hint_label)
        
        # 二维码图片
        self.qr_label = QLabel()
        self.qr_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(self.qr_label)
        
        # 关闭按钮
        close_button = QPushButton('关闭')
        close_button.clicked.connect(self.close)
        layout.addWidget(close_button)
        
        self.setLayout(layout)
        self.load_qr_code()
    
    def load_qr_code(self):
        """
        加载二维码图片
        """
        try:
            response = requests.get(self.qr_code_url, timeout=10)
            response.raise_for_status()
            pixmap = QPixmap()
            pixmap.loadFromData(response.content)
            # 调整图片大小
            pixmap = pixmap.scaled(250, 250, Qt.KeepAspectRatio, Qt.SmoothTransformation)
            self.qr_label.setPixmap(pixmap)
        except Exception as e:
            print(f"加载二维码失败: {str(e)}")
            self.qr_label.setText('无法加载二维码')


def check_updates_in_background(update_checker, callback):
    """
    后台检查更新
    :param update_checker: UpdateChecker实例
    :param callback: 回调函数
    """
    has_update, latest_version, should_prompt = update_checker.check_for_updates()
    callback(has_update, latest_version, should_prompt)
