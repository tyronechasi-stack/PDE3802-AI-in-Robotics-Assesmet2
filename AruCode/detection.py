import cv2

dictionary = cv2.aruco.getPredefinedDictionary(cv2.aruco.DICT_4X4_50)
parameters = cv2.aruco.DetectorParameters()
detector = cv2.aruco.ArucoDetector(dictionary, parameters)
cap = cv2.VideoCapture(0)

while cap.isOpened():
    ok, frame = cap.read()
    if not ok:
        break
    corners, ids, rejected = detector.detectMarkers(frame)
    if ids is not None:
        cv2.aruco.drawDetectedMarkers(frame, corners, ids)
        for marker_id, pts in zip(ids.flatten(), corners):
            center = pts.reshape(4, 2).mean(axis=0)
            cv2.putText(frame, f"ID {marker_id}: ({center[0]:.0f}, {center[1]:.0f})",
                        (10, 30 + 25 * int(marker_id % 10)),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.55, (0, 200, 0), 2)
    cv2.imshow("ArUco detection - press q", frame)
    if cv2.waitKey(1) & 0xFF == ord('q'):
        break
cap.release()
cv2.destroyAllWindows()
