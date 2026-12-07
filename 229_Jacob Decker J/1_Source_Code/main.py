"""main.py - detect + track vehicles, find overtakes, save evidence, build report.

Usage:
  python main.py videos/traffic.mp4 --config config.json
  python main.py videos/traffic.mp4 --config config.json --reuse        # skip YOLO, reuse output/tracks.json
  python main.py videos/traffic.mp4 --model yolov8s.pt --imgsz 960      # more accurate detection (slower)
  python main.py videos/traffic.mp4 --tracker botsort.yaml              # alternative tracker
  python main.py videos/traffic.mp4 --min_conf 0.5                      # hide low-confidence overtakes
  python main.py videos/traffic.mp4 --bike_mode                         # bike-heavy traffic (finds more bikes)
  python main.py videos/traffic.mp4 --no_trails                         # hide the motion-trail lines

Outputs (./output): annotated.mp4, violations.csv, report.html, tracks.json, evidence/*.jpg + clips *.mp4
Colours: RED = violation | ORANGE = legal overtake | BLUE = vehicle being overtaken | GREEN = normal
"""
import argparse
import csv
import json
import os
from collections import Counter, defaultdict, deque

import cv2

from report import make_report
from rules import RULES, detect_events, filter_by_conf, load_config, preprocess_tracks

COCO_VEHICLES = {1: "bicycle", 2: "car", 3: "motorcycle", 5: "bus", 7: "truck"}
RED, ORANGE, BLUE, GREEN = (0, 0, 255), (0, 165, 255), (255, 120, 0), (0, 200, 0)


def run_tracking(video, model_name="yolov8n.pt", conf=0.2, imgsz=640, tracker="bytetrack.yaml", bicycles=False):
    """Decode each video EXACTLY ONCE with OpenCV, feed those same frames to YOLO/ByteTrack,
    and store per frame: index, timestamp (CAP_PROP_POS_MSEC), and the frame size."""
    from ultralytics import YOLO
    model = YOLO(model_name)
    tracks = {}
    classes = [c for c in COCO_VEHICLES if bicycles or c != 1]

    cap = cv2.VideoCapture(video)
    if not cap.isOpened():
        raise FileNotFoundError(f"Could not open video file: {video}")
    fps = cap.get(cv2.CAP_PROP_FPS) or 25.0
    W = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    H = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))

    frame_idx = 0
    while True:
        ok, frame = cap.read()
        if not ok:
            break
        pos_msec = cap.get(cv2.CAP_PROP_POS_MSEC)
        if pos_msec <= 0 and frame_idx > 0:
            pos_msec = (frame_idx / fps) * 1000.0
        t_sec = round(pos_msec / 1000.0, 3)

        results = model.track(source=frame, persist=True, conf=conf, imgsz=imgsz,
                              classes=classes, tracker=tracker, verbose=False)
        r = results[0]
        if r.boxes is not None and r.boxes.id is not None:
            for i, b, c, cf in zip(r.boxes.id.int().cpu().tolist(),
                                   r.boxes.xyxy.cpu().tolist(),
                                   r.boxes.cls.int().cpu().tolist(),
                                   r.boxes.conf.cpu().tolist()):
                tracks.setdefault(str(i), []).append({
                    "f": frame_idx,
                    "t_s": t_sec,
                    "box": [round(v, 1) for v in b],
                    "cls": COCO_VEHICLES.get(c, "car"),
                    "c": round(cf, 2)
                })
        frame_idx += 1
    cap.release()
    tracks["__meta__"] = {"frame_count": frame_idx, "width": W, "height": H, "fps": fps}
    return tracks


