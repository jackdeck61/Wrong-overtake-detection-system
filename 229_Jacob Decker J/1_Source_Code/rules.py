"""rules.py - traffic-law engine for wrong-overtaking detection (India, left-hand traffic).

tracks format (produced by main.run_tracking):
{ "7": [ {"f": 12, "box": [x1,y1,x2,y2], "cls": "car"}, ... ], ... }

Legal basis: Rules of the Road Regulations 1989 (made under s.118 Motor Vehicles Act 1988).
Always double-check regulation numbers against the official PDF before quoting them.

Accuracy upgrades in this version:
  * stitch_tracks()   : joins fragments of the same vehicle when the tracker changes its ID
  * ground-plane mode : optional homography (add_ground.py) so distances are measured on the road,
                        not in the perspective image -> much more reliable across different videos
"""
import json
import os
from collections import Counter
from itertools import permutations

import numpy as np
from shapely.geometry import LineString, Polygon

# ----------------------------------------------------------------------------------
# 1. THE RULEBOOK
# ----------------------------------------------------------------------------------
RULES = {
    "WRONG_SIDE_OVERTAKE": {
        "description": "Overtook on the LEFT. Vehicles must pass to the right of traffic going the same way.",
        "legal_ref": "Rules of the Road Regs 1989, Reg. 4 (exceptions in Reg. 5)",
    },
    "DIVIDING_LINE_CROSSING": {
        "description": "Crossed a solid / yellow dividing line while overtaking.",
        "legal_ref": "Reg. 17(2) yellow dividing line; IRC:35 road markings; MV Act s.119",
    },
    "OVERTAKE_IN_NO_OVERTAKE_ZONE": {
        "description": "Overtook at a place where overtaking is prohibited (junction, pedestrian crossing, "
                       "bend/curve, bridge, poor visibility).",
        "legal_ref": "Reg. 6 (overtaking prohibited in certain cases)",
    },
    "WRONG_SIDE_OF_ROAD": {
        "description": "Drove into the oncoming carriageway / wrong side of the road while overtaking.",
        "legal_ref": "Keep-left rule, Rules of the Road Regs 1989; MV Act s.184 (dangerous driving)",
    },
    "UNSAFE_CUT_IN": {
        "description": "Cut back in front of the overtaken vehicle before a safe distance was gained.",
        "legal_ref": "General safe-overtaking duty, Reg. 6/7; MV Act s.184",
    },
}

# ----------------------------------------------------------------------------------
# 2. SETTINGS
# ----------------------------------------------------------------------------------
# Resolution- and framerate-invariant default parameters.
# Temporal parameters are defined in SECONDS; spatial parameters scale with vehicle dimensions.
DEFAULT_PARAMS = {
    # Time-based thresholds (seconds)
    "min_track_time_s": 0.5,       # vehicle must be tracked for >= 0.5 s
    "min_overlap_time_s": 0.4,     # pair must share >= 0.4 s of overlap
    "window_time_s": 0.5,          # passing side measured within +/- 0.5 s of pass moment
    "stitch_gap_s": 0.5,           # max temporal gap to re-join fragmented tracks
    # Frame fallbacks (used when fps is unknown, assuming 25 fps)
    "min_track_len": 15, "min_overlap": 10, "margin": 10, "window": 12,
    "max_lateral": 120, "side_min": 20, "safe_gap": 80, "cutin_lat": 15, "turn_right_shift": 40,
    "stitch_gap": 15, "stitch_dist": 50,
    "min_confidence": 0.0, # drop overtakes whose confidence score is below this (0 = keep all)
}
# Ground-plane mode: 1 unit = 5 cm (20 units per metre).
BEV_PARAMS = {
    "margin": 10, "max_lateral": 100, "side_min": 15, "safe_gap": 40,
    "cutin_lat": 10, "turn_right_shift": 30,
}
BEV_SCALE = 20  # units per metre in ground-plane mode

