"""tools/leave_one_out_cv.py - Leave-One-Clip-Out Cross-Validation.

Strict validation: for each fold, hyperparameters (e.g. max_lat_factor) are selected
solely on training clips, and evaluated strictly on the unseen held-out test clip.
Never tune on the same clip you report final results on.
"""
import json
import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
from evaluate import compute_metrics, load_ground_truth
from rules import load_config, preprocess_tracks, detect_events

CLIPS = ["superb", "good", "goodboy", "traffic"]
CANDIDATE_FACTORS = [2.0, 2.1, 2.2, 2.3]


def load_clip_data(clip):
    truth = load_ground_truth(f"data/labels/{clip}.json")
    raw_tracks = json.load(open(f"data/tracks/{clip}.json"))
    meta = raw_tracks.get("__meta__", {})
    W = meta.get("width", 640)
    H = meta.get("height", 360)
    fps = meta.get("fps", 25.0)

    cfg_path = os.path.join("data", "configs", f"{clip}.json")
    if not os.path.exists(cfg_path):
        cfg_path = "config.json"
    base_cfg = load_config(cfg_path, video_size=(W, H))
    return truth, raw_tracks, base_cfg, fps


def run_clip_with_factor(raw_tracks, base_cfg, fps, factor):
    cfg = dict(base_cfg)
    cfg["max_lat_factor"] = factor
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


def run_loocv():
    print("=" * 88)
    print("LEAVE-ONE-CLIP-OUT CROSS-VALIDATION (4 FOLDS)")
    print("=" * 88)
    print(f"{'Fold / Held-Out Clip':<22} | {'Chosen':>6} | {'True':>4} | {'Pred':>4} | {'TP':>4} | {'FP':>4} | {'FN':>4} | {'Prec':>6} | {'Recall':>6} | {'F1':>6} | {'LblAcc':>6}")
    print("-" * 88)

    data = {c: load_clip_data(c) for c in CLIPS}

    cv_tp, cv_fp, cv_fn, cv_lbl_ok, cv_true, cv_pred = 0, 0, 0, 0, 0, 0

    for held_out in CLIPS:
        train_clips = [c for c in CLIPS if c != held_out]

        # 1. Hyperparameter tuning on train_clips ONLY
        best_factor, best_train_f1 = CANDIDATE_FACTORS[0], -1.0
        for f in CANDIDATE_FACTORS:
            tot_tp, tot_fp, tot_fn = 0, 0, 0
            for tc in train_clips:
                truth, raw_tracks, base_cfg, fps = data[tc]
                preds = run_clip_with_factor(raw_tracks, base_cfg, fps, f)
                m = compute_metrics(truth, preds, tol=2.0)
                tot_tp += m["tp"]
                tot_fp += m["fp"]
                tot_fn += m["fn"]
            p = tot_tp / (tot_tp + tot_fp) if (tot_tp + tot_fp) else 0.0
            r = tot_tp / (tot_tp + tot_fn) if (tot_tp + tot_fn) else 0.0
            f1 = 2 * p * r / (p + r) if (p + r) else 0.0
            if f1 > best_train_f1 and p >= 0.75:
                best_train_f1 = f1
                best_factor = f

        # 2. Evaluate ONLY on held-out test clip with best_factor selected strictly from training clips
        truth, raw_tracks, base_cfg, fps = data[held_out]
        test_preds = run_clip_with_factor(raw_tracks, base_cfg, fps, best_factor)
        m = compute_metrics(truth, test_preds, tol=2.0)

        cv_tp += m["tp"]
        cv_fp += m["fp"]
        cv_fn += m["fn"]
        cv_true += m["truth_count"]
        cv_pred += m["pred_count"]
        cv_lbl_ok += m["label_correct"]

        lbl_acc = m["label_acc"]
        print(f"Fold ({held_out:<14}) | {best_factor:6.1f} | {m['truth_count']:4d} | {m['pred_count']:4d} | {m['tp']:4d} | {m['fp']:4d} | {m['fn']:4d} | {m['precision']:6.1%} | {m['recall']:6.1%} | {m['f1']:6.1%} | {lbl_acc:6.1%}")

    print("-" * 88)
    overall_p = cv_tp / (cv_tp + cv_fp) if (cv_tp + cv_fp) else 0.0
    overall_r = cv_tp / (cv_tp + cv_fn) if (cv_tp + cv_fn) else 0.0
    overall_f1 = 2 * overall_p * overall_r / (overall_p + overall_r) if (overall_p + overall_r) else 0.0
    overall_lbl = cv_lbl_ok / cv_tp if cv_tp else 0.0

    print(f"{'CROSS-VALIDATED TOTAL':<22} | {'-':>6} | {cv_true:4d} | {cv_pred:4d} | {cv_tp:4d} | {cv_fp:4d} | {cv_fn:4d} | {overall_p:6.1%} | {overall_r:6.1%} | {overall_f1:6.1%} | {overall_lbl:6.1%}")
    print("=" * 88)


if __name__ == "__main__":
    run_loocv()
