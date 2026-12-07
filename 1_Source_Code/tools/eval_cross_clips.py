"""tools/eval_cross_clips.py - Evaluate scale-invariant detector across all clips.
"""
import glob
import json
import os
import sys
from itertools import permutations
import numpy as np

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
from evaluate import compute_metrics, load_ground_truth
from rules import load_config, preprocess_tracks

def get_clip_axes(clip_name, tracks):
    if clip_name == 'superb':
        # Dual carriageway
        f_north = np.array([180.0 - 25.0, 70.0 - 190.0]); f_north /= np.linalg.norm(f_north)
        r_north = np.array([-f_north[1], f_north[0]])
        f_south = np.array([450.0 - 320.0, 340.0 - 110.0]); f_south /= np.linalg.norm(f_south)
        r_south = np.array([-f_south[1], f_south[0]])
        return [(f_north, r_north, 'NORTHBOUND', [0, 220]),
                (f_south, r_south, 'SOUTHBOUND', [200, 640])]
    elif clip_name == 'good':
        fwd = np.array([0.0, -1.0])
        return [(fwd, np.array([1.0, 0.0]), 'MAIN_FLYOVER', [0, 1850])]
    elif clip_name == 'goodboy':
        fwd = np.array([0.90, 0.44]); fwd /= np.linalg.norm(fwd)
        return [(fwd, np.array([-fwd[1], fwd[0]]), 'URBAN_ROAD', None)]
    elif clip_name == 'traffic':
        fwd = np.array([-0.76, -0.64]); fwd /= np.linalg.norm(fwd)
        return [(fwd, np.array([-fwd[1], fwd[0]]), 'HIGHWAY', None)]

def run_clip(clip_name):
    truth = load_ground_truth(f'data/labels/{clip_name}.json')
    raw_tracks = json.load(open(f'data/tracks/{clip_name}.json'))
    fps = 25.0 if clip_name in ['superb', 'traffic'] else 30.0
    
    # Clip config
    cfg = load_config("config.json")
    tracks = preprocess_tracks(raw_tracks, cfg)
    
    axes_list = get_clip_axes(clip_name, tracks)
    
    events = []
    for f_vec, r_vec, dir_lbl, x_rng in axes_list:
        T = {}
        for tid, pts in tracks.items():
            if len(pts) < 12: continue
            raw_xy = np.array([((p['box'][0]+p['box'][2])/2, p['box'][3]) for p in pts], float)
            
            # Filter stationary / parked vehicles (must move at least 25 px)
            total_motion = np.hypot(raw_xy[-1, 0] - raw_xy[0, 0], raw_xy[-1, 1] - raw_xy[0, 1])
            if total_motion < 25.0:
                continue
                
            mean_x = float(np.mean(raw_xy[:, 0]))
            if x_rng is not None and not (x_rng[0] <= mean_x <= x_rng[1]):
                continue
            fwd = raw_xy @ f_vec
            lat = raw_xy @ r_vec
            if fwd[-1] - fwd[0] <= 5: continue
            boxes = np.array([p['box'] for p in pts], float)
            T[tid] = {
                'frames': np.array([p['f'] for p in pts]),
                'fwd': fwd, 'lat': lat,
                'w': boxes[:, 2] - boxes[:, 0],
                'h': boxes[:, 3] - boxes[:, 1],
                'cls': pts[0]['cls']
            }
            
        for ida, idb in permutations(T.keys(), 2):
            A, B = T[ida], T[idb]
            common = np.intersect1d(A['frames'], B['frames'])
            if len(common) < 10: continue
            ia = np.searchsorted(A['frames'], common)
            ib = np.searchsorted(B['frames'], common)
            d = B['fwd'][ib] - A['fwd'][ia]
            l = B['lat'][ib] - A['lat'][ia]
            
            w_veh = float(np.mean(0.5 * (A['w'][ia] + B['w'][ib])))
            h_veh = float(np.mean(0.5 * (A['h'][ia] + B['h'][ib])))
            
            # Progression
            w_prog = min(4, len(d))
            d_start = np.mean(d[:w_prog])
            d_end = np.mean(d[-w_prog:])
            net = d_end - d_start
            
            if not (d_start <= 5.0 and d_end >= 15.0 and net >= 20.0):
                continue
                
            behind = np.where(d <= 0)[0]
            ahead = np.where(d > 0)[0]
            if len(behind) == 0 or len(ahead) == 0: continue
            k = int(behind[-1])
            
            lo, hi = max(0, k - 10), min(len(d), k + 11)
            side = float(np.mean(l[lo:hi]))
            
            # Adjacent lane gating: 0.5 to 2.4 vehicle widths
            side_min = max(15.0, 0.45 * w_veh)
            max_lat = max(60.0, 2.4 * w_veh)
            if not (side_min <= abs(side) <= max_lat):
                continue
                
            # Cut-in check
            dk, lk = d[k:], l[k:]
            cutin_gap = max(40.0, 1.2 * h_veh)
            cutin_lat = max(15.0, 0.5 * w_veh)
            is_cutin = bool(np.any((dk >= 0) & (dk < cutin_gap) & (np.abs(lk) < cutin_lat)))
            
            is_wrong_side = (side < -side_min)
            
            viols = []
            if is_cutin: viols.append('UNSAFE_CUT_IN')
            if is_wrong_side: viols.append('WRONG_SIDE_OVERTAKE')
                
            status = 'violation' if viols else 'legal'
            
            events.append({
                'frame': int(common[k]),
                'time_s': round(common[k] / fps, 2),
                'overtaker': idb,
                'overtaken': ida,
                'side': 'RIGHT' if side > 0 else 'LEFT',
                'type': status,
                'violations': viols
            })
            
    events.sort(key=lambda e: e['frame'])
    m = compute_metrics(truth, events, tol=2.0)
    return m