DEFAULT_CONFIG = {
    "drive_side": "left",
    "line_type": "solid",                       # "solid"|"double"|"yellow" -> no crossing; "broken" -> allowed
    "lane_traffic": False,                      # True on multi-lane roads: skip the left/right side rule
    "two_way": True,                            # True on two-way roads: detect overtakes in both directions
    "check_classes": ["car", "motorcycle", "bus", "truck", "bicycle"],
    "class_params": {},                         # e.g. {"motorcycle": {"side_min": 8}} overrides the bike defaults
    "center_line": [],
    "zones": [],
    "stitch": True,                             # re-join broken tracks
    "auto_direction": True,                     # automatically detect travel directions from vehicle trajectories
    "max_lat_factor": 2.0,                      # scale-invariant lateral lane width factor
    "ground": None,                             # set by add_ground.py
    "enabled_rules": list(RULES),
}
NO_CROSS_LINES = {"solid", "double", "yellow"}


def load_config(src, video_size=None):
    """Load configuration from JSON or dict, applying defaults and validating resolution against video_size (W, H)."""
    if isinstance(src, dict):
        cfg = json.loads(json.dumps(src))            # deep copy
    else:
        cfg_file = src
        if not os.path.exists(cfg_file):
            alt_path = os.path.join(os.path.dirname(__file__), src)
            if os.path.exists(alt_path):
                cfg_file = alt_path
        with open(cfg_file) as f:
            cfg = json.load(f)
    for k, v in DEFAULT_CONFIG.items():
        cfg.setdefault(k, v)
    params = dict(DEFAULT_PARAMS)
    if cfg["ground"]:
        params.update(BEV_PARAMS)
    params.update(cfg.get("params", {}))        # user values always win
    cfg["params"] = params

    # Calibration size validation & coordinate rescaling
    if video_size is not None and "calibration_size" in cfg and cfg["calibration_size"]:
        vid_w, vid_h = video_size
        calib_w, calib_h = cfg["calibration_size"]
        if (vid_w, vid_h) != (calib_w, calib_h):
            calib_aspect = calib_w / calib_h
            vid_aspect = vid_w / vid_h
            if abs(calib_aspect - vid_aspect) > 0.05:
                raise ValueError(
                    f"Config mismatch: calibration resolution is {calib_w}x{calib_h} (aspect {calib_aspect:.2f}), "
                    f"but video resolution is {vid_w}x{vid_h} (aspect {vid_aspect:.2f}). "
                    f"Aspect ratios do not match. Re-run calibration for this camera/clip."
                )
            # Aspect ratio matches -> rescale normalized coordinates to current video resolution
            scale_x = vid_w / calib_w
            scale_y = vid_h / calib_h

            def _rescale_pts(pts, norm_pts=None):
                if norm_pts is not None and len(norm_pts) == len(pts):
                    return [[p[0] * vid_w, p[1] * vid_h] for p in norm_pts]
                return [[p[0] * scale_x, p[1] * scale_y] for p in pts]

            if "direction" in cfg and cfg["direction"]:
                cfg["direction"] = _rescale_pts(cfg["direction"], cfg.get("direction_norm"))
            if "directions" in cfg:
                norm_dirs = cfg.get("directions_norm", [None] * len(cfg["directions"]))
                new_dirs = []
                for d, nd in zip(cfg["directions"], norm_dirs):
                    if isinstance(d, dict):
                        d_copy = dict(d)
                        nd_vec = nd.get("vector") if isinstance(nd, dict) else None
                        d_copy["vector"] = _rescale_pts(d["vector"], nd_vec)
                        if "x_range" in d_copy and d_copy["x_range"]:
                            d_copy["x_range"] = [d_copy["x_range"][0] * scale_x, d_copy["x_range"][1] * scale_x]
                        new_dirs.append(d_copy)
                    else:
                        new_dirs.append(_rescale_pts(d, nd))
                cfg["directions"] = new_dirs
            if "center_line" in cfg and cfg["center_line"]:
                cfg["center_line"] = _rescale_pts(cfg["center_line"], cfg.get("center_line_norm"))
            if "zones" in cfg:
                for z, nz in zip(cfg["zones"], cfg.get("zones_norm", [{}] * len(cfg["zones"]))):
                    z["points"] = _rescale_pts(z["points"], nz.get("points") if isinstance(nz, dict) else None)
    return cfg


