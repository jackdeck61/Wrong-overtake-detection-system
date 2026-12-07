"""add_ground.py - OPTIONAL accuracy upgrade. Teaches the system the real road shape (perspective).

Usage:  python add_ground.py videos/traffic.mp4 --width_m 7 --length_m 20
Run AFTER calibrate.py (it adds a "ground" block to config.json).

Click 4 corners of a RECTANGULAR patch of road, in this order (as seen on screen):
   1 bottom-left   2 bottom-right   3 top-right   4 top-left
width_m  = real width of that patch  (e.g. 2 lanes x 3.5 m = 7)
length_m = real length of that patch (rough estimate is fine, e.g. count lane dashes: ~3 m dash + ~6 m gap)
Only the PROPORTION width:length matters, so a sensible estimate is good enough.
Keys: u = undo, s = save, q = quit
"""
import argparse
import json
import sys

import cv2

ap = argparse.ArgumentParser()
ap.add_argument("video")
ap.add_argument("--config", default="config.json")
ap.add_argument("--width_m", type=float, required=True)
ap.add_argument("--length_m", type=float, required=True)
args = ap.parse_args()

cap = cv2.VideoCapture(args.video)
ok, frame = cap.read()
cap.release()
if not ok:
    sys.exit("Could not read the video.")
H, W = frame.shape[:2]
scale = min(1.0, 1280 / W)
disp = cv2.resize(frame, None, fx=scale, fy=scale) if scale < 1 else frame.copy()
pts = []
names = ["1 bottom-left", "2 bottom-right", "3 top-right", "4 top-left"]


def redraw():
    img = disp.copy()
    for i, p in enumerate(pts):
        cv2.circle(img, p, 6, (0, 255, 0), -1)
        cv2.putText(img, names[i], (p[0] + 8, p[1] - 8), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (0, 255, 255), 2)
    if len(pts) > 1:
        for a, b in zip(pts, pts[1:] + (pts[:1] if len(pts) == 4 else [])):
            cv2.line(img, a, b, (0, 255, 0), 2)
    msg = f"Click corner {names[len(pts)]}" if len(pts) < 4 else "s = save   u = undo   q = quit"
    cv2.putText(img, msg, (10, 28), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 255), 2)
    cv2.imshow("ground", img)


def on_mouse(e, x, y, flags, param):
    if e == cv2.EVENT_LBUTTONDOWN and len(pts) < 4:
        pts.append((x, y))
        redraw()


cv2.namedWindow("ground")
cv2.setMouseCallback("ground", on_mouse)
redraw()
while True:
    k = cv2.waitKey(20) & 0xFF
    if k == ord("u") and pts:
        pts.pop(); redraw()
    elif k == ord("q"):
        break
    elif k == ord("s") and len(pts) == 4:
        cfg = json.load(open(args.config))
        cfg["ground"] = {"image_points": [[x / scale, y / scale] for x, y in pts],
                         "width_m": args.width_m, "length_m": args.length_m}
        json.dump(cfg, open(args.config, "w"), indent=2)
        print("Ground calibration saved into", args.config)
        break
cv2.destroyAllWindows()
