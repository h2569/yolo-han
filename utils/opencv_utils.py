from imutils.perspective import four_point_transform
from imutils import contours
import numpy as np
import cv2 as cv
import json
import os

utils_dir = os.path.dirname(os.path.abspath(__file__))  # utils文件夹路径
project_root = os.path.dirname(utils_dir)               # 项目根目录

# 2. 拼接配置文件路径（根目录/settings/config.json）
config_path = os.path.join(project_root, 'settings', 'config.json')

# 3. 检查文件是否存在（可选但推荐）
if not os.path.exists(config_path):
    raise FileNotFoundError(
        f"配置文件不存在！\n期望路径：{config_path}\n请确认 settings/config.json 是否创建"
    )

# 4. 读取配置文件
with open(config_path, 'r', encoding='utf-8') as f:  # 加 encoding=utf-8 避免中文乱码
    config = json.load(f)

# 定位点识别设置
MIN_WH_RATE = config['min_wh_rate']                                     # 定位点宽高最小比值
MAX_WH_RATE = config['max_wh_rate']                                     # 定位点宽高最大比值
MIN_LOCATE_AREA = config['min_locate_area']                             # 定位点最小面积
MAX_LOCATE_AREA = config['max_locate_area']                             # 定位点最大面积
MIN_LOCATE_NONE_ZERO_VALUE = config['min_locate_none_zero_value']       # 定位点最小非零值
MAX_LOCATE_NONE_ZERO_VALUE = config['max_locate_none_zero_value']       # 定位点最大非零值

# 选项填涂区域大小
CHOICE_RESIZE_WIDTH = config['choice_resize_width']
CHOICE_RESIZE_HEIGHT = config['choice_resize_height']

# 准考证填涂区域大小
NUMBER_RESIZE_WIDTH = config['number_resize_width']
NUMBER_RESIZE_HEIGHT = config['number_resize_height']

# 填涂区域非零值
CHOICE_NONE_ZERO_VALUE = config['choice_none_zero_value']
NUMBER_NONE_ZERO_VALUE = config['number_none_zero_value']

# 检测到定位点后的图像大小调整
ANSWER_CARD_RESIZED_WIDTH = config['answer_card_resize_width']
ANSWER_CARD_RESIZED_HEIGHT = config['answer_card_resize_height']

# 标准选项顺序
ANSWER_DICT = {
    '0': 'A',
    '1': 'B',
    '2': 'C',
    '3': 'D'
}


def show(img):
    """显示图片"""
    cv.imshow('img', img)
    cv.waitKey(0)
    cv.destroyAllWindows()


def sharpen(frame, sharpen_value):
    if not sharpen_value:
        return frame

    sharpen_value += 4

    if sharpen_value > 4:
        kernel = np.array([[0, -1, 0], [-1, sharpen_value, -1], [0, -1, 0]], np.float32)
        frame = cv.filter2D(frame, -1, kernel=kernel)

    return frame


def blur(frame, blur_value):
    if blur_value:
        frame = cv.GaussianBlur(frame, (blur_value, blur_value), 0)

    return frame


def set_contrast_brightness(frame, contrast_value, brightness_value):
    if not contrast_value:
        contrast_value = 0.0

    if not brightness_value:
        brightness_value = 0

    blank = np.zeros(frame.shape, frame.dtype)
    frame = cv.addWeighted(frame, contrast_value, blank, 1-contrast_value, brightness_value)

    return frame


def adjust_img(frame, gaussian_value=None, thresh_value=None, sharpen_value=None, contrast_value=None, brightness_value=None):
    """调整图片"""
    # 如果用户有设置图像参数，则通过参数值调整识别图像
    if sharpen_value is not None:
        frame = sharpen(frame, sharpen_value)
        frame = blur(frame, gaussian_value)
        frame = set_contrast_brightness(frame, contrast_value, brightness_value)

        frame_gray = cv.cvtColor(frame, cv.COLOR_BGR2GRAY)
        # img_blur = cv.GaussianBlur(img_gray, (gaussian_value, gaussian_value), 0)
        ret, thresh = cv.threshold(frame_gray, thresh_value, 255, cv.THRESH_BINARY_INV)
        return thresh

    # 如果没有，则通过默认值寻找定位点并调整图像
    else:
        if gaussian_value is None:
            gaussian_value = 1

        if thresh_value is None:
            thresh_value = 127

        img_gray = cv.cvtColor(frame, cv.COLOR_BGR2GRAY)
        img_blur = cv.GaussianBlur(img_gray, (gaussian_value, gaussian_value), 0)
        ret, thresh = cv.threshold(img_blur, thresh_value, 255, cv.THRESH_BINARY_INV)
        return thresh


