"""tools/inspect_candidates.py - Find all candidate vehicle passes in a clip and export visual evidence.
"""
import argparse
import json
import os
import cv2
import numpy as np
from itertools import permutations

def analyze_clip(clip_name):
    clip_path = f"data/clips/{clip_name}.mp4"
    tracks_path = f"data/tracks/{clip_name}.json"
    out_dir = f"output/candidates/{clip_name}"
    os.makedirs(out_dir, exist_ok=True)

    tracks = json.load(open(tracks_path))
    cap = cv2.VideoCapture(clip_path)
    fps = cap.get(cv2.CAP_PROP_FPS) or 25.0
    W, H = int(cap.get(3)), int(cap.get(4))

    # Determine general motion direction of vehicles in the clip
    displacements = []
    for tid, pts in tracks.items():
        if len(pts) >= 15:
            dx = pts[-1]["box"][0] - pts[0]["box"][0]
            dy = pts[-1]["box"][1] - pts[0]["box"][1]
            displacements.append((dx, dy))
    
    if displacements:
        mean_dx = np.mean([d[0] for d in displacements])
        mean_dy = np.mean([d[1] for d in displacements])
        print(f"[{clip_name}] Mean vehicle displacement: dx={mean_dx:.1f}, dy={mean_dy:.1f}")
    else:
        mean_dx, mean_dy = 0, -1

    # Direction vector
    norm = np.hypot(mean_dx, mean_dy) or 1.0
    f_vec = np.array([mean_dx / norm, mean_dy / norm])
    r_vec = np.array([-f_vec[1], f_vec[0]])

    # Project tracks
    proj = {}
    for tid, pts in tracks.items():
        if len(pts) < 10: continue
        f_dict = {}
        for p in pts:
            b = p["box"]
            foot = np.array([(b[0]+b[2])/2, b[3]])
            f_dict[p["f"]] = {
                "box": b,
                "cls": p["cls"],
                "fwd": float(foot @ f_vec),
                "lat": float(foot @ r_vec)
            }
        proj[tid] = f_dict

    # Find passing pairs
    candidates = []
    for ida, idb in permutations(proj.keys(), 2):
        ta, tb = proj[ida], proj[idb]
        common = sorted(set(ta).intersection(tb))
        if len(common) < 8: continue

        d_vals = [tb[f]["fwd"] - ta[f]["fwd"] for f in common]
        l_vals = [tb[f]["lat"] - ta[f]["lat"] for f in common]

        # B must start behind and end ahead
        w = min(4, len(d_vals))
        d_start = np.mean(d_vals[:w])
        d_end = np.mean(d_vals[-w:])
        net = d_end - d_start

        if d_start < 5 and d_end > 10 and net > 15:
            # Passing moment
            cross_idx = [i for i, d in enumerate(d_vals) if d >= 0]
            if not cross_idx: continue
            k = cross_idx[0]
            passing_frame = common[k]
            passing_time = passing_frame / fps
            side = "RIGHT" if np.mean(l_vals) > 0 else "LEFT"
            cls_a = ta[passing_frame]["cls"]
            cls_b = tb[passing_frame]["cls"]

            candidates.append({
                "frame": passing_frame,
                "time_s": round(passing_time, 2),
                "overtaker": idb,
                "overtaken": ida,
                "overtaker_cls": cls_b,
                "overtaken_cls": cls_a,
                "side": side,
                "d_start": round(d_start, 1),
                "d_end": round(d_end, 1),
                "lat": round(float(np.mean(l_vals)), 1)
            })

    # Sort and deduplicate candidate passes
    candidates.sort(key=lambda c: c["frame"])
    print(f"[{clip_name}] Found {len(candidates)} raw pass candidates")

    # Render snapshot for top candidates
    rendered = []
    for i, c in enumerate(candidates):
        cap.set(cv2.CAP_PROP_POS_FRAMES, c["frame"])
        ret, frame = cap.read()
        if not ret: continue
        
        # Draw overtaker (red/orange) and overtaken (blue)
        ba = proj[c["overtaken"]][c["frame"]]["box"]
        bb = proj[c["overtaker"]][c["frame"]]["box"]

        cv2.rectangle(frame, (int(ba[0]), int(ba[1])), (int(ba[2]), int(ba[3])), (255, 120, 0), 2)
        cv2.putText(frame, f"Overtaken #{c['overtaken']} ({c['overtaken_cls']})", (int(ba[0]), int(ba[1])-6), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 120, 0), 2)

        cv2.rectangle(frame, (int(bb[0]), int(bb[1])), (int(bb[2]), int(bb[3])), (0, 0, 255), 2)
        cv2.putText(frame, f"Overtaker #{c['overtaker']} ({c['overtaker_cls']})", (int(bb[0]), int(bb[1])-6), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 255), 2)

        info = f"{clip_name} | {c['time_s']}s (f={c['frame']}): #{c['overtaker']} passed #{c['overtaken']} on {c['side']}"
        cv2.putText(frame, info, (20, 40), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 255), 2)

        # Save frame
        snap_path = f"{out_dir}/cand_{i:02d}_f{c['frame']}_{c['overtaker']}_passes_{c['overtaken']}.jpg"
        # Resize if large
        if frame.shape[0] > 1080:
            frame = cv2.resize(frame, (int(frame.shape[1] * 720 / frame.shape[0]), 720))
        cv2.imwrite(snap_path, frame)
        c["snapshot"] = snap_path
        rendered.append(c)

    cap.release()
    json.dump(rendered, open(f"{out_dir}/candidates.json", "w"), indent=2)
    return rendered

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("clip", help="Clip name (e.g. good, goodboy, traffic)")
    args = parser.parse_args()
    analyze_clip(args.clip)