def render(video, tracks, events, cfg, out_video, evidence_dir, show_trails=True):
    cap = cv2.VideoCapture(video)
    fps = cap.get(cv2.CAP_PROP_FPS) or 25.0
    W, H = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)), int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    writer = cv2.VideoWriter(out_video, cv2.VideoWriter_fourcc(*"mp4v"), fps, (W, H))

    # Resolution-adaptive scale factor (calibrated for 720p base)
    scale = H / 720.0
    t_thick = max(1, int(round(2 * scale)))
    box_thick = max(1, int(round(2 * scale)))
    font_sm = max(0.3, 0.5 * scale)
    font_lg = max(0.4, 0.7 * scale)
    banner_h = max(24, int(round(40 * scale)))
    counter_h = max(20, int(round(34 * scale)))
    counter_w = max(200, int(round(360 * scale)))

    by_frame = defaultdict(list)
    track_classes = {tid: Counter(p["cls"] for p in pts).most_common(1)[0][0]
                     for tid, pts in tracks.items() if not str(tid).startswith("__")}
    for tid, pts in tracks.items():
        if str(tid).startswith("__"):
            continue
        fixed_cls = track_classes[tid]
        for p in pts:
            by_frame[p["f"]].append((tid, p["box"], fixed_cls))
    line = [tuple(map(int, p)) for p in cfg.get("center_line", [])]
    directions_to_draw = []
    if "directions" in cfg and len(cfg["directions"]) >= 2:
        for d in cfg["directions"]:
            pts = d["vector"] if isinstance(d, dict) else d
            directions_to_draw.append(((int(pts[0][0]), int(pts[0][1])), (int(pts[1][0]), int(pts[1][1])), (0, 255, 0)))
    elif "direction" in cfg and len(cfg["direction"]) == 2:
        (dx1, dy1), (dx2, dy2) = cfg["direction"]
        directions_to_draw.append(((int(dx1), int(dy1)), (int(dx2), int(dy2)), (0, 255, 0)))
        if cfg.get("two_way", True):
            directions_to_draw.append(((int(dx2), int(dy2)), (int(dx1), int(dy1)), (0, 200, 255)))
    trails = defaultdict(lambda: deque(maxlen=25))

    idx = 0
    while True:
        ok, frame = cap.read()
        if not ok:
            break
        for a, b in zip(line, line[1:]):
            cv2.line(frame, a, b, (0, 255, 255), t_thick)
        for p1, p2, col in directions_to_draw:
            cv2.arrowedLine(frame, p1, p2, col, t_thick, tipLength=0.05)

        active = [e for e in events if e["frame"] - 15 <= idx <= e["frame"] + 60]
        banner, banner_color = None, None
        for tid, box, cls in by_frame.get(idx, []):
            mine = [e for e in active if str(e["overtaker"]) == str(tid)]
            passed = [e for e in active if str(e["overtaken"]) == str(tid)]
            color = BLUE if passed else GREEN
            if mine:
                color = RED if any(e["violations"] for e in mine) else ORANGE
                e = next((x for x in mine if x["violations"]), mine[0])
                if e["violations"]:
                    banner, banner_color = f"VIOLATION #{tid}: {', '.join(e['violations'])} ({e['confidence']:.0%})", RED
                elif banner_color != RED:
                    banner = f"OVERTAKE (legal) #{tid} passed #{e['overtaken']} on the {e['side']} ({e['confidence']:.0%})"
                    banner_color = ORANGE
            x1, y1, x2, y2 = map(int, box)
            trails[tid].append((int((x1 + x2) / 2), y2))
            pts = list(trails[tid])
            for a, b in (zip(pts, pts[1:]) if show_trails else []):   # motion trail
                cv2.line(frame, a, b, color, t_thick)
            cv2.rectangle(frame, (x1, y1), (x2, y2), color, box_thick + (1 if color != GREEN else 0))
            cv2.putText(frame, f"{cls} #{tid}", (x1, max(int(15 * scale), y1 - int(6 * scale))),
                        cv2.FONT_HERSHEY_SIMPLEX, font_sm, color, t_thick)
        if banner:
            cv2.rectangle(frame, (0, 0), (W, banner_h), banner_color, -1)
            cv2.putText(frame, banner, (int(10 * scale), int(banner_h * 0.7)),
                        cv2.FONT_HERSHEY_SIMPLEX, font_lg, (255, 255, 255), t_thick)

        n_ov = sum(1 for e in events if e["frame"] <= idx)       # live counters
        n_bad = sum(1 for e in events if e["frame"] <= idx and e["violations"])
        cv2.rectangle(frame, (0, H - counter_h), (counter_w, H), (30, 30, 30), -1)
        cv2.putText(frame, f"Overtakes: {n_ov}   Violations: {n_bad}",
                    (int(10 * scale), H - int(8 * scale)),
                    cv2.FONT_HERSHEY_SIMPLEX, font_lg, (255, 255, 255), t_thick)

        for i, e in enumerate(events):
            if e["frame"] == idx:
                status = "VIOLATION" if e["violations"] else "legal"
                path = os.path.join(evidence_dir, f"event_{i}_{status}_vehicle{e['overtaker']}.jpg")
                cv2.imwrite(path, frame)
                e["snapshot"] = path
        writer.write(frame)
        idx += 1
    cap.release()
    writer.release()
    return fps, idx


