"""Capture images with a live preview WINDOW on the Pi desktop.

  python3 capture_local.py --name obj1 --count 200 --interval 0.7 --min-sharp 50
  python3 capture_local.py --name calib --count 25 --interval 1.5 --chess 9x6
  python3 capture_local.py --name obj1 --count 0        # preview only; SPACE saves one image

Keys: SPACE = save one now | p = pause/resume auto-capture | q or Esc = quit
--chess COLSxROWS (inner corners): saves only frames where the whole board is found.
Saved images are the raw 640x480 frames (no overlay). Folder: ~/dataset/<name>/
"""
import argparse
import os
import time

import cv2

p = argparse.ArgumentParser()
p.add_argument('--name', required=True)
p.add_argument('--count', type=int, default=80, help='0 = no auto-capture')
p.add_argument('--interval', type=float, default=0.7)
p.add_argument('--device', type=int, default=0)
p.add_argument('--min-sharp', type=float, default=0.0, help='skip frames blurrier than this (try 50)')
p.add_argument('--chess', default='', help='inner corners, e.g. 9x6')
args = p.parse_args()

pattern = tuple(int(v) for v in args.chess.split('x')) if args.chess else None
out = os.path.expanduser(f'~/dataset/{args.name}')
os.makedirs(out, exist_ok=True)

cap = cv2.VideoCapture(args.device, cv2.CAP_V4L2)
cap.set(cv2.CAP_PROP_FOURCC, cv2.VideoWriter_fourcc(*'MJPG'))   # same as object_pose_node
cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
if not cap.isOpened():
    raise SystemExit('Cannot open camera: run camwho, stop the program using it, check ls /dev/video*')

saved, paused = 0, (args.count == 0)
last = time.time() + 3
print('Starting in 3 s. Keys: SPACE save, p pause, q quit')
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

    now = time.time()
    key = cv2.waitKey(1) & 0xFF
    if key in (ord('q'), 27):
        break
    if key == ord('p'):
        paused = not paused
    manual = key == ord(' ')
    auto = (not paused) and args.count > 0 and now >= last + args.interval
    if (manual or auto) and good:
        path = os.path.join(out, f'{args.name}_{int(now * 1000)}.jpg')
        cv2.imwrite(path, frame)
        saved += 1
        last = now
        print(f'[{saved}] sharp={sharp:.0f} {path}')
        cv2.rectangle(view, (0, 0), (639, 479), (255, 255, 255), 8)      # flash on save
    if args.count and saved >= args.count:
        break

    colour = (0, 255, 0) if good else (0, 0, 255)
    state = 'PAUSED' if paused else 'AUTO'
    cv2.putText(view, f'{args.name} saved {saved}/{args.count} {state}  sharp {sharp:.0f}'
                + ('' if found else '  BOARD NOT FOUND'), (10, 25),
                cv2.FONT_HERSHEY_SIMPLEX, 0.6, colour, 2)
    cv2.imshow('capture (q to quit)', view)
cap.release()
cv2.destroyAllWindows()
print('done,', saved, 'images in', out)