def adjust_test_roi(img, gaussian_value=None, thresh_value=None):
    # 如果用户有设置图像参数，则通过参数值调整识别图像
    if gaussian_value and thresh_value:
        img_gray = cv.cvtColor(img, cv.COLOR_BGR2GRAY)
        img_blur = cv.GaussianBlur(img_gray, (gaussian_value, gaussian_value), 0)
        ret, thresh = cv.threshold(img_blur, thresh_value, 255, cv.THRESH_BINARY_INV)
        return thresh

    # 如果没有，则通过默认值寻找定位点并调整图像
    else:
        img_gray = cv.cvtColor(img, cv.COLOR_BGR2GRAY)
        img_blur = cv.GaussianBlur(img_gray, (1, 1), 0)
        ret, thresh = cv.threshold(img_blur, 127, 255, cv.THRESH_BINARY_INV)
        return thresh


def get_cnts(thresh, target):
    """拿到填涂区域"""
    cnts, hiers = cv.findContours(thresh, cv.RETR_TREE, cv.CHAIN_APPROX_SIMPLE)
    pos_list = []

    for c in cnts:
        # 根据x, y, w, h和ar值来判断是否是目标填涂区域轮廓
        # 这几个值要根据图像大小进行相应修改
        (x, y, w, h) = cv.boundingRect(c)
        ar = float(w / h)

        if target == 1 and 10 <= w < 30 and h >= 10 and 1 <= ar <= 2.5:
            pos_list.append(c)
        elif target == 2 and 10 <= w <= 40 and h >= 10 and 0.5 <= ar <= 2.5 and y > 50:
            pos_list.append(c)

    pos_list = pos_list[::-1]
    return pos_list


def adjust_choice_order(choices_pos_list):
    """调整选项填涂区域顺序"""
    new_order_list = []

    for i in range(0, len(choices_pos_list), 16):
        new_order_list.append(choices_pos_list[i:i+4])

    for i in range(0, len(choices_pos_list), 16):
        new_order_list.append(choices_pos_list[i+4:i+8])

    for i in range(0, len(choices_pos_list), 16):
        new_order_list.append(choices_pos_list[i+8:i+12])

    for i in range(0, len(choices_pos_list), 16):
        new_order_list.append(choices_pos_list[i+12:i+16])

    return new_order_list


def adjust_number_order(number_pos_list):
    """调整准考证填涂区域顺序"""
    number_pos_list = contours.sort_contours(number_pos_list, method="left-to-right")[0]

    new_order_list = []
    for i in range(0, len(number_pos_list), 10):
        new_order_list.append(number_pos_list[i:i+10])

    return new_order_list


def get_choice_pos(test_roi, choice_roi_rect):
    """拿到选项填涂的位置"""
    # 根据rect值获取准考证区域roi
    x, y, w, h = choice_roi_rect
    choice_roi = test_roi[y:y+h, x:x+w]

    # 图像调整
    thresh = adjust_img(choice_roi)
    choice_roi_resized = cv.resize(choice_roi, (CHOICE_RESIZE_WIDTH, CHOICE_RESIZE_HEIGHT))
    choice_roi_thresh_resized = cv.resize(thresh, (CHOICE_RESIZE_WIDTH, CHOICE_RESIZE_HEIGHT))

    # 拿到轮廓并调整顺序
    cnt_list = get_cnts(choice_roi_thresh_resized, 1)
    new_order_list = adjust_choice_order(cnt_list)

    # 将轮廓转换为矩形值
    choice_pos_list = []
    for choice_group in new_order_list:

        group = []
        for choice in choice_group:
            group.append(cv.boundingRect(choice))

        choice_pos_list.append(group)
    return choice_pos_list


