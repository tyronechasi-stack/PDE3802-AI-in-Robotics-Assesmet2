#!/usr/bin/env python3
"""Detect 5 objects (2 ArUco, 3 YOLO) and publish each as a TF frame."""
import cv2, yaml, numpy as np, rclpy
from rclpy.node import Node
from tf2_ros import TransformBroadcaster
from geometry_msgs.msg import TransformStamped
from scipy.spatial.transform import Rotation
from picamera2 import Picamera2
from ultralytics import YOLO


class PoseNode(Node):
    def __init__(self, cfg):
        super().__init__('object_pose_detector')
        c = cfg['camera']
        self.fx, self.fy, self.cx, self.cy = c['fx'], c['fy'], c['cx'], c['cy']
        # Pinhole camera intrinsic matrix
        self.K = np.array([[self.fx, 0, self.cx], [0, self.fy, self.cy], [0, 0, 1.]])
        self.frame, self.tags, self.coco = cfg['frame'], cfg['tags'], cfg['coco']

        # Marker corners in counter-clockwise order (z = 0 on marker plane)
        s = cfg['tag_size'] / 2
        self.tag_pts = np.array([[-s, s, 0], [s, s, 0], [s, -s, 0], [-s, -s, 0]], np.float32)

        self.aruco = cv2.aruco.ArucoDetector(
            cv2.aruco.getPredefinedDictionary(cv2.aruco.DICT_4X4_50),
            cv2.aruco.DetectorParameters())
        # For speed on a Pi: `yolo export model=yolov8n.pt format=ncnn`, then YOLO('yolov8n_ncnn_model')
        self.yolo = YOLO('yolov8n.pt')
        names = self.yolo.names
        self.cls_ids = [i for i, n in names.items() if n in self.coco]

        self.cam = Picamera2()
        self.cam.configure(self.cam.create_video_configuration(
            main={'size': (c['width'], c['height']), 'format': 'RGB888'}))  # RGB888 = BGR array for OpenCV
        self.cam.start()

        self.tf = TransformBroadcaster(self)
        self.create_timer(0.03, self.step)  # ~33 Hz target loop

    def step(self):
        frame = self.cam.capture_array()
        poses = {}  # frame_name -> (translation, quaternion)

        # --- ArUco objects: full 6-DoF via solvePnP ---
        corners, ids, _ = self.aruco.detectMarkers(frame)
        if ids is not None:
            cv2.aruco.drawDetectedMarkers(frame, corners, ids)
            for i, pts in zip(ids.flatten(), corners):
                if int(i) not in self.tags:
                    continue
                ok, rvec, tvec = cv2.solvePnP(self.tag_pts, pts.reshape(4, 2), self.K, None,
                                              flags=cv2.SOLVEPNP_IPPE_SQUARE)
                if ok:
                    q = Rotation.from_matrix(cv2.Rodrigues(rvec)[0]).as_quat()
                    poses[f'tag_{self.tags[int(i)]}'] = (tvec.ravel(), q)
                    cv2.drawFrameAxes(frame, self.K, None, rvec, tvec, 0.03)

        # --- Untagged objects: YOLO box + known size -> depth, position only ---
        res = self.yolo(frame, imgsz=320, conf=0.5, classes=self.cls_ids, verbose=False)[0]
        best = {}  # keep highest-confidence box per class
        for b in res.boxes:
            n = self.yolo.names[int(b.cls)]
            if n not in best or b.conf > best[n].conf:
                best[n] = b
        for n, b in best.items():
            x1, y1, x2, y2 = b.xyxy[0].tolist()
            o = self.coco[n]
            # Estimate depth (z) from known real-world size and pixel height/width
            px, f = ((y2 - y1), self.fy) if o['axis'] == 'h' else ((x2 - x1), self.fx)
            z = f * o['size'] / px
            # Back-project bounding-box center (u, v) into 3D camera coordinates
            u, v = (x1 + x2) / 2, (y1 + y2) / 2
            poses[f"obj_{n.replace(' ', '_')}"] = (
                [(u - self.cx) * z / self.fx, (v - self.cy) * z / self.fy, z], [0, 0, 0, 1])
            cv2.rectangle(frame, (int(x1), int(y1)), (int(x2), int(y2)), (0, 200, 0), 2)
            cv2.putText(frame, f'{n} {z:.2f}m', (int(x1), int(y1) - 5),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.55, (0, 200, 0), 2)

        # --- Publish all TF frames ---
        now = self.get_clock().now().to_msg()
        msgs = []
        for name, (t, q) in poses.items():
            m = TransformStamped()
            m.header.stamp, m.header.frame_id, m.child_frame_id = now, self.frame, name
            m.transform.translation.x, m.transform.translation.y, m.transform.translation.z = map(float, t)
            (m.transform.rotation.x, m.transform.rotation.y,
             m.transform.rotation.z, m.transform.rotation.w) = map(float, q)
            msgs.append(m)
        if msgs:
            self.tf.sendTransform(msgs)

        cv2.imshow('detections - q to quit', frame)
        if cv2.waitKey(1) & 0xFF == ord('q'):
            rclpy.shutdown()


def main():
    rclpy.init()
    node = PoseNode(yaml.safe_load(open('objects.yaml')))
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    node.cam.stop()
    cv2.destroyAllWindows()


if __name__ == '__main__':
    main()