# ----------------------------------------------------------------------------------
# 3. GEOMETRY HELPERS
# ----------------------------------------------------------------------------------
BIKE_CLASSES = {"motorcycle", "bicycle"}
# Bikes are small, fast and weave through gaps, so the thresholds are relaxed automatically:
BIKE_SCALE = {"min_track_len": 0.5, "min_overlap": 0.6, "margin": 0.6, "side_min": 0.5,
              "cutin_lat": 0.6, "safe_gap": 0.7}


def _params_for(P, cls, cfg):
    """Parameters to use when a bike is involved (scaled-down thresholds) - cars/buses/trucks use P."""
    if cls not in BIKE_CLASSES:
        return P
    Q = dict(P)
    for k, scale in BIKE_SCALE.items():
        Q[k] = P[k] * scale
    Q["min_overlap"] = max(5, int(Q["min_overlap"]))
    Q["min_track_len"] = max(8, int(Q["min_track_len"]))
    Q.update((cfg.get("class_params") or {}).get(cls, {}))
    return Q


def filter_by_conf(tracks, conf_car=0.35, conf_bike=0.2):
    """Keep a detection only if it beats the confidence threshold of its class (bikes get a lower one)."""
    out = {}
    for tid, pts in tracks.items():
        if str(tid).startswith("__") or not isinstance(pts, list):
            out[tid] = pts
            continue
        keep = [p for p in pts if p.get("c", 1.0) >= (conf_bike if p["cls"] in BIKE_CLASSES else conf_car)]
        if keep:
            out[tid] = keep
    return out


def _homography(src, dst):
    """3x3 matrix mapping 4+ src points to dst points (Direct Linear Transform, numpy only)."""
    rows = []
    for (x, y), (u, v) in zip(src, dst):
        rows.append([x, y, 1, 0, 0, 0, -u * x, -u * y, -u])
        rows.append([0, 0, 0, x, y, 1, -v * x, -v * y, -v])
    _, _, vt = np.linalg.svd(np.array(rows, float))
    H = vt[-1].reshape(3, 3)
    return H / H[2, 2]


def _warp(H, xy):
    p = np.c_[np.asarray(xy, float), np.ones(len(xy))] @ H.T
    return p[:, :2] / p[:, 2:3]


def get_homography(cfg):
    """Image -> ground-plane matrix, or None when no ground calibration was done."""
    g = cfg.get("ground")
    if not g:
        return None
    W, L = g["width_m"] * BEV_SCALE, g["length_m"] * BEV_SCALE
    dst = [(0, L), (W, L), (W, 0), (0, 0)]       # bottom-left, bottom-right, top-right, top-left
    return _homography(g["image_points"], dst)


def _axes(cfg, H=None):
    """forward unit vector f and right-hand unit vector r (in ground space if H is given)."""
    pts = np.array(cfg["direction"], float)
    if H is not None:
        pts = _warp(H, pts)
    f = pts[1] - pts[0]
    f = f / np.linalg.norm(f)
    return f, np.array([-f[1], f[0]])


