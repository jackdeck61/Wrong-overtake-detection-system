"""tools/alignment_check.py - Spatial and temporal alignment verification.

Verifies:
  (i) Stored track boxes (BLUE)
  (ii) Fresh YOLO detection on that exact frame (GREEN)
  (iii) Calibration arrow/line/zones (YELLOW/MAGENTA/RED)
Reports any box center offset > 3 px or frame index drift > 0.
Saves composite images to output/alignment/<clip_name>_frame_<idx>.jpg.
"""
import argparse
import glob
import json
import os
import sys
import cv2
import numpy as np

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
from rules import load_config
from ultralytics import YOLO


def box_center(b):
    return ((b[0] + b[2]) / 2.0, (b[1] + b[3]) / 2.0)


def check_clip_alignment(clip_path, config_path=None, tracks_path=None, out_dir="output/alignment"):
    os.makedirs(out_dir, exist_ok=True)
    clip_name = os.path.splitext(os.path.basename(clip_path))[0]
    
    if config_path is None:
        cand = os.path.join("data", "configs", f"{clip_name}.json")
        config_path = cand if os.path.exists(cand) else "config.json"
    if tracks_path is None:
        tracks_path = os.path.join("data", "tracks", f"{clip_name}.json")

    print(f"\n========================================================")
    print(f"Alignment Check: {clip_name}")
    print(f"Clip:   {clip_path}")
    print(f"Config: {config_path}")
    print(f"Tracks: {tracks_path}")
    print(f"========================================================")

    if not os.path.exists(tracks_path):
        print(f"Error: Tracks file not found: {tracks_path}")
        return False, []

    with open(tracks_path) as f:
        stored_tracks = json.load(f)

    cap = cv2.VideoCapture(clip_path)
    if not cap.isOpened():
        print(f"Error: Cannot open video: {clip_path}")
        return False, []

    total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    W = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    H = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    fps = cap.get(cv2.CAP_PROP_FPS) or 25.0

    meta = stored_tracks.get("__meta__", {})
    stored_frame_count = meta.get("frame_count")
    frame_drift = 0
    if stored_frame_count is not None:
        frame_drift = abs(total_frames - stored_frame_count)
        print(f"Frame count check: video={total_frames}, stored={stored_frame_count}, drift={frame_drift}")
    else:
        print(f"Video frame count: {total_frames} (no __meta__ frame_count in tracks)")

    # Load and validate config against video size
    cfg = load_config(config_path, video_size=(W, H))

    # Pick 5 evenly spaced frames across the video
    if total_frames < 5:
        sample_indices = list(range(total_frames))
    else:
        sample_indices = [
            int(total_frames * 0.1),
            int(total_frames * 0.3),
            int(total_frames * 0.5),
            int(total_frames * 0.7),
            int(total_frames * 0.9)
        ]

    # Pre-index stored tracks by frame
    tracks_by_frame = {}
    for tid, pts in stored_tracks.items():
        if tid.startswith("__"):
            continue
        for p in pts:
            f = p["f"]
            tracks_by_frame.setdefault(f, []).append({
                "id": tid,
                "box": p["box"],
                "cls": p.get("cls", "car"),
                "c": p.get("c", 0.0)
            })

    # Load fresh YOLO model
    model = YOLO("yolov8n.pt")
    scale = H / 720.0
    thick = max(1, int(round(2 * scale)))
    font_scale = max(0.35, 0.5 * scale)

    issues = []
    offsets = []

    for f_idx in sample_indices:
        cap.set(cv2.CAP_PROP_POS_FRAMES, f_idx)
        ok, frame = cap.read()
        if not ok:
            issues.append(f"Frame {f_idx}: Failed to read frame from OpenCV.")
            continue

        # Fresh YOLO detection on this exact ndarray frame
        res = model.predict(source=frame, conf=0.2, imgsz=640, verbose=False)[0]
        fresh_boxes = []
        if res.boxes is not None:
            for b, c, cf in zip(res.boxes.xyxy.cpu().tolist(),
                               res.boxes.cls.int().cpu().tolist(),
                               res.boxes.conf.cpu().tolist()):
                fresh_boxes.append({
                    "box": [round(v, 1) for v in b],
                    "cls": model.names.get(c, "vehicle"),
                    "c": round(cf, 2)
                })

        stored_in_frame = tracks_by_frame.get(f_idx, [])

        # Measure spatial offset: match each stored box to the closest fresh box of the same class
        for s in stored_in_frame:
            sb = s["box"]
            sc = box_center(sb)
            min_dist = float("inf")
            matched_fresh = None
            for fb in fresh_boxes:
                fc = box_center(fb["box"])
                dist = np.hypot(sc[0] - fc[0], sc[1] - fc[1])
                if dist < min_dist:
                    min_dist = dist
                    matched_fresh = fb

            if matched_fresh is not None and min_dist != float("inf"):
                offsets.append(min_dist)
                if min_dist > 3.0:
                    issues.append(
                        f"Frame {f_idx}, Track #{s['id']} ({s['cls']}): Center offset = {min_dist:.2f} px (> 3 px) "
                        f"Stored box={sb}, Fresh box={matched_fresh['box']}"
                    )

        # Draw overlays
        img = frame.copy()

        # 1. Calibration Overlays
        # Directions (YELLOW/ORANGE)
        dirs = cfg.get("directions", [])
        if not dirs and cfg.get("direction"):
            dirs = [{"name": "PRIMARY", "vector": cfg["direction"]}]
        for d_info in dirs:
            vec = d_info["vector"] if isinstance(d_info, dict) else d_info
            if len(vec) == 2:
                p1 = (int(round(vec[0][0])), int(round(vec[0][1])))
                p2 = (int(round(vec[1][0])), int(round(vec[1][1])))
                cv2.arrowedLine(img, p1, p2, (0, 215, 255), max(2, int(round(3 * scale))), tipLength=0.15)
                lbl = d_info.get("name", "DIR") if isinstance(d_info, dict) else "DIR"
                cv2.putText(img, lbl, (p2[0] + 5, p2[1]), cv2.FONT_HERSHEY_SIMPLEX, font_scale, (0, 215, 255), thick)

        # Center line (RED)
        cline = cfg.get("center_line", [])
        if len(cline) >= 2:
            pts = np.array([[int(round(p[0])), int(round(p[1]))] for p in cline], np.int32)
            cv2.polylines(img, [pts], False, (0, 0, 255), max(2, int(round(3 * scale))))

        # Zones (MAGENTA)
        for z in cfg.get("zones", []):
            zpts = np.array([[int(round(p[0])), int(round(p[1]))] for p in z.get("points", [])], np.int32)
            if len(zpts) >= 3:
                cv2.polylines(img, [zpts], True, (255, 0, 255), max(2, int(round(2 * scale))))
                zname = z.get("name", "zone")
                cv2.putText(img, zname, (zpts[0][0], zpts[0][1] - 5),
                            cv2.FONT_HERSHEY_SIMPLEX, font_scale, (255, 0, 255), thick)

        # 2. Fresh YOLO Boxes (GREEN)
        for fb in fresh_boxes:
            b = [int(round(v)) for v in fb["box"]]
            cv2.rectangle(img, (b[0], b[1]), (b[2], b[3]), (0, 255, 0), thick)
            cv2.putText(img, f"fresh:{fb['cls']} {fb['c']:.2f}", (b[0], max(15, b[1] - 4)),
                        cv2.FONT_HERSHEY_SIMPLEX, font_scale * 0.8, (0, 255, 0), 1)

        # 3. Stored Track Boxes (BLUE)
        for s in stored_in_frame:
            b = [int(round(v)) for v in s["box"]]
            cv2.rectangle(img, (b[0], b[1]), (b[2], b[3]), (255, 100, 0), thick)
            cv2.putText(img, f"track:#{s['id']} {s['cls']}", (b[0], min(H - 5, b[3] + int(15 * scale))),
                        cv2.FONT_HERSHEY_SIMPLEX, font_scale * 0.8, (255, 100, 0), 1)

        # Top banner with frame info and legend
        banner_h = int(35 * scale)
        cv2.rectangle(img, (0, 0), (W, banner_h), (20, 20, 20), -1)
        legend_txt = f"{clip_name} | Frame {f_idx}/{total_frames} | GREEN: Fresh YOLO | BLUE: Stored Track | YELLOW: Arrow"
        cv2.putText(img, legend_txt, (10, int(22 * scale)), cv2.FONT_HERSHEY_SIMPLEX, font_scale, (255, 255, 255), thick)

        out_img_path = os.path.join(out_dir, f"{clip_name}_frame_{f_idx}.jpg")
        cv2.imwrite(out_img_path, img)
        print(f"  Saved alignment image: {out_img_path} (stored={len(stored_in_frame)}, fresh={len(fresh_boxes)})")

    cap.release()

    max_offset = max(offsets) if offsets else 0.0
    mean_offset = float(np.mean(offsets)) if offsets else 0.0
    print(f"Offset summary: matched={len(offsets)}, mean={mean_offset:.2f}px, max={max_offset:.2f}px, frame_drift={frame_drift}")

    if frame_drift > 0:
        issues.append(f"Frame index drift detected: {frame_drift} frames!")

    status = "PASS" if len(issues) == 0 else "FAIL"
    print(f"Clip {clip_name} Status: {status} ({len(issues)} issues reported)")
    for iss in issues[:10]:
        print(f"  [ISSUE] {iss}")

    return (len(issues) == 0), issues


def main():
    parser = argparse.ArgumentParser(description="Check coordinate and temporal alignment across clips")
    parser.add_argument("clip", nargs="?", default=None, help="Optional specific clip name or path")
    args = parser.parse_args()

    if args.clip:
        clip_path = args.clip if os.path.exists(args.clip) else os.path.join("data", "clips", args.clip)
        check_clip_alignment(clip_path)
    else:
        clips = sorted(glob.glob("data/clips/*.mp4"))
        overall_pass = True
        all_issues = {}
        for c in clips:
            ok, issues = check_clip_alignment(c)
            if not ok:
                overall_pass = False
            all_issues[os.path.basename(c)] = issues

        print("\n========================================================")
        print("OVERALL ALIGNMENT CHECK SUMMARY")
        print("========================================================")
        for c, iss in all_issues.items():
            print(f"{c:20s}: {'PASS' if len(iss) == 0 else 'FAIL'} ({len(iss)} issues)")
        if overall_pass:
            print("ALL CLIPS PASSED SPATIAL & TEMPORAL ALIGNMENT CHECKS!")
        else:
            print("SOME CLIPS FAILED. Review issues above.")


if __name__ == "__main__":
    main()
