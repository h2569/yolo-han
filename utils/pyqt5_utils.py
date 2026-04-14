
from PyQt5.QtWidgets import QLabel, QPushButton, QSlider, QVBoxLayout
from PyQt5.QtCore import QPoint, QRect, Qt, QSize, pyqtSignal
from PyQt5.QtGui import QPainter, QPen, QIcon, QFont, QPixmap
from PyQt5.Qt import QFile, QTextStream


class ShowLabel(QLabel):
    """自定义QLabel"""

    def __init__(self):
        super(ShowLabel, self).__init__()
        self.setFixedSize(640, 360)
        self.setAlignment(Qt.AlignCenter)

        # 专门用来显示答题卡的QLabel
        self.card_label = QLabel(self)
        self.card_label.setFixedSize(248, 350)
        self.card_label.setScaledContents(True)
        self.card_label.move(50, 25)
        self.card_label.hide()

        self.number_label = QLabel(self)           # 显示准考证号识别区域图片
        self.number_label.setFixedSize(200, 150)
        self.number_label.move(295, 25)
        self.number_label.hide()
        self.choice_label = QLabel(self)           # 显示选择题识别区域图片
        self.choice_label.move(295, 175)
        self.choice_label.setFixedSize(300, 200)
        self.choice_label.hide()

        # 图像上的提示文字
        self.show_text = ''
        self.verify_text = ''                       # 显示验证次数
        self.number_text = ''                       # 显示准考证号

        # 字体格式
        self.font1 = QFont('Arial', pointSize=13)
        self.font2 = QFont('Arial', pointSize=13)

        self.set_original_text()

    def set_card_label_pixmap(self, path):
        pixmap = QPixmap(path)
        self.card_label.setPixmap(pixmap)
        self.card_label.show()

    def set_number_label_pixmap(self, pixmap):
        self.number_label.setPixmap(pixmap)
        self.number_label.show()

    def set_choice_label_pixmap(self, pixmap):
        self.choice_label.setPixmap(pixmap)
        self.choice_label.show()

    def set_original_text(self):
        """最开始就显示的文字"""
        font = QFont("Arial Black", pointSize=50)
        self.setText("答题卡识别区域")
        self.setFont(font)

    def set_show_text(self, s):
        """
        如果正准备检测，则显示请点击识别按钮。
        如果检测到答题卡，则显示学生编号。
        没有检测到，则显示未检测到答题卡。
        """
        self.show_text = s
        self.update()

    def set_verify_text(self, s):
        """显示当前答题卡已验证的次数"""
        self.verify_text = s
        self.update()

    def set_number_text(self, s):
        """显示当前已检测的答题卡数量"""
        self.number_text = s
        self.update()

    def clear(self):
        self.show_text= ""
        self.verify_text = ""
        self.number_text = ""
        self.update()

    def paintEvent(self, event):
        """在屏幕上绘制文本"""
        super().paintEvent(event)

        painter = QPainter(self)
        painter.setPen(QPen(Qt.black, 1, Qt.SolidLine))
        painter.setFont(self.font1)
        painter.drawText(0, 0, self.width(), self.height(), 0, self.show_text)
        # painter.setFont(self.font2)
        # painter.drawText(0, int(self.height()-20), self.width(), self.height(), 0, self.verify_text)
        painter.setFont(self.font2)
        painter.drawText(int(self.width()-130), 0, self.width(), self.height(), 0, self.number_text)
        

def read_qss(path):
    file = QFile(path)
    file.open(QFile.ReadOnly)
    return QTextStream(file).readAll()
    
'''
@File    :   pyqt5_utils.py
@Author  :   la vie est belle
@Blog    :   https://pyqt5.blog.csdn.net
@Zhihu   :   https://www.zhihu.com/people/la-vie-est-belle
@Note    :   该代码仅用于学习交流，请勿用于商业项目！
'''

