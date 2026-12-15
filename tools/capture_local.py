"""Capture images with a live preview WINDOW. One image per key press.

  python3 capture_local.py --name box --min-sharp 50
  python3 capture_local.py --name calib --chess 9x6

Keys: SPACE = save one image now | q or Esc = quit
--chess COLSxROWS (inner corners): saves only when the whole board is found.
Saved images are the raw 640x480 frames (no overlay). Folder: ~/dataset/<name>/
"""
import argparse
import os
import time

import cv2

p = argparse.ArgumentParser()
p.add_argument('--name', required=True)
p.add_argument('--device', type=int, default=0)
p.add_argument('--min-sharp', type=float, default=0.0, help='refuse blurrier frames (try 50)')
p.add_argument('--chess', default='', help='inner corners, e.g. 9x6')
args = p.parse_args()

pattern = tuple(int(v) for v in args.chess.split('x')) if args.chess else None
out = os.path.expanduser(f'~/dataset/{args.name}')
os.makedirs(out, exist_ok=True)
saved = len([f for f in os.listdir(out) if f.endswith('.jpg')])

cap = cv2.VideoCapture(args.device, cv2.CAP_V4L2)
cap.set(cv2.CAP_PROP_FOURCC, cv2.VideoWriter_fourcc(*'MJPG'))   # same as object_pose_node
cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
if not cap.isOpened():
    raise SystemExit('Cannot open camera: run camwho, stop the program using it, check ls /dev/video*')

print('Keys: SPACE save, q quit')
msg, msg_until = '', 0
while True:
    ok, frame = cap.read()
    if not ok:
        continue
    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    sharp = cv2.Laplacian(gray, cv2.CV_64F).var()
    found = True
    view = frame.copy()
    if pattern:
        found, corners = cv2.findChessboardCorners(gray, pattern, cv2.CALIB_CB_FAST_CHECK)
        if found:
            cv2.drawChessboardCorners(view, pattern, corners, found)
    good = sharp >= args.min_sharp and found

    key = cv2.waitKey(1) & 0xFF
    if key in (ord('q'), 27):
        break
    now = time.time()
    if key == ord(' '):
        if good:
            path = os.path.join(out, f'{args.name}_{int(now * 1000)}.jpg')
            cv2.imwrite(path, frame)            # raw frame, no overlay
            saved += 1
            print(f'[{saved}] sharp={sharp:.0f} {path}')
            cv2.rectangle(view, (0, 0), (639, 479), (255, 255, 255), 8)   # flash on save
            msg, msg_until = 'SAVED', now + 0.4
        else:
            msg = 'NOT SAVED: ' + ('board not found' if not found else 'too blurry')
            msg_until = now + 1.0

    colour = (0, 255, 0) if good else (0, 0, 255)
    cv2.putText(view, f'{args.name}  saved {saved}  sharp {sharp:.0f}  (SPACE=save, q=quit)',
                (10, 25), cv2.FONT_HERSHEY_SIMPLEX, 0.55, colour, 2)
    if now < msg_until:
        cv2.putText(view, msg, (10, 55), cv2.FONT_HERSHEY_SIMPLEX, 0.7, colour, 2)
    cv2.imshow('capture (q to quit)', view)
cap.release()
cv2.destroyAllWindows()
print('done,', saved, 'images in', out)
