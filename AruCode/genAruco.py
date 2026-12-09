import cv2
import os

OUTPUT_FOLDER = "aruco tags"

os.makedirs(OUTPUT_FOLDER, exist_ok=True)

dictionary = cv2.aruco.getPredefinedDictionary(cv2.aruco.DICT_5X5_100)

for marker_id in (0, 1):
    image = cv2.aruco.generateImageMarker(dictionary, marker_id, 600)
    image = cv2.copyMakeBorder(image, 100, 100, 100, 100, cv2.BORDER_CONSTANT, value=255)
    cv2.imwrite(os.path.join(OUTPUT_FOLDER, f"aruco_{marker_id}.png"), image)

print("Marker images saved.")
