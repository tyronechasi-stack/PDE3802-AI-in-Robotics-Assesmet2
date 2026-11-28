import cv2
import numpy as np
from picamera2 import Picamera2

cam = Picamera2()
cam.configure(
    cam.create_video_configuration(main={"size": (640, 480), "format": "RGB888"})
)
cam.start()

# 3D coordinates for a 9x6 inner-corner grid with 25 mm (0.025 m) squares
objp = np.zeros((54, 3), np.float32)
objp[:, :2] = np.mgrid[0:9, 0:6].T.reshape(-1, 2) * 0.025

obj, img = [], []  # Matched 3D world points and 2D detected image corners
print("SPACE = capture (aim for 15+ angles), q = calibrate")

while True:
    f = cam.capture_array()
    g = cv2.cvtColor(f, cv2.COLOR_BGR2GRAY)
    found, c = cv2.findChessboardCorners(g, (9, 6))
    if found:
        cv2.drawChessboardCorners(f, (9, 6), c, found)

    cv2.imshow("calib", f)
    k = cv2.waitKey(1) & 0xFF
    if k == ord(" ") and found:
        obj.append(objp)
        img.append(c)
        print(len(img), "captured")
    elif k == ord("q"):
        break

# K = camera matrix (intrinsics), d = distortion coefficients
err, K, d, _, _ = cv2.calibrateCamera(obj, img, g.shape[::-1], None, None)
print(
    f"RMS error {err:.3f}\nfx: {K[0,0]:.1f}, fy: {K[1,1]:.1f}, cx: {K[0,2]:.1f}, cy: {K[1,2]:.1f}"
)