# PDE3802 Assessment 2 – Group 06: Object pose to TF in RViz

Estimate the 3D pose of five physical objects with a Raspberry Pi 4 and a USB webcam, publish one uniquely named TF frame per object relative to the camera, and show them live in RViz (ROS 2 Jazzy, running in Docker).

> Fill in every `<TODO>` before submission, then delete this note.

## Contents

1. What it is (#what-it-is)
2. Repository layout (#repository-layout)
3. Install(#install)
4. How to run (#how-to-run)
5. Expected outputs (#expected-outputs)
6. Configuration (#configuration)
7. Troubleshooting (#troubleshooting)
8. Results (#results)
9. Member responsibilities (#member-responsibilities)

## What it is

| Object | Method | TF frame |
|---|---|---|
| Tagged box | ArUco marker id 0 (`DICT_5X5_100`) | `tagged_box` |
| Tagged book | ArUco marker id 1 (`DICT_5X5_100`) | `tagged_book` |
| Card box (9.5 × 6.7 × 2.5 cm) | YOLO11-pose keypoints + solvePnP | `card_box` |
| Clear tape dispenser | YOLO11-pose keypoints + solvePnP | `tape` |
| Walkman | YOLO11-pose keypoints + solvePnP | `walkman` |

Pipeline:

```
USB webcam (640x480, MJPG)
   -> ArUco detector ----------------\
   -> YOLO11n-pose (ncnn) keypoints --+-> solvePnP (IPPE_SQUARE for tags, SQPNP for keypoints) -> reprojection check -> smoothing
                                                                 -> TF broadcaster -> RViz
```

- Every pose is published as a transform from `camera_optical_frame` to the object's frame, so each object has its own named frame.
- A pose is rejected if its reprojection error exceeds `max_reproj_px`, which removes bad detections instead of publishing them. If all six keypoints are found but the fit is poor, the detector retries without the worst point and keeps the best fit.
- The node logs why an object is not shown (for example too few clear keypoints).
- A frame stops being published when its object disappears, so it fades from RViz after about 2 s.
- Several objects can be tracked at once; each gets its own frame.

## Repository layout

```
<TODO: replace with the output of `tree -L 3` from ~/ros2_ws/src>
.
├── README.md
├── docs/
│   └── keypoints_<object>.md        # 3D keypoint tables, one per keypoint object
├── pde3802_pose/
│   ├── config/
│   │   ├── objects.yaml             # ArUco and keypoint-model settings
│   │   └── calib.npz                # camera calibration (640x480)
│   ├── launch/pose_demo.launch.py   # one-command demo
│   ├── models/best_ncnn_model/      # trained model (see Install, step 4)
│   ├── pde3802_pose/
│   │   ├── object_pose_node.py      # detection + pose + TF
│   │   ├── pose_utils.py
│   │   └── circle_tf_node.py        # TF test node (two circling frames)
│   ├── rviz/pose_demo.rviz          # saved RViz layout
│   └── setup.py
└── tools/
    ├── capture_local.py             # live-preview image capture
    ├── calibrate_camera.py
    ├── make_markers.py
    ├── start_demo.sh                # starts detector + RViz (TODO: confirm contents)
    └── kp_pnp_check.py              # offline pose check
```

## Install

Hardware: Raspberry Pi with desktop (monitor, keyboard, mouse), USB webcam at `/dev/video0`, Docker with the Compose plugin, about 8 GB free disk.

**1. Host setup (once)**

```bash
sudo apt update
sudo apt install -y git python3-opencv v4l-utils psmisc tree x11-xserver-utils nano
sudo usermod -aG docker $USER      # then log out and back in
```

**2. Docker image (20–40 min)** — image `pde3802/ros:jazzy-vision` (ROS 2 Jazzy, RViz2, tf2, PyTorch CPU, OpenCV 4.11, NumPy < 2, ultralytics, ncnn)

```bash
cd ~/pde3802_docker
docker compose build
docker compose up -d
```

**3. Workspace**

```bash
mkdir -p ~/ros2_ws/src && cd ~/ros2_ws/src
git clone <TODO: group repo URL> .
alias rosx='cd ~/pde3802_docker && docker compose exec ros bash'
rosx                                   # opens a shell in the container
cd /root/ros2_ws
colcon build --symlink-install --packages-select pde3802_pose
source install/setup.bash
```

**4. Model**

Model weights are not stored in git (`*.pt` and `models/` are ignored).
**TODO:** keep one option below and delete the other.
- Download `model.zip` from `<TODO: Drive link>` and run `cd ~/ros2_ws/src/pde3802_pose/models && unzip ~/Downloads/model.zip`. `best_ncnn_model/` must exist afterwards.
- *or* the `best_ncnn_model/` folder is committed under `pde3802_pose/models/`; nothing to do.

**5. Calibration**

`pde3802_pose/config/calib.npz` is committed and was made at 640×480. To redo it (use a printed chessboard; our board is `<TODO>` inner corners, `<TODO>` m squares):

```bash
cd ~/ros2_ws/src/tools
python3 capture_local.py --name calib --count 25 --interval 1.5 --chess 9x6
python3 calibrate_camera.py ~/dataset/calib --cols 9 --rows 6 --square 0.025 --out calib.npz
cp calib.npz ~/ros2_ws/src/pde3802_pose/config/
```

Calibration must match the capture resolution (640×480); otherwise z is off by a constant factor.

**6. Markers**

`python3 tools/make_markers.py` writes `marker_0.png` and `marker_1.png`. Print at 100 % scale (no "fit to page"), glue flat on a rigid face, measure the black square in metres and set `aruco.marker_length_m` (ours: 0.060 m, tags 0 and 1).

## How to run

Run on the Pi's own desktop, not over SSH.

**Shortcut:** `bash ~/ros2_ws/src/tools/start_demo.sh` starts the detector and RViz with the saved layout. **TODO:** say exactly what the script does (for example xhost, docker compose up, launch).

**One command (recommended)**

```bash
# Pi terminal (after every reboot)
xhost +local:

# Pi terminal: open the container
cd ~/pde3802_docker && docker compose exec ros bash

# Container
cd /root/ros2_ws && source install/setup.bash
ros2 launch pde3802_pose pose_demo.launch.py              # node + RViz with saved layout
ros2 launch pde3802_pose pose_demo.launch.py rviz:=false  # node only
```

**Step by step**

```bash
# Container, terminal 1
ros2 run pde3802_pose object_pose_node

# Pi, terminal 2
cd ~/pde3802_docker && docker compose exec ros rviz2
#   Fixed Frame: camera_link (or camera_optical_frame)
#   Add -> TF (Show Names on, Frame Timeout 2)
#   Add -> By topic -> /object_pose/image -> Image
```

**Check a pose from the command line**

```bash
ros2 run tf2_ros tf2_echo camera_optical_frame tagged_box
ros2 topic echo /tf --once
ros2 topic hz /tf
```

**TF test node (two frames circling the camera)**

```bash
ros2 run pde3802_pose circle_tf_node      # shows fake_object and fake_object_2 at ~20 Hz
ros2 run tf2_tools view_frames            # writes frames_*.pdf with the TF tree
```

**Capture images** (preview window on the desktop; keys: SPACE save, `p` pause, `q` quit)

```bash
cd ~/ros2_ws/src/tools
python3 capture_local.py --name obj1 --count 200 --interval 0.7 --min-sharp 50
```

Only one program can use the camera at a time. Stop the node before capturing.

## Expected outputs

| Action | What you should see |
|---|---|
| Show marker 0 / marker 1 | Frames `tagged_box` / `tagged_book` appear in RViz and `tf2_echo` prints translation (m) and a quaternion |
| Marker at 0.40 m | `z` within ±0.02 m |
| Move marker right, then away | `x` increases, then `z` increases |
| Show a keypoint object | A frame with the object's class name appears; yellow keypoints and red reprojected circles overlay in the Image display |
| Show 2–3 objects | One frame per object at the same time |
| Cover an object | Its frame fades after about 2 s |
| `ros2 topic hz /tf` | Steady rate while objects are visible |

Screenshots:

**TODO:** add your images to `docs/screenshots/` and link them, for example:

![RViz with tagged_box and tagged_book](docs/screenshots/aruco_rviz.png)
![RViz with keypoint objects](docs/screenshots/keypoint_rviz.png)
![TF tree from view_frames](docs/screenshots/frames.png)
![Image display overlay](docs/screenshots/image_overlay.png)

## Configuration

All settings are in `pde3802_pose/config/objects.yaml`.

| Setting | Meaning |
|---|---|
| `camera.calib_file` | Path to `calib.npz` (inside the container) |
| `aruco.enabled`, `dictionary`, `marker_length_m` | ArUco on/off, dictionary (`DICT_5X5_100`), black square size in metres (0.060) |
| `aruco.markers` | Marker id → frame name |
| `keypoint_model.enabled` | Turn the keypoint detector on/off |
| `keypoint_model.path`, `imgsz` | Model folder and input size (416) |
| `conf`, `kpt_conf` | Object and keypoint confidence thresholds (0.5) |
| `max_reproj_px` | Reject poses with larger reprojection error (14 px in our final run; TODO confirm in `objects.yaml`) |
| `objects.<class>.points` | Six 3D keypoints in metres, in skeleton order k0–k5 (see `docs/keypoints_<object>.md`) |

Class names must match the Roboflow class names exactly, and point order must match the labelled skeleton.

## Troubleshooting

| Problem | Fix |
|---|---|
| Cannot open camera | `sudo fuser -v /dev/video0`, stop that program, or `docker compose restart ros` |
| Capture window does not appear | `QT_QPA_PLATFORM=xcb python3 capture_local.py ...`; run from a terminal on the desktop, not SSH |
| `service "ros" is not running` | `cd ~/pde3802_docker && docker compose up -d` |
| RViz: could not connect to display | Run `xhost +local:` on the Pi desktop; if `ls /tmp/.X11-unix` shows `X1`, set `DISPLAY=:1` in `compose.yaml` |
| RViz black window / OpenGL errors | `docker compose exec -e LIBGL_ALWAYS_SOFTWARE=1 ros rviz2` |
| `Fixed Frame [map] does not exist` | Set it to `camera_optical_frame` or `camera_link` |
| `No transform from [tagged_box]` | Node not running, marker not seen, or misspelt name: `ros2 topic echo /tf --once` |
| Nothing in RViz from the node | `printenv ROS_DOMAIN_ID` must be `6` in every terminal |
| Package or executable not found | `source install/setup.bash`; rebuild after adding an entry point |
| `FileNotFoundError ... calib.npz` | Copy it into `config/` or fix `calib_file` |
| `cv2.aruco has no attribute ArucoDetector` | Old image; finish the build, then `docker compose up -d` |
| NumPy 2 error | `pip3 install --break-system-packages "numpy<2"` |
| Marker detected but no frame | Marker id not in `aruco.markers`, or dictionary mismatch |
| z wrong by a constant factor | Wrong `marker_length_m`, or calibration at another resolution |
| `class X not in config` | Class name in `objects.yaml` differs from Roboflow |
| Pose flips 90°/180° | Point order or object symmetry; check with `tools/kp_pnp_check.py` |
| Object seen but no frame | Lower `kpt_conf` or raise `max_reproj_px` |
| Jitter | Increase smoothing (`smoothing_alpha: 0.4`), improve lighting |
| Low frame rate | `image_scale: 0.25`, `imgsz: 320` (re-export), close the Image display and Chromium |
| `permission denied` on docker | `sudo usermod -aG docker $USER`, then reboot |

## Results

**Calibration:** RMS `<TODO>` px, fx `<TODO>`, fy `<TODO>`, cx `<TODO>`, cy `<TODO>`, 640×480, `<TODO>` images used.

**Keypoint model** (YOLO11n-pose, pretrained start, 150 epochs gentle scoring then 400 epochs strict keypoint scoring, batch 16, rotation up to 90°, no flip; exported to NCNN and run at 416 px):

| Object | Box mAP50 | Pose mAP50 | Median point miss |
|---|---|---|---|
| card_box | 1.000 | 1.000 | 10.6 px |
| tape | 1.000 | 0.828 | 12.8 px |
| walkman | 1.000 | 1.000 | 6.5 px |
| All | 1.000 | 0.943 | – |

Pose mAP50 uses the default loose keypoint scoring; with stricter scoring (OKS sigma 0.03) it drops to 0.563, which is why we also report the miss in pixels (median over the 58 photos not used for training). Picture size trade-off (original model format, RViz closed): 640 px took 1.05 s per picture, 416 px took 0.47 s, and 320 px took 0.29 s but the tape's points missed by 36 px, so we chose 416.

**Dataset:** 193 of our own photos taken with the demo camera (135 train / 39 validation / 19 test, about 70/20/10), on blue cloth and wood, including 11 empty-background photos and 46 photos with two or three objects. Labels per class: card_box 79, tape 87 (78 with usable points), walkman 84. Augmentation is applied during training by YOLO (rotation, scale, colour, mosaic); Roboflow added none. Flip is disabled because flipping swaps left and right keypoints and breaks the skeleton order.

**Accuracy** (ruler from camera to object, z read from `tf2_echo`). Reprojection error is the median; FPS is the full demo (416 px NCNN model, RViz open) on a Raspberry Pi 4 (0.75 s per picture). For reference, the 640 px model ran at 0.7 FPS with RViz open and 2.6 FPS for the model alone with RViz closed:

| Object | z error at 0.3 m | z error at 0.5 m | z error at 0.7 m | Reprojection error (px) | FPS |
|---|---|---|---|---|---|
| tagged_box | `<TODO>` | `<TODO>` | `<TODO>` | 0.4 (7 live readings) | 1.3 |
| tagged_book | `<TODO>` | `<TODO>` | `<TODO>` | 0.4 (18 live readings) | 1.3 |
| card_box | `<TODO>` | `<TODO>` | `<TODO>` | 3.0 (21 photos) | 1.3 |
| tape | `<TODO>` | `<TODO>` | `<TODO>` | 2.2 (20 of 26 photos accepted) | 1.3 |
| walkman | `<TODO>` | `<TODO>` | `<TODO>` | 2.8 (24 photos) | 1.3 |

**Backgrounds tested** (successful detections out of trials):

| Background | Result |
|---|---|
| Desk | `<TODO>`/`<TODO>` |
| Cloth | `<TODO>`/`<TODO>` |

**Multiple objects at once:** `<TODO>` (for example, 3 frames shown simultaneously).

**Failure cases and what we changed:**

| What failed | What we changed | Result |
|---|---|---|
| Point 0 labelled on different corners | Renumbered all points in one fixed order | One consistent order per object |
| Points far off target (loose scoring) | Stricter keypoint scoring, longer training | Box miss 17 to 10 px, walkman 21 to 5 px (640 px model) |
| One bad point spoiled the pose | Retry without the worst point | Simulated tape poses accepted: 73 % to 100 % |
| Flickering frames (Pi 4 hot, 1.37 s per picture) | 640 to 416 px, cooling | All five objects detected in the live demo |
| Glare on the clear tape | Plain dark background, no direct light | Still the weakest object |

**Known limitations:** keypoint objects are less accurate than tagged ones; about 80 labels per object is a small dataset; glare and background affect the clear tape; the side with the stickers must face the camera; 1.3 FPS is too slow for fast movement.

## Member responsibilities

Commit history shows each member's work (`git log --author`).

| Member | Student ID | Responsibilities |
|---|---|---|
| Aisha Marire | M00992809 | Prepare the Pi desktop, Docker image, Repo and workspace, Capture the dataset, Deploy the model|
| Tyrone Chasi | `<TODO>` | Markers and calibration, ROS 2, TF and ArUco in RViz, 3D model, Roboflow, training, One-command demo |

`<TODO: add a row for every other group member, and make sure the rows match the contribution slide and the git history>`

## Licence and credits

Built on ROS 2 Jazzy, OpenCV, Ultralytics YOLO11, Roboflow (annotation) and ncnn. Module: PDE3802 Artificial Intelligence in Robotics, Middlesex University.
