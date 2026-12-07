"""evaluate.py - Measure precision, recall, F1, and label accuracy against pair-level ground truth.

Usage:
    python evaluate.py                                        # Evaluate all clips in data/labels/
    python evaluate.py data/labels/superb.json                # Evaluate single clip labels
    python evaluate.py ground_truth.csv output/violations.csv # Legacy mode (backward compatible)
    python evaluate.py --from_tracks                          # Run rules on cached tracks and evaluate
    python evaluate.py --tol 2.0                              # Set match tolerance in seconds (default: 2.0s)
"""
import argparse
import csv
import glob
import json
import os
import sys

# Ensure project root is in sys.path
sys.path.insert(0, os.path.abspath(os.path.dirname(__file__)))
from rules import RULES, detect_events, load_config, preprocess_tracks


def load_legacy_csv(path, status_col="type"):
    with open(path, "r") as f:
        return [
            {
                "time_s": float(r["time_s"]),
                "overtaker": None,
                "overtaken": None,
                "type": r[status_col].strip().lower(),
                "violations": [r[status_col].strip().upper()] if r[status_col].strip().lower() == "violation" else []
            }
            for r in csv.DictReader(f)
        ]


def load_ground_truth(path):
    if path.endswith(".csv"):
        return load_legacy_csv(path, status_col="type")
    with open(path, "r") as f:
        data = json.load(f)
    events = []
    for r in data:
        events.append({
            "time_s": float(r.get("time_s", 0.0)),
            "frame": int(r.get("frame", 0)),
            "overtaker": str(r.get("overtaker", "")),
            "overtaken": str(r.get("overtaken", "")),
            "side": r.get("side", "").upper(),
            "type": r.get("type", "legal").strip().lower(),
            "violations": [v.strip().upper() for v in r.get("violations", [])]
        })
    return events


def load_predictions_csv(path):
    if not os.path.exists(path):
        return []
    with open(path, "r") as f:
        reader = csv.DictReader(f)
        events = []
        for r in reader:
            raw_viol = r.get("violations", "").strip()
            viols = [v.strip().upper() for v in raw_viol.split("|") if v.strip()]
            status = r.get("status", "LEGAL").strip().lower()
            events.append({
                "time_s": float(r.get("time_s", 0.0)),
                "frame": int(r.get("frame", 0)),
                "overtaker": str(r.get("overtaker_id", "")),
                "overtaken": str(r.get("overtaken_id", "")),
                "side": r.get("side", "").upper(),
                "type": "violation" if (status == "violation" or viols) else "legal",
                "violations": viols,
                "confidence": float(r.get("confidence", 1.0)),
                "direction": r.get("direction", "")
            })
        return events


