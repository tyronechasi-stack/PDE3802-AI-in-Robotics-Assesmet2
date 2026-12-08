import cv2
import os

OUTPUT_FOLDER = "aruco tags"

os.makedirs(OUTPUT_FOLDER, exist_ok=True)

def save_marker(dictionary_id, marker_id, filename):
    dictionary = cv2.aruco.getPredefinedDictionary(dictionary_id)
    image = cv2.aruco.generateImageMarker(dictionary, marker_id, 600)
    # Add a white quiet zone around the marker
    image = cv2.copyMakeBorder(image, 60, 60, 60, 60,
                               cv2.BORDER_CONSTANT, value=255)

    filepath = os.path.join(OUTPUT_FOLDER, filename)
    cv2.imwrite(filepath, image)

save_marker(cv2.aruco.DICT_4X4_50, 1, "aruco_1.png")
save_marker(cv2.aruco.DICT_4X4_50, 2, "aruco_2.png")
save_marker(cv2.aruco.DICT_4X4_50, 3, "aruco_3.png")

print("Marker images saved.")
