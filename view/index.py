
import os
import sys
import time

# --- 1. 处理路径逻辑：确保能找到 utils 和 threads ---
# 获取当前 index.py 的绝对路径 (D:\...\view\index.py)
current_file_path = os.path.abspath(__file__)
# 获取 index.py 所在的目录 (D:\...\view)
view_dir = os.path.dirname(current_file_path)
# 获取项目根目录 (D:\...\Answer Card Recognition)
project_root = os.path.dirname(view_dir)

# 将项目根目录加入 sys.path
if project_root not in sys.path:
    sys.path.insert(0, project_root)

import cv2 as cv
import numpy as np

# 从根目录导入模块
from utils.pyqt5_utils import ShowLabel
from threads import RecThread

from view.base import BaseWindow
from view.adjust import AdjustWindow

from PyQt5.QtCore import pyqtSignal, Qt
from PyQt5.QtGui import QPixmap, QImage, QBrush, QColor, QPainter
from PyQt5.QtWidgets import QApplication, QWidget, QHBoxLayout, QVBoxLayout, QMessageBox, QTableWidget, \
    QPushButton, QLineEdit, QTableWidgetItem, QFileDialog, QAbstractItemView

import openpyxl
from openpyxl.styles import Font, colors


class IndexWindow(BaseWindow):
    """首页窗口"""
    set_region_signal = pyqtSignal()
    device_num = 0

    def __init__(self):
        super(IndexWindow, self).__init__()

        # 控件初始化
        self.central_widget = QWidget()
        self.show_widget = QWidget()
        self.data_widget = QWidget()
        self.operate_widget = QWidget()

        self.show_label = ShowLabel()
        self.data_table = QTableWidget()

        self.answer_file_btn = QPushButton('点击选择')
        self.answer_card_dir_btn = QPushButton('点击选择')
        self.adjust_img_btn = QPushButton('图像调整')
        self.start_stop_btn = QPushButton('开始识别')
        self.get_excel_btn = QPushButton('导出成绩')

        self.answer_file_path_line = QLineEdit()
        self.answer_card_dir_path_line = QLineEdit()
        self.answer_file_path_line.setPlaceholderText('此处填入答案文件路径')
        self.answer_card_dir_path_line.setPlaceholderText('此处填入答题卡所在文件夹路径')

        self.frame = None

        # 实例化识别线程
        # 注意：这里会触发 threads.py 里的 open('./settings/config.json')
        self.rec_thread = RecThread(self)
        self.rec_thread.rec_signal.connect(self.rec_slot)
        self.rec_thread.verify_num_signal.connect(self.show_verify_num_slot)

        self.adjust_window = None
        self.answer_dict = {}
        self.card_path_list = []
        self.count = 0
        self.failed_list = []

        self.main()

    def main(self):
        self.init_central_widget()

    def init_central_widget(self):
        self.init_show_widget()
        self.init_operate_widget()
        self.init_data_widget()

        v_layout = QVBoxLayout()
        v_layout.addWidget(self.show_widget)
        v_layout.addWidget(self.operate_widget)
        v_layout.addWidget(self.data_widget)

        self.central_widget.setLayout(v_layout)
        self.setCentralWidget(self.central_widget)

    def init_show_widget(self):
        h_layout = QHBoxLayout()
        h_layout.addWidget(self.show_label)
        self.show_widget.setLayout(h_layout)

    def init_data_widget(self):
        self.data_table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.data_widget.setMinimumHeight(200)
        v_layout = QVBoxLayout()
        v_layout.addWidget(self.data_table)
        self.data_widget.setLayout(v_layout)

    def init_operate_widget(self):
        self.adjust_img_btn.setEnabled(False)
        self.adjust_img_btn.clicked.connect(self.show_adjust_window)
        self.answer_card_dir_btn.clicked.connect(self.get_answer_card_dir_slot)
        self.answer_file_btn.clicked.connect(self.get_answer_file_slot)
        self.start_stop_btn.clicked.connect(self.start_stop_rec_slot)
        self.get_excel_btn.clicked.connect(self.get_excel_slot)

        v_layout = QVBoxLayout()
        h1, h2, h3 = QHBoxLayout(), QHBoxLayout(), QHBoxLayout()

        h1.addWidget(self.answer_file_btn);
        h1.addWidget(self.answer_file_path_line)
        h2.addWidget(self.answer_card_dir_btn);
        h2.addWidget(self.answer_card_dir_path_line);
        h2.addWidget(self.adjust_img_btn)
        h3.addWidget(self.start_stop_btn);
        h3.addWidget(self.get_excel_btn)

        v_layout.addLayout(h1);
        v_layout.addLayout(h2);
        v_layout.addLayout(h3)
        self.operate_widget.setLayout(v_layout)

    def get_frame(self):
        card_path = self.card_path_list[self.count]
        background_pix = QPixmap(1280, 720)
        background_pix.fill(Qt.white)
        card_pix = QPixmap(card_path)

        painter = QPainter(background_pix)
        painter.drawPixmap(0, 0, 509, 720, card_pix)
        painter.end()

        image = background_pix.toImage().convertToFormat(QImage.Format_ARGB32)
        ptr = image.bits()
        ptr.setsize(image.width() * image.height() * 4)
        self.frame = np.frombuffer(ptr, dtype=np.uint8).reshape((image.height(), image.width(), 4))

    def get_answer_card_dir_slot(self):
        dir_path = QFileDialog.getExistingDirectory(self, "选择答题卡目录", ".", QFileDialog.ShowDirsOnly)
        if dir_path:
            self.answer_card_dir_path_line.setText(dir_path)
            self.card_path_list = [os.path.join(dir_path, f) for f in os.listdir(dir_path)
                                   if f.lower().endswith(('.jpg', '.png', '.jpeg'))]
            if self.card_path_list:
                self.show_label.set_show_text("请先调整图像，然后点击识别。")
                self.adjust_img_btn.setEnabled(True)

    def get_answer_file_slot(self):
        file_path, _ = QFileDialog.getOpenFileName(self, '选择文件', './', '文本文件(*.txt)')
        if file_path:
            try:
                with open(file_path, 'r', encoding='utf-8') as f:
                    lines = [l.strip() for l in f.readlines() if '-' in l]
                self.answer_dict = {l.split('-')[0]: [l.split('-')[1], l.split('-')[2]] for l in lines}
                self.answer_file_path_line.setText(file_path)
            except Exception as e:
                QMessageBox.critical(self, '错误', str(e))

    def show_adjust_window(self):
        if not self.card_path_list: return
        pix = QPixmap(self.card_path_list[self.count])
        self.adjust_window = AdjustWindow(pix)
        self.adjust_window.ok_signal.connect(self.set_adjust_value)
        self.adjust_window.exec_()

    def set_adjust_value(self, g, t, s, b, c):
        self.gaussian_value, self.thresh_value = g, t
        self.sharpen_value, self.brightness_value, self.contrast_value = s, b, c

    def start_stop_rec_slot(self):
        if self.start_stop_btn.text() == '开始识别':
            if not self.answer_dict or not self.card_path_list: return
            self.count = 0
            self.get_frame()
            self.start_stop_btn.setText('停止识别')
            self.rec_thread.flag = True
            self.rec_thread.start()
            self.data_table.setRowCount(0)
        else:
            self.start_stop_btn.setText('开始识别')
            self.rec_thread.flag = False

    def rec_slot(self, stu_num, num_roi, choice_list, choice_roi):
        if not stu_num or '已检测' in stu_num: return
        if '检测失败' in stu_num:
            self.rec_next_card()
            return
        row = self.data_table.rowCount()
        self.data_table.insertRow(row)
        self.data_table.setItem(row, 0, QTableWidgetItem(stu_num))
        self.rec_next_card()

    def rec_next_card(self):
        self.count += 1
        if self.count >= len(self.card_path_list):
            self.start_stop_rec_slot()
            QMessageBox.information(self, '完成', '识别完毕')
        else:
            self.get_frame()

    def show_verify_num_slot(self, num):
        self.show_label.set_verify_text(f'已验证{num}次' if num else "")

    def get_excel_slot(self):
        pass  # 导出逻辑省略


if __name__ == '__main__':
    # --- 2. 方案一核心：切换当前工作目录到项目根目录 ---
    # 这样 threads.py 中的 open('./settings/config.json') 就能正确指向根目录下的文件了
    os.chdir(project_root)
    # -------------------------------------------------------

    app = QApplication(sys.argv)
    idx = IndexWindow()
    idx.show()
    sys.exit(app.exec_())