def predict_from_tracks(clip_name, cfg_path="config.json"):
    candidate_tracks = [
        os.path.join("data", "tracks", f"{clip_name}.json"),
        os.path.join("..", "2_Dataset_Samples", "tracks", f"{clip_name}.json"),
        os.path.join("..", "data", "tracks", f"{clip_name}.json"),
        os.path.join(os.path.dirname(__file__), "..", "2_Dataset_Samples", "tracks", f"{clip_name}.json"),
        os.path.join(os.path.dirname(__file__), "data", "tracks", f"{clip_name}.json"),
        "output/tracks.json",
        os.path.join(os.path.dirname(__file__), "output", "tracks.json")
    ]
    tracks_path = None
    for p in candidate_tracks:
        if os.path.exists(p):
            tracks_path = p
            break
    if not tracks_path:
        raise FileNotFoundError(f"No tracks found for {clip_name} at any candidate path: {candidate_tracks[:2]}")

    # Specific clip config or default
    candidate_configs = [
        os.path.join("data", "configs", f"{clip_name}.json"),
        os.path.join("..", "2_Dataset_Samples", "configs", f"{clip_name}.json"),
        os.path.join("..", "data", "configs", f"{clip_name}.json"),
        os.path.join(os.path.dirname(__file__), "..", "2_Dataset_Samples", "configs", f"{clip_name}.json"),
        os.path.join(os.path.dirname(__file__), "data", "configs", f"{clip_name}.json"),
        cfg_path,
        os.path.join(os.path.dirname(__file__), cfg_path)
    ]
    clip_cfg_path = None
    for p in candidate_configs:
        if os.path.exists(p):
            clip_cfg_path = p
            break
    if not clip_cfg_path:
        clip_cfg_path = cfg_path

    with open(tracks_path, "r") as f:
        raw_tracks = json.load(f)

    meta = raw_tracks.get("__meta__", {})
    vid_size = (meta.get("width"), meta.get("height")) if ("width" in meta and "height" in meta) else None

    cfg = load_config(clip_cfg_path, video_size=vid_size)

    fps = cfg.get("fps") or meta.get("fps")
    if not fps:
        video_path = os.path.join("data", "clips", f"{clip_name}.mp4")
        if os.path.exists(video_path):
            import cv2
            cap = cv2.VideoCapture(video_path)
            detected_fps = cap.get(cv2.CAP_PROP_FPS)
            cap.release()
            if detected_fps and detected_fps > 0:
                fps = detected_fps
    if not fps:
        fps = 25.0

    pre = preprocess_tracks(raw_tracks, cfg)
    events = detect_events(pre, cfg)

    preds = []
    for e in events:
        event_time = e.get("time_s")
        if event_time is None:
            event_time = round(e["frame"] / fps, 2)
        preds.append({
            "time_s": event_time,
            "frame": e["frame"],
            "overtaker": str(e["overtaker"]),
            "overtaken": str(e["overtaken"]),
            "side": e["side"],
            "type": "violation" if e["violations"] else "legal",
            "violations": e["violations"],
            "confidence": e["confidence"],
            "direction": e.get("direction", "")
        })
    return preds


def match_events(truth, pred, tol=2.0):
    """Pair-level and timestamp-level matching.
    Returns:
        matched: list of (t_idx, p_idx)
        unmatched_truth: list of t_idx (FN)
        unmatched_pred: list of p_idx (FP)
    """
    matched = []
    used_p = set()
    used_t = set()

    # Pass 1: Match by exact vehicle pair (overtaker & overtaken) within tol seconds
    for t_idx, t in enumerate(truth):
        best_p, min_dt = None, tol + 1e-5
        for p_idx, p in enumerate(pred):
            if p_idx in used_p:
                continue
            if t["overtaker"] and p["overtaker"] and (t["overtaker"] == p["overtaker"] and t["overtaken"] == p["overtaken"]):
                dt = abs(p["time_s"] - t["time_s"])
                if dt <= tol and dt < min_dt:
                    best_p, min_dt = p_idx, dt
        if best_p is not None:
            matched.append((t_idx, best_p, "pair_match"))
            used_p.add(best_p)
            used_t.add(t_idx)

    # Pass 2: Timestamp-based fallback for tracker ID switches within tol seconds
    for t_idx, t in enumerate(truth):
        if t_idx in used_t:
            continue
        best_p, min_dt = None, tol + 1e-5
        for p_idx, p in enumerate(pred):
            if p_idx in used_p:
                continue
            dt = abs(p["time_s"] - t["time_s"])
            if dt <= tol and dt < min_dt:
                best_p, min_dt = p_idx, dt
        if best_p is not None:
            matched.append((t_idx, best_p, "time_fallback"))
            used_p.add(best_p)
            used_t.add(t_idx)

    unmatched_truth = [i for i in range(len(truth)) if i not in used_t]
    unmatched_pred = [i for i in range(len(pred)) if i not in used_p]
    return matched, unmatched_truth, unmatched_pred


