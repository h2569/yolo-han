import sys
import os
# 【最强路径修复：自动把项目根目录加入Python路径】
CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
ROOT_DIR = os.path.dirname(CURRENT_DIR)
sys.path.insert(0, ROOT_DIR)

import cv2 as cv
import numpy as np

# 现在一定能导入！
from utils.opencv_utils import sharpen, blur, set_contrast_brightness

from PyQt5.QtCore import pyqtSignal, Qt
from PyQt5.QtGui import QPixmap, QImage, QIcon
from PyQt5.QtWidgets import QHBoxLayout, QVBoxLayout, QPushButton, QLabel, QDialog, QSpinBox, QLayout, QDoubleSpinBox


class AdjustWindow(QDialog):
    ok_signal = pyqtSignal(int, int, int, int, float)

    def __init__(self, pix):
        super(AdjustWindow, self).__init__()
        self.setWindowTitle('试卷批改软件')
        icon_path = os.path.join(ROOT_DIR, "res/pics/icon.ico")
        if os.path.exists(icon_path):
            self.setWindowIcon(QIcon(icon_path))

        # 控件
        self.img_label = QLabel()
        self.img_label.setFixedSize(248, 350)
        self.img_label.setScaledContents(True)
        self.img_label.setAlignment(Qt.AlignCenter)

        self.gaussian_value_label = QLabel('1')
        self.thresh_value_label = QLabel('127')

        self.sharpen_spin = QSpinBox()
        self.sharpen_spin.setRange(0, 10)
        self.sharpen_spin.setValue(0)

        self.brightness_spin = QSpinBox()
        self.brightness_spin.setMaximum(255)
        self.brightness_spin.setMinimum(-255)
        self.brightness_spin.setValue(0)

        self.contrast_spin = QDoubleSpinBox()
        self.contrast_spin.setSingleStep(0.1)
        self.contrast_spin.setValue(1)
        self.contrast_spin.setRange(0.1, 5.0)

        self.gaussian_spin = QSpinBox()
        self.gaussian_spin.setRange(1, 11)
        self.gaussian_spin.setSingleStep(2)
        self.gaussian_spin.setValue(1)

        self.thresh_spin = QSpinBox()
        self.thresh_spin.setRange(0, 255)
        self.thresh_spin.setValue(127)

        self.re_btn = QPushButton('重新调整')
        self.ok_btn = QPushButton('确定参数')

        self.pix = pix
        self.frame = None

        self.main()

    def main(self):
        self.init_signal()
        self.init_layout()
        self.show_test_img_slot()

    def init_signal(self):
        self.sharpen_spin.valueChanged.connect(self.adjust_slot)
        self.brightness_spin.valueChanged.connect(self.adjust_slot)
        self.contrast_spin.valueChanged.connect(self.adjust_slot)
        self.gaussian_spin.valueChanged.connect(self.adjust_slot)
        self.thresh_spin.valueChanged.connect(self.adjust_slot)

        self.re_btn.clicked.connect(self.start_over_slot)
        self.ok_btn.clicked.connect(self.ok_slot)

    def init_layout(self):
        h1_layout = QHBoxLayout()
        h2_layout = QHBoxLayout()
        h3_layout = QHBoxLayout()
        h4_layout = QHBoxLayout()
        h5_layout = QHBoxLayout()
        h6_layout = QHBoxLayout()
        v_layout = QVBoxLayout()

        h1_layout.addWidget(QLabel('高斯模糊：'))
        h1_layout.addWidget(self.gaussian_spin)
        h2_layout.addWidget(QLabel('阈值调整：'))
        h2_layout.addWidget(self.thresh_spin)
        h3_layout.addWidget(QLabel('锐化：'))
        h3_layout.addWidget(self.sharpen_spin)
        h4_layout.addWidget(QLabel('亮度：'))
        h4_layout.addWidget(self.brightness_spin)
        h5_layout.addWidget(QLabel('对比度：'))
        h5_layout.addWidget(self.contrast_spin)
        h6_layout.addWidget(self.re_btn)
        h6_layout.addWidget(self.ok_btn)
        v_layout.addWidget(self.img_label)
        v_layout.addLayout(h1_layout)
        v_layout.addLayout(h2_layout)
        v_layout.addLayout(h3_layout)
        v_layout.addLayout(h4_layout)
        v_layout.addLayout(h5_layout)
        v_layout.addLayout(h6_layout)
        v_layout.setSizeConstraint(QLayout.SetFixedSize)

        self.setLayout(v_layout)

    def show_test_img_slot(self):
        self.img_label.setPixmap(self.pix)
        image = self.pix.toImage()
        image = image.convertToFormat(QImage.Format_RGBA8888)
        width = image.width()
        height = image.height()
        buffer = image.bits().asarray(width * height * 4)
        self.frame = np.frombuffer(buffer, dtype=np.uint8).reshape((height, width, 4))
        self.frame = cv.resize(self.frame, (600, 800))

    def adjust_slot(self):
        if self.frame is None:
            return
        frame = np.array(self.frame)
        thresh = self.adjust_img(frame)
        width = thresh.shape[1]
        height = thresh.shape[0]
        img = QImage(thresh.data, width, height, QImage.Format_Grayscale8)
        self.img_label.setPixmap(QPixmap.fromImage(img))

    def adjust_img(self, frame):
        frame = sharpen(frame, self.sharpen_spin.value())
        frame = blur(frame, self.gaussian_spin.value())
        frame = set_contrast_brightness(frame, self.contrast_spin.value(), self.brightness_spin.value())
        frame_gray = cv.cvtColor(frame, cv.COLOR_BGR2GRAY)
        ret, thresh = cv.threshold(frame_gray, self.thresh_spin.value(), 255, cv.THRESH_BINARY_INV)
        return thresh

    def start_over_slot(self):
        self.gaussian_spin.setValue(1)
        self.thresh_spin.setValue(127)
        self.sharpen_spin.setValue(0)
        self.brightness_spin.setValue(0)
        self.contrast_spin.setValue(1.0)
        self.adjust_slot()

    def ok_slot(self):
        self.ok_signal.emit(
            self.gaussian_spin.value(),
            self.thresh_spin.value(),
            self.sharpen_spin.value(),
            self.brightness_spin.value(),
            self.contrast_spin.value()
        )
        self.close()