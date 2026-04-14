'''
@File    :   main.py
@Author  :   la vie est belle
@Blog    :   https://pyqt5.blog.csdn.net
@Zhihu   :   https://www.zhihu.com/people/la-vie-est-belle
@Note    :   该代码仅用于学习交流，请勿用于商业项目！
'''
import sys
from view.index import IndexWindow
from utils.pyqt5_utils import read_qss
from PyQt5.QtWidgets import QApplication


if __name__ == '__main__':
    app = QApplication(sys.argv)

    # 设置界面风格
    qss = read_qss('./res/qss/flatwhite.css')
    app.setStyleSheet(qss)

    # 打开首页窗口
    window = IndexWindow()
    window.show()

    sys.exit(app.exec_())
