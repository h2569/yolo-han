
from PyQt5.QtGui import QIcon
from PyQt5.QtWidgets import QMainWindow


class BaseWindow(QMainWindow):
    def __init__(self):
        super(BaseWindow, self).__init__()

        # 设置窗口属性
        self.setFixedSize(704, 767)
        self.setWindowTitle('试卷批改软件')
        self.setWindowIcon(QIcon('res/pics/icon.ico'))
