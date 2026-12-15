"""python3 make_markers_pdf.py -> markers_6cm.pdf (A4, both tags at exact size)"""
import cv2
import numpy as np
from PIL import Image

DPI = 300
BLACK_CM = 6.0
BORDER_CM = 1.0
px = lambda cm: int(round(cm / 2.54 * DPI))

d = cv2.aruco.getPredefinedDictionary(cv2.aruco.DICT_5X5_100)
page = Image.new('L', (px(21.0), px(29.7)), 255)
for i, y_cm in ((0, 2.0), (1, 13.0)):
    m = cv2.aruco.generateImageMarker(d, i, px(BLACK_CM))
    m = cv2.copyMakeBorder(m, px(BORDER_CM), px(BORDER_CM), px(BORDER_CM), px(BORDER_CM),
                           cv2.BORDER_CONSTANT, value=255)
    page.paste(Image.fromarray(m), (px(6.5), px(y_cm)))
page.save('markers_6cm.pdf', resolution=DPI)
print('wrote markers_6cm.pdf: tag 0 on top, tag 1 below')