def compute_metrics(truth, pred, tol=2.0):
    matched, fn_indices, fp_indices = match_events(truth, pred, tol=tol)
    tp = len(matched)
    fp = len(fp_indices)
    fn = len(fn_indices)

    prec = tp / (tp + fp) if (tp + fp) > 0 else 0.0
    rec = tp / (tp + fn) if (tp + fn) > 0 else 0.0
    f1 = 2 * prec * rec / (prec + rec) if (prec + rec) > 0 else 0.0

    # Label accuracy among TP
    label_correct = 0
    confusion = {"legal_legal": 0, "legal_violation": 0, "violation_legal": 0, "violation_violation": 0}
    rule_confusion = {}

    for t_idx, p_idx, _ in matched:
        t_type = truth[t_idx]["type"]
        p_type = pred[p_idx]["type"]
        is_type_match = (t_type == p_type)
        if is_type_match:
            label_correct += 1

        confusion[f"{t_type}_{p_type}"] += 1

        # Track rule classifications
        t_rules = truth[t_idx]["violations"] or ["LEGAL"]
        p_rules = pred[p_idx]["violations"] or ["LEGAL"]
        for tr in t_rules:
            for pr in p_rules:
                rule_confusion[tr] = rule_confusion.get(tr, {})
                rule_confusion[tr][pr] = rule_confusion.get(tr, {}).get(pr, 0) + 1

    label_acc = (label_correct / tp) if tp > 0 else 0.0

    return {
        "truth_count": len(truth),
        "pred_count": len(pred),
        "tp": tp,
        "fp": fp,
        "fn": fn,
        "precision": prec,
        "recall": rec,
        "f1": f1,
        "label_acc": label_acc,
        "label_correct": label_correct,
        "confusion": confusion,
        "rule_confusion": rule_confusion,
        "matched": matched,
        "fn_indices": fn_indices,
        "fp_indices": fp_indices
    }


def print_confusion_matrix(confusion):
    print("\nConfusion Matrix (Status):")
    print("                 Pred LEGAL  Pred VIOLATION")
    print(f"  True LEGAL       {confusion['legal_legal']:8d}        {confusion['legal_violation']:8d}")
    print(f"  True VIOLATION   {confusion['violation_legal']:8d}        {confusion['violation_violation']:8d}")


def evaluate_single(clip_name, truth_path, pred_source, tol=2.0, from_tracks=False):
    truth = load_ground_truth(truth_path)
    if from_tracks:
        pred = predict_from_tracks(clip_name)
    elif os.path.exists(pred_source):
        pred = load_predictions_csv(pred_source)
    else:
        # Check standard output/violations.csv
        pred = load_predictions_csv("output/violations.csv")

    m = compute_metrics(truth, pred, tol=tol)
    return m, truth, pred