def get_number_pos(test_roi, number_roi_rect):
    """拿到考号填涂位置"""
    # 根据rect值获取准考证区域roi
    x, y, w, h = number_roi_rect
    number_roi = test_roi[y:y+h, x:x+w]

    # 图像调整
    thresh = adjust_img(number_roi)
    number_roi_resized = cv.resize(thresh, (NUMBER_RESIZE_WIDTH, NUMBER_RESIZE_HEIGHT))
    number_roi_thresh_resized = cv.resize(number_roi_resized, (NUMBER_RESIZE_WIDTH, NUMBER_RESIZE_HEIGHT))

    # 拿到轮廓并调整顺序
    cnt_list = get_cnts(number_roi_thresh_resized, 2)
    new_order_list = adjust_number_order(cnt_list)

    # 将轮廓转换为矩形值
    number_pos_list = []
    for number_group in new_order_list:

        group = []
        for number in number_group:
            group.append(cv.boundingRect(number))

        number_pos_list.append(group)
    return number_pos_list


def get_test_roi(orig_img, thresh):
    """根据定位点拿到试卷图像"""
    cnts, hiers = cv.findContours(thresh, cv.RETR_TREE, cv.CHAIN_APPROX_SIMPLE)

    locate_rect_list = []
    for cnt in cnts:
        x, y, w, h = cv.boundingRect(cnt)
        if 1.8 <= (w / h) <= 2.2 and 1000 <= cv.contourArea(cnt) <= 1500:
            locate_rect_list.append((x, y, w, h))

    # 排序，从上到下
    locate_rect_list = sorted(locate_rect_list, key=lambda ele: ele[1])

    # 排序，从左到右
    if locate_rect_list[0][0] > locate_rect_list[1][0]:
        temp = locate_rect_list[1]
        locate_rect_list[1] = locate_rect_list[0]
        locate_rect_list[0] = temp

    if locate_rect_list[2][0] > locate_rect_list[3][0]:
        temp = locate_rect_list[3]
        locate_rect_list[3] = locate_rect_list[2]
        locate_rect_list[2] = temp

    # 拿到x, y, w, h值
    # 例子[(477, 656, 18, 10), (830, 645, 17, 9), (824, 147, 18, 10), (471, 144, 19, 10)]
    x = locate_rect_list[0][0]
    y = locate_rect_list[0][1]
    w = locate_rect_list[1][0]+locate_rect_list[1][2]-locate_rect_list[0][0]
    h = locate_rect_list[3][1]+locate_rect_list[3][2]-locate_rect_list[0][1]

    test_roi = orig_img[y:y+h, x:x+w]
    test_roi = cv.resize(test_roi, (ANSWER_CARD_RESIZED_WIDTH, ANSWER_CARD_RESIZED_HEIGHT))
    return test_roi


def get_number_choice_roi(test_roi):
    """拿到准考证区域和选择填涂区域"""
    thresh = adjust_img(test_roi)

    cnts, hiers = cv.findContours(thresh, cv.RETR_EXTERNAL, cv.CHAIN_APPROX_SIMPLE)
    cnts = sorted(cnts, key=cv.contourArea, reverse=True)

    number_roi_rect = cv.boundingRect(cnts[1])
    choice_roi_rect = cv.boundingRect(cnts[0])

    return number_roi_rect, choice_roi_rect


def get_template_json(path):
    # 读取文件并二值化
    orig_img = cv.imread(path)
    thresh = adjust_img(orig_img)

    # 根据定位点拿到整张试卷图像
    test_roi = get_test_roi(orig_img, thresh)

    # 拿到准考证填涂区域和选择填涂区域rect值
    number_roi_rect, choice_roi_rect = get_number_choice_roi(test_roi)

    # 拿到填涂区域的矩形值
    number_pos_list = get_number_pos(test_roi, number_roi_rect)
    choice_pos_list = get_choice_pos(test_roi, choice_roi_rect)

    if choice_pos_list and number_pos_list:
        temp = {
            'number_roi_rect': number_roi_rect,
            'choice_roi_rect': choice_roi_rect,
            'number_pos_list': number_pos_list,
            'choice_pos_list': choice_pos_list,
        }

        # 将答题卡各个填涂区域的坐标保存到本地
        with open('./settings/template.json', 'w') as f:
            json.dump(temp, f)

        print('答题卡模板1保存完毕！')
        return True

    elif not choice_pos_list:
        print('无法获取选项填涂位置')
        return False

    elif not number_pos_list:
        print('无法获取考号填涂位置')
        return False


