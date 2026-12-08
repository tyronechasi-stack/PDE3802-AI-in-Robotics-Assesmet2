"""python3 make_markers.py -> marker_0.png, marker_1.png (DICT_5X5_100, with white margin)"""
import cv2
d = cv2.aruco.getPredefinedDictionary(cv2.aruco.DICT_5X5_100)
for i in (0, 1):
    m = cv2.aruco.generateImageMarker(d, i, 600)
    m = cv2.copyMakeBorder(m, 100, 100, 100, 100, cv2.BORDER_CONSTANT, value=255)
    cv2.imwrite(f'marker_{i}.png', m)
print('wrote marker_0.png marker_1.png')
