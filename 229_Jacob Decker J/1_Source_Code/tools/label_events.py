"""tools/label_events.py - Interactive tool for labeling ground-truth overtake events.

Usage:
    python tools/label_events.py data/clips/superb.mp4
    python tools/label_events.py superb.mp4

Controls:
    [Space]       : Play / Pause
    [D / Right]   : Step forward 1 frame
    [A / Left]    : Step backward 1 frame
    [W / Up]      : Jump forward 25 frames (~1 sec)
    [S / Down]    : Jump backward 25 frames (~1 sec)
    [R]           : Record an overtake event at current frame
    [L]           : List all recorded events in console
    [X]           : Delete a recorded event by index
    [P]           : Save labels to data/labels/<clip>.json
    [Q / Esc]     : Save and Exit
"""
import argparse
import json
import os
import sys
from collections import defaultdict

import cv2

# Ensure project root is in sys.path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
from main import run_tracking
from rules import RULES


def get_clip_paths(clip_arg):
    if os.path.exists(clip_arg):
        clip_path = clip_arg
    elif os.path.exists(os.path.join("data", "clips", clip_arg)):
        clip_path = os.path.join("data", "clips", clip_arg)
    elif os.path.exists(os.path.join("videos", clip_arg)):
        clip_path = os.path.join("videos", clip_arg)
    else:
        raise FileNotFoundError(f"Clip not found: {clip_arg}")

    clip_name = os.path.splitext(os.path.basename(clip_path))[0]
    tracks_path = os.path.join("data", "tracks", f"{clip_name}.json")
    labels_path = os.path.join("data", "labels", f"{clip_name}.json")
    return clip_path, clip_name, tracks_path, labels_path


def load_or_generate_tracks(clip_path, tracks_path):
    os.makedirs(os.path.dirname(tracks_path), exist_ok=True)
    if os.path.exists(tracks_path):
        print(f"Loading cached tracks from {tracks_path} ...")
        with open(tracks_path, "r") as f:
            return json.load(f)

    # Check fallback in output/tracks.json if clip matches
    if os.path.exists("output/tracks.json"):
        ans = input(f"Found output/tracks.json. Use it for {tracks_path}? [Y/n]: ").strip().lower()
        if ans in ("", "y", "yes"):
            with open("output/tracks.json", "r") as f:
                tracks = json.load(f)
            with open(tracks_path, "w") as f:
                json.dump(tracks, f)
            return tracks

    print(f"Generating tracks for {clip_path} using YOLOv8 + ByteTrack ...")
    tracks = run_tracking(clip_path, model_name="yolov8n.pt", conf=0.2, imgsz=640)
    with open(tracks_path, "w") as f:
        json.dump(tracks, f)
    print(f"Saved tracks to {tracks_path}")
    return tracks


def load_labels(labels_path):
    if os.path.exists(labels_path):
        with open(labels_path, "r") as f:
            labels = json.load(f)
            print(f"Loaded {len(labels)} existing labels from {labels_path}")
            return labels
    return []


def save_labels(labels, labels_path):
    os.makedirs(os.path.dirname(labels_path), exist_ok=True)
    with open(labels_path, "w") as f:
        json.dump(labels, f, indent=2)
    print(f"[SAVED] {len(labels)} events saved to {labels_path}")


def record_event_prompt(current_frame, current_time, active_tids):
    print("\n" + "=" * 50)
    print(f"RECORD OVERTAKE EVENT at frame {current_frame} ({current_time:.2f}s)")
    print(f"Active vehicles on screen: {sorted(active_tids, key=lambda x: int(x) if x.isdigit() else x)}")
    print("=" * 50)

    try:
        overtaker = input("Overtaker ID (vehicle that passes): ").strip()
        if not overtaker:
            print("Cancelled.")
            return None

        overtaken = input("Overtaken ID (vehicle being passed): ").strip()
        if not overtaken:
            print("Cancelled.")
            return None

        side_input = input("Passing Side [r=RIGHT, l=LEFT] (default: r): ").strip().lower()
        side = "LEFT" if side_input == "l" else "RIGHT"

        status_input = input("Event Type [l=legal, v=violation] (default: l): ").strip().lower()
        status = "violation" if status_input == "v" else "legal"

        violations = []
        if status == "violation":
            print("\nSelect Violation Rules (comma-separated numbers):")
            rule_keys = list(RULES.keys())
            for idx, rk in enumerate(rule_keys, 1):
                print(f"  [{idx}] {rk} : {RULES[rk]['description']}")
            sel = input("Enter rule numbers (e.g. 1 or 1,5): ").strip()
            for token in sel.split(","):
                token = token.strip()
                if token.isdigit() and 1 <= int(token) <= len(rule_keys):
                    violations.append(rule_keys[int(token) - 1])

        event = {
            "frame": int(current_frame),
            "time_s": round(float(current_time), 2),
            "overtaker": str(overtaker),
            "overtaken": str(overtaken),
            "side": side,
            "type": status,
            "violations": sorted(set(violations))
        }
        print(f"Added: #{overtaker} passed #{overtaken} on {side} -> {status.upper()} {violations}")
        return event
    except (KeyboardInterrupt, EOFError):
        print("\nInput cancelled.")
        return None


