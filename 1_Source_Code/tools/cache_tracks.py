"""tools/cache_tracks.py - Run YOLOv8 + ByteTrack once per clip in data/clips and cache tracks.

Usage:
    python tools/cache_tracks.py               # Process all clips in data/clips/
    python tools/cache_tracks.py superb.mp4     # Process single clip
"""
import argparse
import glob
import json
import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
from main import run_tracking


def cache_clip(clip_path, out_dir="data/tracks", force=False):
    os.makedirs(out_dir, exist_ok=True)
    clip_name = os.path.splitext(os.path.basename(clip_path))[0]
    out_path = os.path.join(out_dir, f"{clip_name}.json")
    if os.path.exists(out_path) and not force:
        print(f"[SKIP] Tracks already cached for {clip_name}: {out_path}")
        return out_path

    print(f"[TRACKING] Processing {clip_path} with YOLOv8n + ByteTrack ...")
    tracks = run_tracking(clip_path, model_name="yolov8n.pt", conf=0.2, imgsz=640)
    with open(out_path, "w") as f:
        json.dump(tracks, f)
    print(f"[CACHED] Saved {len(tracks)} tracks to {out_path}")
    return out_path


def main():
    parser = argparse.ArgumentParser(description="Cache tracks for clips in data/clips/")
    parser.add_argument("clip", nargs="?", default=None, help="Optional specific clip to process")
    parser.add_argument("--force", action="store_true", help="Force re-generation of tracks")
    args = parser.parse_args()

    if args.clip:
        clip_path = args.clip if os.path.exists(args.clip) else os.path.join("data", "clips", args.clip)
        if not os.path.exists(clip_path):
            raise FileNotFoundError(f"Clip not found: {clip_path}")
        cache_clip(clip_path, force=args.force)
    else:
        clips = sorted(glob.glob("data/clips/*.mp4"))
        if not clips:
            print("No clips found in data/clips/")
            return
        print(f"Found {len(clips)} clips in data/clips/: {[os.path.basename(c) for c in clips]}")
        for c in clips:
            cache_clip(c, force=args.force)


if __name__ == "__main__":
    main()