def save_clips(annotated, events, fps, evidence_dir, seconds=3):
    """Cut a short clip (3 s before + 3 s after) around every overtake from the annotated video."""
    cap = cv2.VideoCapture(annotated)
    total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    W, H = int(cap.get(3)), int(cap.get(4))
    for i, e in enumerate(events):
        start = max(0, e["frame"] - int(seconds * fps))
        end = min(total - 1, e["frame"] + int(seconds * fps))
        path = os.path.join(evidence_dir, f"clip_{i}_{'VIOLATION' if e['violations'] else 'legal'}.mp4")
        out = cv2.VideoWriter(path, cv2.VideoWriter_fourcc(*"mp4v"), fps, (W, H))
        cap.set(cv2.CAP_PROP_POS_FRAMES, start)
        for _ in range(end - start + 1):
            ok, fr = cap.read()
            if not ok:
                break
            out.write(fr)
        out.release()
        e["clip"] = path
    cap.release()


def process(video, config_path, out_dir="output", model_name="yolov8n.pt", reuse=False,
            tracker="bytetrack.yaml", imgsz=640, conf_car=0.35, conf_bike=0.2, min_conf=None,
            clips=True, bicycles=False, trails=True):
    if not os.path.exists(video):
        candidate_paths = [
            os.path.join(os.path.dirname(__file__), video),
            os.path.join("data", "clips", os.path.basename(video)),
            os.path.join("..", "2_Dataset_Samples", "clips", os.path.basename(video)),
            os.path.join(os.path.dirname(__file__), "data", "clips", os.path.basename(video)),
            os.path.join(os.path.dirname(__file__), "..", "2_Dataset_Samples", "clips", os.path.basename(video)),
        ]
        for cp in candidate_paths:
            if os.path.exists(cp):
                video = cp
                break
    cfg = load_config(config_path)
    if min_conf is not None:
        cfg["params"]["min_confidence"] = min_conf
    cap = cv2.VideoCapture(video)
    cfg["fps"] = cap.get(cv2.CAP_PROP_FPS) or 25          # needed for speed estimates
    cap.release()
    os.makedirs(os.path.join(out_dir, "evidence"), exist_ok=True)
    tracks_path = os.path.join(out_dir, "tracks.json")

    if reuse and os.path.exists(tracks_path):
        print("1/4 Reusing saved tracks (skipping YOLO) ...")
        tracks = json.load(open(tracks_path))
    else:
        print("1/4 Detecting + tracking vehicles ...")
        tracks = run_tracking(video, model_name, min(conf_car, conf_bike), imgsz, tracker, bicycles)
        json.dump(tracks, open(tracks_path, "w"))
    tracks = filter_by_conf(tracks, conf_car, conf_bike)
    kinds = {}
    for tid, pts in tracks.items():
        if str(tid).startswith("__") or not isinstance(pts, list) or len(pts) == 0:
            continue
        c = pts[0]["cls"]
        kinds[c] = kinds.get(c, 0) + 1
    print(f"    {len(tracks)} raw tracks {kinds}")
    tracks = preprocess_tracks(tracks, cfg)
    print(f"    {len(tracks)} tracks after joining broken ones")

    print("2/4 Checking overtaking rules ...")
    events = detect_events(tracks, cfg)
    n_bad = sum(1 for e in events if e["violations"])
    print(f"    {len(events)} overtakes found: {n_bad} violations, {len(events) - n_bad} legal")
    for e in events:
        dir_tag = f" [{e.get('direction', '')}]" if e.get('direction') else ""
        print(f"    frame {e['frame']}: {e['overtaker_class']} #{e['overtaker']} passed #{e['overtaken']} on the "
              f"{e['side']}{dir_tag} -> {', '.join(e['violations']) or 'LEGAL'} (confidence {e['confidence']:.0%})")
    if not events:
        print("    No overtakes. Run:  python diagnose.py   to see why.")

    print("3/4 Writing annotated video + snapshots ...")
    out_video = os.path.join(out_dir, "annotated.mp4")
    ev_dir = os.path.join(out_dir, "evidence")
    fps, n_frames = render(video, tracks, events, cfg, out_video, ev_dir, trails)
    if clips and events:
        print("    cutting evidence clips ...")
        save_clips(out_video, events, fps, ev_dir)

    print("4/4 Writing CSV + HTML report ...")
    csv_path = os.path.join(out_dir, "violations.csv")
    with open(csv_path, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["time_s", "frame", "overtaker_id", "vehicle", "overtaken_id", "side", "status",
                    "violations", "confidence", "direction", "speed_overtaker_kmph", "speed_overtaken_kmph",
                    "rule_description", "legal_ref", "snapshot", "clip"])
        for e in events:
            ev_time = e.get("time_s", round(e["frame"] / fps, 2))
            w.writerow([ev_time, e["frame"], e["overtaker"], e["overtaker_class"],
                        e["overtaken"], e["side"], "VIOLATION" if e["violations"] else "LEGAL",
                        "|".join(e["violations"]), e["confidence"], e.get("direction", ""),
                        e["speed_overtaker_kmph"], e["speed_overtaken_kmph"],
                        " | ".join(RULES[v]["description"] for v in e["violations"]),
                        " | ".join(RULES[v]["legal_ref"] for v in e["violations"]),
                        e.get("snapshot", ""), e.get("clip", "")])
    report = make_report(events, out_dir, video, fps, n_frames, len(tracks))
    print("Done. Open:", report, "(report) and", out_video)
    return events, out_video, csv_path


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("video")
    ap.add_argument("--config", default="config.json")
    ap.add_argument("--out", default="output")
    ap.add_argument("--model", default="yolov8n.pt")
    ap.add_argument("--tracker", default="bytetrack.yaml")
    ap.add_argument("--imgsz", type=int, default=640)
    ap.add_argument("--conf_car", type=float, default=0.35, help="min confidence for cars/buses/trucks")
    ap.add_argument("--conf_bike", type=float, default=0.2, help="min confidence for bikes (lower = finds more)")
    ap.add_argument("--bike_mode", action="store_true", help="preset for bike-heavy traffic (bigger model + image size)")
    ap.add_argument("--bicycles", action="store_true", help="also track bicycles")
    ap.add_argument("--no_trails", action="store_true", help="hide the motion-trail lines")
    ap.add_argument("--min_conf", type=float, default=None, help="hide overtakes below this confidence (0-1)")
    ap.add_argument("--no_clips", action="store_true")
    ap.add_argument("--reuse", action="store_true", help="reuse output/tracks.json instead of re-running YOLO")
    a = ap.parse_args()
    if a.bike_mode:
        a.imgsz = max(a.imgsz, 960)
        a.conf_bike = min(a.conf_bike, 0.2)
        if a.model == "yolov8n.pt":
            a.model = "yolov8s.pt"
        print(f"bike mode: model={a.model} imgsz={a.imgsz} conf_bike={a.conf_bike}")
    process(a.video, a.config, a.out, a.model, a.reuse, a.tracker, a.imgsz, a.conf_car, a.conf_bike,
            a.min_conf, not a.no_clips, a.bicycles, not a.no_trails)