def main():
    print('=' * 78)
    print(f"{'Clip':<16} | {'True':>5} | {'Pred':>5} | {'TP':>4} | {'FP':>4} | {'FN':>4} | {'Prec':>6} | {'Recall':>6} | {'F1':>6} | {'LblAcc':>6}")
    print('-' * 78)

    tot_true, tot_pred, tot_tp, tot_fp, tot_fn, tot_lbl_ok = 0, 0, 0, 0, 0, 0
    for clip in ['superb', 'good', 'goodboy', 'traffic']:
        m = run_clip(clip)
        tot_true += m['truth_count']
        tot_pred += m['pred_count']
        tot_tp += m['tp']
        tot_fp += m['fp']
        tot_fn += m['fn']
        tot_lbl_ok += m['label_correct']
        row = f"{clip:<16} | {m['truth_count']:5d} | {m['pred_count']:5d} | {m['tp']:4d} | {m['fp']:4d} | {m['fn']:4d} | {m['precision']:6.1%} | {m['recall']:6.1%} | {m['f1']:6.1%} | {m['label_acc']:6.1%}"
        print(row)

    print('-' * 78)
    overall_prec = tot_tp / (tot_tp + tot_fp) if (tot_tp + tot_fp) > 0 else 0.0
    overall_rec = tot_tp / (tot_tp + tot_fn) if (tot_tp + tot_fn) > 0 else 0.0
    overall_f1 = 2 * overall_prec * overall_rec / (overall_prec + overall_rec) if (overall_prec + overall_rec) > 0 else 0.0
    overall_lbl = tot_lbl_ok / tot_tp if tot_tp > 0 else 0.0

    summary_row = f"{'OVERALL':<16} | {tot_true:5d} | {tot_pred:5d} | {tot_tp:4d} | {tot_fp:4d} | {tot_fn:4d} | {overall_prec:6.1%} | {overall_rec:6.1%} | {overall_f1:6.1%} | {overall_lbl:6.1%}"
    print(summary_row)
    print('=' * 78)

if __name__ == '__main__':
    main()