def get_dominant_directions(tracks):
    """Cluster vehicle trajectories to find dominant flow directions automatically."""
    vectors = []
    for tid, pts in tracks.items():
        if len(pts) < 12:
            continue
        p0 = np.array([(pts[0]["box"][0] + pts[0]["box"][2]) / 2, pts[0]["box"][3]])
        p1 = np.array([(pts[-1]["box"][0] + pts[-1]["box"][2]) / 2, pts[-1]["box"][3]])
        v = p1 - p0
        dist = np.linalg.norm(v)
        if dist > 35.0:
            vectors.append((v / dist, dist))
    if not vectors:
        return [np.array([0.0, -1.0])]

    vecs = np.array([v[0] for v in vectors])
    weights = np.array([v[1] for v in vectors])
    angles = np.array([np.arctan2(v[1], v[0]) for v in vecs])

    hist, bin_edges = np.histogram(angles, bins=36, range=(-np.pi, np.pi), weights=weights)
    hist_smooth = np.convolve(np.tile(hist, 3), [0.2, 0.6, 0.2], mode="same")[36:72]

    peaks = []
    for i in range(36):
        prev_val = hist_smooth[(i - 1) % 36]
        next_val = hist_smooth[(i + 1) % 36]
        if hist_smooth[i] > prev_val and hist_smooth[i] > next_val and hist_smooth[i] > 0.15 * np.max(hist_smooth):
            peaks.append((hist_smooth[i], (bin_edges[i] + bin_edges[i + 1]) / 2))

    peaks.sort(key=lambda x: -x[0])
    selected_dirs = []
    for weight, ang in peaks:
        if all(abs(np.arctan2(np.sin(ang - s_ang), np.cos(ang - s_ang))) > np.radians(45)
               for s_ang in [np.arctan2(d[1], d[0]) for d in selected_dirs]):
            diffs = np.abs(np.arctan2(np.sin(angles - ang), np.cos(angles - ang)))
            close_mask = diffs < np.radians(35)
            ref_v = np.sum(vecs[close_mask] * weights[close_mask, None], axis=0)
            ref_d = ref_v / np.linalg.norm(ref_v)
            selected_dirs.append(ref_d)
        if len(selected_dirs) >= 2:
            break
    return selected_dirs


def _all_axes(cfg, H=None, tracks=None):
    """Return a list of (f, r, label, x_range) tuples for each monitored travel direction.
    Supports:
      - Automatic flow detection from vehicle trajectories (when auto_direction=True or no direction configured)
      - Explicit multiple directions: cfg['directions'] = [dir1, dir2, ...]
      - Single direction with two_way=True: forward [f, r] and opposite [-f, -r]
    """
    if cfg.get("auto_direction", False) and tracks is not None and len(tracks) >= 8:
        dirs = get_dominant_directions(tracks)
        out = []
        for i, d in enumerate(dirs):
            label = "FORWARD" if i == 0 else f"DIR_{i+1}"
            r = np.array([-d[1], d[0]])
            out.append((d, r, label, None))
        return out

    if "directions" in cfg and len(cfg["directions"]) >= 2:
        out = []
        for i, d in enumerate(cfg["directions"]):
            if isinstance(d, dict):
                pts = np.array(d["vector"], float)
                label = d.get("name", f"DIR_{i+1}")
                x_range = d.get("x_range", None)
            else:
                pts = np.array(d, float)
                label = f"DIR_{i+1}"
                x_range = None
            if H is not None:
                pts = _warp(H, pts)
            f = pts[1] - pts[0]
            f = f / np.linalg.norm(f)
            r = np.array([-f[1], f[0]])
            out.append((f, r, label, x_range))
        return out

    f, r = _axes(cfg, H)
    axes = [(f, r, "FORWARD", None)]
    if cfg.get("two_way", True):
        axes.append((-f, -r, "OPPOSITE", None))
    return axes


def _smooth(a, k=5):
    if len(a) < k:
        return a
    pad = k // 2
    ap = np.pad(a, ((pad, pad), (0, 0)), mode="edge")
    return np.vstack([np.convolve(ap[:, i], np.ones(k) / k, mode="valid")
                      for i in range(a.shape[1])]).T