def get_stu_choice(choice_roi, choice_roi_thresh):
    """根据填涂获取答案"""
    # 图像调整
    choice_roi_resized = cv.resize(choice_roi, (CHOICE_RESIZE_WIDTH, CHOICE_RESIZE_HEIGHT))
    choice_roi_thresh_resized = cv.resize(choice_roi_thresh, (CHOICE_RESIZE_WIDTH, CHOICE_RESIZE_HEIGHT))

    # 打开文件获取答题卡准考证号各填涂区域坐标值
    with open('./settings/template.json', 'r') as f:
        choice_list = json.load(f)['choice_pos_list']

    # 获取学生选项
    stu_choice_list = []
    for i, choice_group in enumerate(choice_list):

        one_choice_list = []
        for j, choice in enumerate(choice_group):
            # 获取roi
            x, y, w, h = choice
            roi = choice_roi_thresh_resized[y:y+h, x:x+w]

            # 如果非零值大于等于CHOICE_NONE_ZERO_VALUE，说明孩子填了这个区域
            if cv.countNonZero(roi) >= CHOICE_NONE_ZERO_VALUE:
                one_choice_list.append(ANSWER_DICT[str(j)])

                cv.rectangle(choice_roi_resized, (x, y), (x+w, y+h), (0, 255, 0), 1)

        if one_choice_list:
            stu_choice_list.append(''.join(one_choice_list))
        else:
            stu_choice_list.append('')

    return stu_choice_list, choice_roi_resized


def get_stu_number(number_roi, number_roi_thresh):
    """根据填涂获取准考证号"""
    # 图像调整num
    number_roi_resized = cv.resize(number_roi, (NUMBER_RESIZE_WIDTH, NUMBER_RESIZE_HEIGHT))
    number_roi_thresh_resized = cv.resize(number_roi_thresh, (NUMBER_RESIZE_WIDTH, NUMBER_RESIZE_HEIGHT))

    # 打开文件获取答题卡选项各填涂区域坐标值
    with open('./settings/template.json', 'r') as f:
        number_list = json.load(f)['number_pos_list']

    # 获取学生准考证号
    stu_number = ''
    for number_group in number_list:

        temp = []
        for i, number in enumerate(number_group):
            # 获取roi
            x, y, w, h = number
            roi = number_roi_thresh_resized[y:y+h, x:x+w]

            temp.append([cv.countNonZero(roi), (x, y, w, h)])

        # 拿到非零值最大区域的索引
        index = temp.index(max(temp, key=lambda x: x[0]))
        stu_number += str(index)

        # 画出矩形
        x, y, w, h = temp[index][1]
        cv.rectangle(number_roi_resized, (x, y), (x+w, y+h), (0, 255, 0), 1)

    return stu_number, number_roi_resized


def get_stu_score(test_roi, gaussian_value, thresh_value, sharpen_value, contrast_value, brightness_value):
    """获取学生成绩"""
    with open('./settings/template.json', 'r') as f:
        ac_dict = json.load(f)

    x1, y1, w1, h1 = ac_dict['number_roi_rect']
    x2, y2, w2, h2 = ac_dict['choice_roi_rect']

    number_roi = test_roi[y1:y1+h1, x1:x1+w1]
    choice_roi = test_roi[y2:y2+h2, x2:x2+w2]

    test_roi_thresh = adjust_img(test_roi, gaussian_value, thresh_value, sharpen_value, contrast_value, brightness_value)
    number_roi_thresh = test_roi_thresh[y1:y1+h1, x1:x1+w1]
    choice_roi_thresh = test_roi_thresh[y2:y2+h2, x2:x2+w2]

    # 拿到学生填涂情况
    stu_number, number_roi_resized = get_stu_number(number_roi, number_roi_thresh)
    stu_choice_list, choice_roi_resized = get_stu_choice(choice_roi, choice_roi_thresh)

    if stu_number and stu_choice_list:
        return stu_number, number_roi_resized, stu_choice_list, choice_roi_resized
    else:
        return None, None


