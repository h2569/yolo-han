'''
@File    :   threads.py
@Author  :   la vie est belle
@Blog    :   https://pyqt5.blog.csdn.net
@Zhihu    :  https://www.zhihu.com/people/la-vie-est-belle
'''
from utils.opencv_utils import get_stu_score, locate
from PyQt5.QtCore import QThread, pyqtSignal
from collections import Counter
import numpy as np
import cv2 as cv
import time
import json


class RecThread(QThread):
    rec_signal = pyqtSignal(str, list, list, list)
    verify_num_signal = pyqtSignal(int)

    def __init__(self, window):
        super(RecThread, self).__init__()
        self.window = window
        self.flag = True
        self.stu_number_set = set()             # 已经存在的stu_number将不被发送到主窗口显示
        self.stu_number_check_list = []         # 准考证号检测结果列表
        self.stu_choice_check_list = []         # 学生选择检测结果列表
        self.failed_count = 0                   # 识别失败次数

        with open('./settings/config.json', 'r') as f:   # 读取配置文件
            self.config = json.load(f)

    def run(self):
        while 1:
            if self.flag:
                if not self.window.frame.any():
                    continue

                # 图片统一调整为该大小
                frame = cv.resize(self.window.frame, (1280, 720))

                is_ok, test_roi = locate(frame,self.window.gaussian_value,
                                                self.window.thresh_value,
                                                self.window.sharpen_value,
                                                self.window.contrast_value,
                                                self.window.brightness_value)
                self.msleep(500)

                if is_ok:
                    self.failed_count = 0
                    stu_number, number_roi_resized, stu_choice_list, choice_roi_resized = get_stu_score(test_roi,
                                                                                                        self.window.gaussian_value,
                                                                                                        self.window.thresh_value,
                                                                                                        self.window.sharpen_value,
                                                                                                        self.window.contrast_value,
                                                                                                        self.window.brightness_value)
                    if stu_number and len(stu_number) == self.config['stu_number_length'] and stu_choice_list and stu_number:
                        self.stu_number_check_list.append(stu_number)
                        self.stu_choice_check_list.append(str(stu_choice_list))
                        # self.verify_num_signal.emit(len(self.stu_number_check_list))
                        print(f"当前答题卡已验证{str(len(self.stu_number_check_list))}次")

                        # 如果已经检测了配置文件中设置的次数，则取其中同元素最多的
                        if len(self.stu_number_check_list) == self.config['verify_num']:
                            stu_number_dict = dict(Counter(self.stu_number_check_list))
                            stu_choice_dict = dict(Counter(self.stu_choice_check_list))

                            # 选择识别相同次数最高的元素
                            most_stu_number = ''
                            last_value = 0
                            for key, value in stu_number_dict.items():
                                if value > last_value:
                                    most_stu_number = key
                                    last_value = value

                            confirm_stu_number = most_stu_number
                            print('最终确定准考证号：', confirm_stu_number)

                            most_stu_choice = ''
                            last_value = 0
                            for key, value in stu_choice_dict.items():
                                if value > last_value:
                                    most_stu_choice = key
                                    last_value = value

                            for s in self.stu_choice_check_list:
                                if str(s) == most_stu_choice:
                                    confirm_stu_choice = s
                                    print('最终确定的答案：', confirm_stu_choice)
                                    break

                            self.window.frame = np.array([0])           # 等待信号传送完毕，先暂时设置为空，否则新一轮循环会会直接使用上一张图片，导致验证错误。
                            self.stu_number_check_list = []
                            self.stu_choice_check_list = []
                            self.verify_num_signal.emit(0)

                            self.stu_number_set.add(stu_number)

                            number_roi_resized = cv.resize(number_roi_resized, (int(number_roi_resized.shape[1]/2), int(number_roi_resized.shape[0]/2)))
                            choice_roi_resized = cv.resize(choice_roi_resized, (int(choice_roi_resized.shape[1]/2), int(choice_roi_resized.shape[0]/2)))
                            self.rec_signal.emit(stu_number, list(number_roi_resized), stu_choice_list, list(choice_roi_resized))

                    # elif stu_number in self.stu_number_set:
                    #     self.stu_number_check_list = []
                    #     self.stu_choice_check_list = []
                    #     self.verify_num_signal.emit(0)
                    #     self.rec_signal.emit(f'{stu_number}已检测，请更换答题卡', [], [], [])

                # 如果已经检测过，则只显示上一张答题卡准考证号已检测提示，而不强调未检测到试卷
                elif not self.stu_number_set:
                    self.rec_signal.emit('', [], [], [])
                    self.failed_count += 1
                else:
                    self.failed_count += 1

                if self.failed_count >= 6:
                    failed_card = self.window.card_path_list[self.window.count]
                    self.window.failed_list.append(failed_card)
                    print(f"当前答题卡检测失败，请确保答题卡上的四个标记点清晰无磨损：{failed_card}")
                    self.failed_count = 0
                    self.stu_number_check_list = []
                    self.rec_signal.emit('检测失败', [], [], [])

            else:
                self.stu_number_set = set()
                print('识别结束')
                break

'''
@File    :   threads.py
@Author  :   la vie est belle
@Blog    :   https://pyqt5.blog.csdn.net
@Zhihu   :   https://www.zhihu.com/people/la-vie-est-belle
@Note    :   该代码仅用于学习交流，请勿用于商业项目！
'''