def main():
    parser = argparse.ArgumentParser(description="Evaluate overtake detection against ground-truth labels")
    parser.add_argument("truth", nargs="?", default=None, help="Path to ground truth JSON/CSV or clip name")
    parser.add_argument("pred", nargs="?", default="output/violations.csv", help="Path to predicted violations.csv")
    parser.add_argument("--tol", type=float, default=2.0, help="Matching tolerance in seconds (default: 2.0)")
    parser.add_argument("--from_tracks", action="store_true", help="Run rules engine directly on cached tracks")
    args = parser.parse_args()

    # Determine evaluation mode: single file vs batch directory
    if args.truth and os.path.isfile(args.truth):
        clip_name = os.path.splitext(os.path.basename(args.truth))[0]
        m, truth, pred = evaluate_single(clip_name, args.truth, args.pred, tol=args.tol, from_tracks=args.from_tracks)

        print("\n" + "=" * 65)
        print(f"EVALUATION REPORT: {clip_name}")
        print("=" * 65)
        print(f"Ground-Truth Events : {m['truth_count']}")
        print(f"Predicted Events    : {m['pred_count']}")
        print(f"Correct (TP)        : {m['tp']}")
        print(f"False Alarms (FP)   : {m['fp']}")
        print(f"Missed Events (FN)  : {m['fn']}")
        print("-" * 65)
        print(f"Precision           : {m['precision']:.1%}")
        print(f"Recall              : {m['recall']:.1%}")
        print(f"F1 Score            : {m['f1']:.1%}")
        print(f"Label Accuracy (TP) : {m['label_acc']:.1%} ({m['label_correct']}/{m['tp']})")
        print_confusion_matrix(m["confusion"])

        if m["fn_indices"]:
            print("\nMissed Events (False Negatives):")
            for idx in m["fn_indices"]:
                t = truth[idx]
                print(f"  - Frame {t.get('frame', 'N/A')} ({t['time_s']:.2f}s): #{t['overtaker']} passed #{t['overtaken']} on {t['side']} [{t['type'].upper()}]")

        if m["fp_indices"]:
            print("\nSpurious Events (False Positives):")
            for idx in m["fp_indices"]:
                p = pred[idx]
                print(f"  - Frame {p.get('frame', 'N/A')} ({p['time_s']:.2f}s): #{p['overtaker']} passed #{p['overtaken']} on {p['side']} [{p['type'].upper()}] (conf {p['confidence']:.0%})")
        print("=" * 65 + "\n")
        return

    # Batch evaluation over data/labels/
    candidate_label_dirs = [
        os.path.join("data", "labels"),
        os.path.join("..", "2_Dataset_Samples", "labels"),
        os.path.join("..", "data", "labels"),
        os.path.join(os.path.dirname(__file__), "..", "2_Dataset_Samples", "labels"),
        os.path.join(os.path.dirname(__file__), "data", "labels")
    ]
    label_files = []
    for ld in candidate_label_dirs:
        found = sorted(glob.glob(os.path.join(ld, "*.json")))
        if found:
            label_files = found
            break
    if not label_files:
        print("No ground-truth label files found in data/labels/.")
        print("Run `python tools/label_events.py <clip>` to create ground-truth labels first.")
        # Fallback to legacy ground_truth.csv if present
        if os.path.exists("ground_truth.csv"):
            print("Found ground_truth.csv, running legacy evaluation ...")
            m, truth, pred = evaluate_single("legacy", "ground_truth.csv", args.pred, tol=args.tol)
            print(f"Precision {m['precision']:.0%} | Recall {m['recall']:.0%} | F1 {m['f1']:.0%} | Label Acc: {m['label_acc']:.0%}")
        return

    print("\n" + "=" * 78)
    print(f"BATCH EVALUATION: {len(label_files)} clips in data/labels/")
    print("=" * 78)
    header = f"{'Clip':<16} | {'True':>5} | {'Pred':>5} | {'TP':>4} | {'FP':>4} | {'FN':>4} | {'Prec':>6} | {'Recall':>6} | {'F1':>6} | {'LblAcc':>6}"
    print(header)
    print("-" * 78)

    tot_true, tot_pred, tot_tp, tot_fp, tot_fn, tot_lbl_ok = 0, 0, 0, 0, 0, 0
    tot_confusion = {"legal_legal": 0, "legal_violation": 0, "violation_legal": 0, "violation_violation": 0}

    for lf in label_files:
        clip_name = os.path.splitext(os.path.basename(lf))[0]
        m, _, _ = evaluate_single(clip_name, lf, args.pred, tol=args.tol, from_tracks=args.from_tracks)
        tot_true += m["truth_count"]
        tot_pred += m["pred_count"]
        tot_tp += m["tp"]
        tot_fp += m["fp"]
        tot_fn += m["fn"]
        tot_lbl_ok += m["label_correct"]
        for k in tot_confusion:
            tot_confusion[k] += m["confusion"][k]

        row = f"{clip_name:<16} | {m['truth_count']:5d} | {m['pred_count']:5d} | {m['tp']:4d} | {m['fp']:4d} | {m['fn']:4d} | {m['precision']:6.1%} | {m['recall']:6.1%} | {m['f1']:6.1%} | {m['label_acc']:6.1%}"
        print(row)

    print("-" * 78)
    overall_prec = tot_tp / (tot_tp + tot_fp) if (tot_tp + tot_fp) > 0 else 0.0
    overall_rec = tot_tp / (tot_tp + tot_fn) if (tot_tp + tot_fn) > 0 else 0.0
    overall_f1 = 2 * overall_prec * overall_rec / (overall_prec + overall_rec) if (overall_prec + overall_rec) > 0 else 0.0
    overall_lbl_acc = (tot_lbl_ok / tot_tp) if tot_tp > 0 else 0.0

    summary_row = f"{'OVERALL':<16} | {tot_true:5d} | {tot_pred:5d} | {tot_tp:4d} | {tot_fp:4d} | {tot_fn:4d} | {overall_prec:6.1%} | {overall_rec:6.1%} | {overall_f1:6.1%} | {overall_lbl_acc:6.1%}"
    print(summary_row)
    print_confusion_matrix(tot_confusion)
    print("=" * 78 + "\n")


if __name__ == "__main__":
    main()