def _foot(box):
    return ((box[0] + box[2]) / 2, box[3])       # bottom-centre = where tyres touch the road


def _prepare(tracks, f, r, P, H=None, cfg=None, x_range=None):
    out = {}
    fps = cfg.get("fps", 25.0) if cfg is not None else 25.0
    for tid, pts in tracks.items():
        if str(tid).startswith("__") or not isinstance(pts, list) or len(pts) == 0:
            continue
        cls = Counter(p["cls"] for p in pts).most_common(1)[0][0]
        params = _params_for(P, cls, cfg) if cfg is not None else P
        min_len = int(round(params.get("min_track_time_s", 0.5) * fps))
        min_len = max(5, min(min_len, params.get("min_track_len", 15)))
        if len(pts) < min_len:
            continue
        frames = np.array([p["f"] for p in pts])
        raw = np.array([_foot(p["box"]) for p in pts], float)
        # Filter stationary / parked vehicles (total displacement < 15 px)
        if np.hypot(raw[-1, 0] - raw[0, 0], raw[-1, 1] - raw[0, 1]) < 15.0:
            continue
        boxes = np.array([p["box"] for p in pts], float)
        full = np.arange(frames[0], frames[-1] + 1)                      # fill frames the tracker missed
        raw = np.c_[np.interp(full, frames, raw[:, 0]), np.interp(full, frames, raw[:, 1])]
        bw = np.interp(full, frames, boxes[:, 2] - boxes[:, 0])
        bh = np.interp(full, frames, boxes[:, 3] - boxes[:, 1])
        ts = np.array([p.get("t_s", p["f"] / fps) for p in pts], float)
        interp_ts = np.interp(full, frames, ts)
        frames = full
        xy = _smooth(raw)                                                # image coordinates
        if x_range is not None:
            mean_x = float(np.mean(xy[:, 0]))
            if not (x_range[0] <= mean_x <= x_range[1]):
                continue
        g = _warp(H, xy) if H is not None else xy                        # ground (or image) coordinates
        fwd, lat = g @ f, g @ r
        if fwd[-1] - fwd[0] <= 0:                                        # not moving along the arrow
            continue
        out[tid] = dict(frames=frames, t_s=interp_ts, xy=xy, fwd=fwd, lat=lat, cls=cls, w=bw, h=bh)
    return out


def _zones(cfg):
    return [(z.get("name", "zone"), z.get("type", "no_overtake"), Polygon(z["points"]))
            for z in cfg["zones"] if len(z.get("points", [])) >= 3]


# ----------------------------------------------------------------------------------
# 4. TRACK DEDUPLICATION & STITCHING
# ----------------------------------------------------------------------------------
def box_iou(b1, b2):
    """Compute Intersection-over-Union (IoU) and Intersection-over-Minimum (IoM) between two boxes."""
    x1, y1 = max(b1[0], b2[0]), max(b1[1], b2[1])
    x2, y2 = min(b1[2], b2[2]), min(b1[3], b2[3])
    inter = max(0, x2 - x1) * max(0, y2 - y1)
    a1 = (b1[2] - b1[0]) * (b1[3] - b1[1])
    a2 = (b2[2] - b2[0]) * (b2[3] - b2[1])
    union = a1 + a2 - inter
    return (inter / union if union > 0 else 0), (inter / min(a1, a2) if min(a1, a2) > 0 else 0)