def main():
    parser = argparse.ArgumentParser(description="Interactive video player for labeling ground-truth overtake events")
    parser.add_argument("clip", help="Path to video clip or clip name (e.g. superb.mp4)")
    args = parser.parse_args()

    clip_path, clip_name, tracks_path, labels_path = get_clip_paths(args.clip)
    tracks = load_or_generate_tracks(clip_path, tracks_path)
    labels = load_labels(labels_path)

    # Index tracks by frame
    by_frame = defaultdict(list)
    for tid, pts in tracks.items():
        for p in pts:
            by_frame[p["f"]].append((tid, p["box"], p["cls"]))

    cap = cv2.VideoCapture(clip_path)
    fps = cap.get(cv2.CAP_PROP_FPS) or 25.0
    total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    W, H = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)), int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))

    current_frame = 0
    paused = True
    window_name = f"Event Labeler - {clip_name}"
    cv2.namedWindow(window_name, cv2.WINDOW_NORMAL)

    print("\n" + "=" * 60)
    print(f"Starting Event Labeler for {clip_name} ({total_frames} frames @ {fps:.1f} fps)")
    print("Press [Space] to play/pause, [R] to record event, [P] to save, [Q] to exit.")
    print("=" * 60 + "\n")

    while True:
        cap.set(cv2.CAP_PROP_POS_FRAMES, current_frame)
        ret, frame = cap.read()
        if not ret:
            current_frame = max(0, total_frames - 1)
            paused = True
            cap.set(cv2.CAP_PROP_POS_FRAMES, current_frame)
            ret, frame = cap.read()
            if not ret:
                break

        current_time = current_frame / fps
        active_tids = []

        # Draw vehicle boxes
        for tid, box, cls_name in by_frame.get(current_frame, []):
            active_tids.append(tid)
            x1, y1, x2, y2 = map(int, box)
            cv2.rectangle(frame, (x1, y1), (x2, y2), (0, 255, 0), 2)
            cv2.putText(frame, f"#{tid} {cls_name}", (x1, max(15, y1 - 4)),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.45, (0, 255, 0), 1)

        # Draw recorded events near this frame
        nearby_events = [e for e in labels if abs(e["frame"] - current_frame) <= int(fps)]
        if nearby_events:
            for i, ev in enumerate(nearby_events):
                col = (0, 0, 255) if ev["type"] == "violation" else (0, 200, 255)
                msg = f"EVENT: #{ev['overtaker']} passed #{ev['overtaken']} ({ev['type'].upper()})"
                cv2.putText(frame, msg, (10, 60 + i * 22), cv2.FONT_HERSHEY_SIMPLEX, 0.6, col, 2)

        # Top status bar
        status_text = "PAUSED" if paused else "PLAYING"
        top_bar = f"Frame {current_frame}/{total_frames} ({current_time:.2f}s) | {status_text} | Labels: {len(labels)}"
        cv2.rectangle(frame, (0, 0), (W, 30), (30, 30, 30), -1)
        cv2.putText(frame, top_bar, (10, 20), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (255, 255, 255), 1)

        cv2.imshow(window_name, frame)

        wait_ms = 1 if not paused else 0
        key = cv2.waitKey(wait_ms) & 0xFF

        if key in (ord("q"), 27):  # Q or Esc
            save_labels(labels, labels_path)
            break
        elif key == ord(" "):  # Space
            paused = not paused
        elif key in (ord("d"), 83):  # D or Right arrow
            current_frame = min(total_frames - 1, current_frame + 1)
        elif key in (ord("a"), 81):  # A or Left arrow
            current_frame = max(0, current_frame - 1)
        elif key in (ord("w"), 82):  # W or Up arrow (jump +25 frames)
            current_frame = min(total_frames - 1, current_frame + int(fps))
        elif key in (ord("s"), 84):  # S or Down arrow (jump -25 frames)
            current_frame = max(0, current_frame - int(fps))
        elif key == ord("p"):  # P (save)
            save_labels(labels, labels_path)
        elif key == ord("l"):  # L (list)
            print("\n--- Current Recorded Events ---")
            for idx, ev in enumerate(labels):
                print(f"[{idx}] Frame {ev['frame']:4d} ({ev['time_s']:5.2f}s): #{ev['overtaker']} passed #{ev['overtaken']} on {ev['side']} -> {ev['type'].upper()} {ev.get('violations', [])}")
            print("-------------------------------\n")
        elif key == ord("x"):  # X (delete)
            if labels:
                try:
                    del_idx = int(input(f"Enter event index to delete (0 to {len(labels)-1}): "))
                    if 0 <= del_idx < len(labels):
                        removed = labels.pop(del_idx)
                        print(f"Deleted event: {removed}")
                except ValueError:
                    print("Invalid index.")
            else:
                print("No labels to delete.")
        elif key == ord("r"):  # R (record)
            paused = True
            ev = record_event_prompt(current_frame, current_time, active_tids)
            if ev:
                labels.append(ev)
                labels.sort(key=lambda x: x["frame"])
                save_labels(labels, labels_path)
        else:
            if not paused:
                current_frame += 1
                if current_frame >= total_frames:
                    paused = True
                    current_frame = total_frames - 1

    cap.release()
    cv2.destroyAllWindows()


if __name__ == "__main__":
    main()