def locate(orig_img, gaussian_value=None, thresh_value=None, sharpen_value=None, contrast_value=None, brightness_value=None):
    """定位试卷"""
    # 考虑在这循环调整thresh值，模拟不同光照
    # adjust_values = [(1, 127), (1, 128), (1, 129), (1, 130), (1, 126), (1, 125), (1, 124),
    #                  (3, 127), (3, 128), (3, 129), (3, 130), (3, 126), (3, 125), (3, 124),
    #                  (7, 127), (7, 128)]

    for i in range(10):
        thresh = adjust_img(orig_img, gaussian_value, thresh_value, sharpen_value, contrast_value, brightness_value)
        cnts, hiers = cv.findContours(thresh, cv.RETR_TREE, cv.CHAIN_APPROX_SIMPLE)
        # 限制条件：长宽比约为2:1，720p摄像头下轮廓面积约为100-200之间，非零值>130，四个点的坐标位置有规律
        locate_rect_list = []
        for cnt in cnts:
            x, y, w, h = cv.boundingRect(cnt)
            if MIN_WH_RATE <= (w / h) <= MAX_WH_RATE and MIN_LOCATE_AREA <= cv.contourArea(cnt) <= MAX_LOCATE_AREA:
                roi = thresh[y:y+h, x:x+w]
                if MIN_LOCATE_NONE_ZERO_VALUE <= cv.countNonZero(roi) <= MAX_LOCATE_NONE_ZERO_VALUE:
                    locate_rect_list.append((x, y, w, h))

        if len(locate_rect_list) == 4:
            # show(thresh)
            break
    else:
        return False, None

    # 排序，从上到下
    locate_rect_list = sorted(locate_rect_list, key=lambda ele: ele[1])

    # 排序，从左到右
    if locate_rect_list[0][0] > locate_rect_list[1][0]:
        temp = locate_rect_list[1]
        locate_rect_list[1] = locate_rect_list[0]
        locate_rect_list[0] = temp

    if locate_rect_list[2][0] > locate_rect_list[3][0]:
        temp = locate_rect_list[3]
        locate_rect_list[3] = locate_rect_list[2]
        locate_rect_list[2] = temp

    # 获取左上，右上，左下，右下四个角点
    # 例子[(477, 656, 18, 10), (830, 645, 17, 9), (824, 147, 18, 10), (471, 144, 19, 10)]
    top_left = [locate_rect_list[0][0], locate_rect_list[0][1]]
    top_right = [locate_rect_list[1][0]+locate_rect_list[1][2], locate_rect_list[1][1]]
    bottom_left = [locate_rect_list[2][0], locate_rect_list[2][1]+locate_rect_list[2][3]]
    bottom_right = [locate_rect_list[3][0]+locate_rect_list[3][2], locate_rect_list[3][1]+locate_rect_list[3][3]]

    # 左上角和右上角之间的宽度 应约等于 左下角和右下角之间的宽度
    top_width = top_right[0] - top_left[0]
    bottom_width = bottom_right[0] - bottom_left[0]
    left_height = bottom_left[1] - top_left[1]
    right_height = bottom_right[1] - top_right[1]

    if bottom_width*0.9 <= top_width <= bottom_width*1.1 and \
            left_height*0.9 <= right_height <= left_height*1.1 and \
                right_height - top_width:

        # 如果符合要求，则根据四个矩形的四个角点转换视图
        approx = [top_left, top_right, bottom_left, bottom_right]
        view = four_point_transform(orig_img, np.asarray(approx))
        view = cv.resize(view, (ANSWER_CARD_RESIZED_WIDTH, ANSWER_CARD_RESIZED_HEIGHT))
        # print('检测到试卷！')

        return True, view

    return False, None

'''
@File    :   opencv_utils.py
@Author  :   la vie est belle
@Blog    :   https://pyqt5.blog.csdn.net
@Zhihu   :   https://www.zhihu.com/people/la-vie-est-belle
@Note    :   该代码仅用于学习交流，请勿用于商业项目！
'''