def deduplicate_tracks(tracks, iou_thresh=0.55, iom_thresh=0.65):
    """Remove simultaneous duplicate tracks of the same vehicle created by tracker glitches."""
    valid_tracks = {tid: pts for tid, pts in tracks.items()
                    if not str(tid).startswith("__") and isinstance(pts, list) and len(pts) >= 12}
    sorted_tids = sorted(valid_tracks.keys(), key=lambda t: len(valid_tracks[t]), reverse=True)
    kept = {}
    for tid in sorted_tids:
        pts = valid_tracks[tid]
        f_dict = {p["f"]: p["box"] for p in pts}
        is_dup = False
        for k_tid, k_pts in kept.items():
            k_f_dict = {p["f"]: p["box"] for p in k_pts}
            common_f = set(f_dict).intersection(set(k_f_dict))
            if len(common_f) >= 8:
                ious = [box_iou(f_dict[f], k_f_dict[f]) for f in common_f]
                mean_iou = sum(x[0] for x in ious) / len(ious)
                mean_iom = sum(x[1] for x in ious) / len(ious)
                if mean_iou > iou_thresh or mean_iom > iom_thresh:
                    is_dup = True
                    break
        if not is_dup:
            kept[tid] = pts
    for tid, pts in tracks.items():
        if tid not in valid_tracks:
            kept[tid] = pts
    return kept


def stitch_tracks(tracks, max_gap=15, max_dist=50, min_track_len=5, fps=25.0):
    """Join a track that ends with one that starts a few frames later, close by, same vehicle class."""
    info = {}
    for tid, pts in tracks.items():
        if str(tid).startswith("__") or not isinstance(pts, list) or len(pts) == 0:
            continue
        boxes = np.array([p["box"] for p in pts], float)
        w_mean = float(np.mean(boxes[:, 2] - boxes[:, 0])) if len(boxes) > 0 else 40.0
        info[tid] = dict(f0=pts[0]["f"], f1=pts[-1]["f"], p0=_foot(pts[0]["box"]),
                          p1=_foot(pts[-1]["box"]), cls=Counter(p["cls"] for p in pts).most_common(1)[0][0],
                          len=len(pts), w=w_mean)
    order = sorted(info, key=lambda t: info[t]["f0"])
    nxt, taken = {}, set()
    for a in order:
        if info[a]["len"] < min_track_len:
            continue
        best, bd = None, max(max_dist, 1.2 * info[a]["w"])
        for b in order:
            if b == a or b in taken or info[b]["len"] < min_track_len:
                continue
            gap = info[b]["f0"] - info[a]["f1"]
            if gap <= 0 or gap > max_gap or info[a]["cls"] != info[b]["cls"]:
                continue
            dist = float(np.hypot(info[a]["p1"][0] - info[b]["p0"][0], info[a]["p1"][1] - info[b]["p0"][1]))
            if dist < bd:
                best, bd = b, dist
        if best is not None:
            nxt[a] = best
            taken.add(best)
    out = {}
    for a in order:
        if a in taken:
            continue
        chain, cur = list(tracks[a]), a
        while cur in nxt:
            cur = nxt[cur]
            chain += tracks[cur]
        out[a] = chain
    for tid, pts in tracks.items():
        if str(tid).startswith("__"):
            out[tid] = pts
    return out


def preprocess_tracks(tracks, cfg):
    """Call this once, then use the result for BOTH detect_events() and drawing the video."""
    moving = {}
    for tid, pts in tracks.items():
        if str(tid).startswith("__") or not isinstance(pts, list) or len(pts) == 0:
            moving[tid] = pts
            continue
        if len(pts) >= 8:
            p0 = _foot(pts[0]["box"])
            p1 = _foot(pts[-1]["box"])
            if np.hypot(p1[0] - p0[0], p1[1] - p0[1]) < 8.0:
                continue
        moving[tid] = pts
    t = deduplicate_tracks(moving)
    if cfg.get("stitch", True):
        P = cfg["params"]
        fps = cfg.get("fps", 25.0)
        gap_s = P.get("stitch_gap_s", 0.5)
        gap_frames = int(round(gap_s * fps)) if gap_s else P.get("stitch_gap", 15)
        return stitch_tracks(t, max_gap=gap_frames, max_dist=P.get("stitch_dist", 50), fps=fps)
    return t


# ----------------------------------------------------------------------------------
# 5. MAIN DETECTOR
# ----------------------------------------------------------------------------------
def detect_events(tracks, cfg):
    """Find every overtake (B passes A) across all monitored directions. 'violations' = list of RULES codes (empty = legal)."""
    P = cfg["params"]
    H = get_homography(cfg)
    line = LineString(cfg["center_line"]) if len(cfg["center_line"]) >= 2 else None
    zones = _zones(cfg)
    on = set(cfg["enabled_rules"])
    axes_list = _all_axes(cfg, H, tracks=tracks)
    events = []

    for item in axes_list:
        f, r, dir_label = item[0], item[1], item[2]
        x_range = item[3] if len(item) > 3 else None
        T = _prepare(tracks, f, r, P, H, cfg, x_range)
        for ida, idb in permutations(T, 2):                     # B tries to overtake A
            A, B = T[ida], T[idb]
            if B["cls"] not in cfg["check_classes"]:
                continue
            Q = _params_for(P, B["cls"] if B["cls"] in BIKE_CLASSES else A["cls"], cfg)   # bike-aware thresholds
            common = np.intersect1d(A["frames"], B["frames"])
            if len(common) < Q["min_overlap"]:
                continue
            ia = np.searchsorted(A["frames"], common)
            ib = np.searchsorted(B["frames"], common)
            d = B["fwd"][ib] - A["fwd"][ia]                      # >0: B ahead of A
            l = B["lat"][ib] - A["lat"][ia]                      # >0: B to the right of A

            # Physical vehicle dimensions for scale-invariance
            if "w" in A and "w" in B:
                w_veh = float(np.mean(0.5 * (A["w"][ia] + B["w"][ib])))
                h_veh = float(np.mean(0.5 * (A["h"][ia] + B["h"][ib])))
            else:
                w_veh, h_veh = 40.0, 40.0

            behind = np.where(d <= 0)[0]
            ahead = np.where(d > 0)[0]
            if len(behind) == 0 or len(ahead) == 0:
                continue
            k = int(behind[-1])                                  # moment of passing (last frame behind/level)

            # Chronological overtake progression: B must start behind and end ahead!
            w_prog = min(4, len(d))
            d_start = float(np.mean(d[:w_prog]))
            d_end = float(np.mean(d[-w_prog:]))
            net_disp = d_end - d_start

            if H is None and "w" in A:
                margin_start = max(5.0, 0.1 * h_veh)
                margin_end = max(10.0, 0.12 * h_veh)
                min_net = max(15.0, 0.20 * h_veh)
                if not (d_start <= margin_start and d_end >= margin_end and net_disp >= min_net):
                    continue
            else:
                min_net = 2 * Q["margin"]
                if not (d_start <= Q["margin"] * 0.5 and d_end >= Q["margin"] * 1.5 and net_disp >= min_net):
                    continue

            # Lateral distance check around passing moment: must be a real passing lane separation
            w = int(Q["window"])
            lo, hi = max(0, k - w), min(len(d), k + w + 1)
            side = float(np.mean(l[lo:hi]))

            if H is None and "w" in A:
                eff_side_min = 0.25 * w_veh if B["cls"] in BIKE_CLASSES else 0.40 * w_veh
                eff_max_lat = max(Q["max_lateral"], cfg.get("max_lat_factor", 2.2) * w_veh)
            else:
                eff_side_min = Q["side_min"]
                eff_max_lat = Q["max_lateral"]

            if not (eff_side_min <= abs(side) <= eff_max_lat):
                continue

            # confidence score 0..1: how long we watched, how clear the side was, how decisive the pass was
            conf = (min(1.0, len(common) / (2 * Q["min_overlap"]))
                    + min(1.0, abs(side) / (2 * eff_side_min))
                    + min(1.0, min(len(A["frames"]), len(B["frames"])) / (2 * Q["min_track_len"]))
                    + min(1.0, float(net_disp) / (4 * Q["margin"]))) / 4
            if conf < Q["min_confidence"]:
                continue

            # approximate speeds (km/h) - only meaningful in ground-plane mode
            sp_b = sp_a = None
            fps = cfg.get("fps")
            if H is not None and fps and common[hi - 1] > common[lo]:
                kmh = fps / BEV_SCALE * 3.6 / (common[hi - 1] - common[lo])
                sp_b = round(abs(B["fwd"][ib][hi - 1] - B["fwd"][ib][lo]) * kmh, 1)
                sp_a = round(abs(A["fwd"][ia][hi - 1] - A["fwd"][ia][lo]) * kmh, 1)

            m = (B["frames"] >= common[lo]) & (B["frames"] <= common[hi - 1])
            seg = B["xy"][m]                                     # image-space path (lines/zones are drawn in image space)
            path = LineString(seg) if len(seg) >= 2 else None
            v, details = [], []

            if "WRONG_SIDE_OVERTAKE" in on and not cfg["lane_traffic"] and abs(side) >= eff_side_min:
                wrong = side < 0 if cfg["drive_side"] == "left" else side > 0
                a_lat = A["lat"][ia]
                w = Q["window"]
                a_shift = a_lat[min(len(d) - 1, k + w)] - a_lat[max(0, k - w)]
                a_turn = (a_shift > Q["turn_right_shift"]) if cfg["drive_side"] == "left" \
                    else (a_shift < -Q["turn_right_shift"])
                if wrong and a_turn:
                    details.append("left pass allowed: vehicle ahead appears to be turning right")
                elif wrong:
                    v.append("WRONG_SIDE_OVERTAKE")

            if path is not None:
                if ("DIVIDING_LINE_CROSSING" in on and line is not None
                        and cfg["line_type"] in NO_CROSS_LINES and path.intersects(line)):
                    v.append("DIVIDING_LINE_CROSSING")
                for name, ztype, poly in zones:
                    if not path.intersects(poly):
                        continue
                    if ztype == "no_overtake" and "OVERTAKE_IN_NO_OVERTAKE_ZONE" in on:
                        v.append("OVERTAKE_IN_NO_OVERTAKE_ZONE")
                        details.append(f"zone: {name}")
                    elif ztype == "oncoming" and "WRONG_SIDE_OF_ROAD" in on:
                        v.append("WRONG_SIDE_OF_ROAD")
                        details.append(f"zone: {name}")

            if "UNSAFE_CUT_IN" in on and abs(side) >= eff_side_min:
                dk, lk = d[k:], l[k:]
                if H is None and "w" in A and B["cls"] not in BIKE_CLASSES:
                    eff_safe_gap = max(Q["safe_gap"], 1.2 * h_veh)
                    eff_cutin_lat = max(Q["cutin_lat"], 0.5 * w_veh)
                else:
                    eff_safe_gap = Q["safe_gap"]
                    eff_cutin_lat = Q["cutin_lat"]
                if np.any((dk >= 0) & (dk < eff_safe_gap) & (np.abs(lk) < eff_cutin_lat)):
                    v.append("UNSAFE_CUT_IN")

            time_val = round(float(A["t_s"][ia[k]]), 2) if "t_s" in A else round(float(common[k] / fps), 2)
            events.append(dict(
                frame=int(common[k]), time_s=time_val, overtaker=idb, overtaken=ida,
                overtaker_class=B["cls"], side="RIGHT" if side > 0 else "LEFT",
                violations=sorted(set(v)), details=details, confidence=round(conf, 2),
                speed_overtaker_kmph=sp_b, speed_overtaken_kmph=sp_a,
                direction=dir_label))

    events = sorted(events, key=lambda e: e["frame"])
    unique = []
    seen = set()
    for e in events:
        key = (e["overtaker"], e["overtaken"])
        if key in seen:
            continue
        seen.add(key)
        unique.append(e)
    return unique
