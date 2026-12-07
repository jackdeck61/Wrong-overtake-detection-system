# Source Code Directory Guide
### Project ID: 229 | Team Leader: Jacob Decker J (25BCE0070)

---

## 1. Directory Structure

```
1_Source_Code/
├── main.py              # Primary CLI pipeline: detection, tracking, rules, video render, reports
├── rules.py             # Core rule engine, trajectory auto-flow, spatial geometry & checks
├── evaluate.py          # Batch evaluation & quantitative metrics suite (precision, recall, F1)
├── report.py            # Standalone interactive HTML report generator
├── benchmark.py         # Multi-clip benchmark runner
├── app.py               # Streamlit interactive web application
├── calibrate.py         # Interactive GUI tool for road homography & line calibration
├── add_ground.py        # Perspective-to-Bird's-Eye-View transformation utility
├── test_rules.py        # Comprehensive test suite covering all 17 rule conditions (100% pass)
├── config.json          # System configuration file (spatial factors & thresholds)
├── requirements.txt     # Python package requirements
├── yolov8n.pt           # Pre-trained YOLOv8 vehicle detection weights
│
├── docs/                # Supplementary engineering documentation
│   ├── error_analysis.md # Detailed breakdown of false positives & edge cases
│   └── experiments.md   # Chronological log of optimization experiments & CV scores
│
└── tools/               # Research, evaluation & annotation utilities
    ├── alignment_check.py       # Validates coordinate systems across resolutions
    ├── cache_tracks.py          # Precomputes and caches ByteTrack vehicle trajectories
    ├── eval_cross_clips.py      # Cross-clip validation runner
    ├── generate_presentation.py # Auto-generates presentation slides & visual assets
    ├── inspect_candidates.py    # Visual inspector for candidate passing vehicle pairs
    ├── label_events.py          # Ground-truth event annotation tool
    ├── leave_one_out_cv.py      # Leave-One-Clip-Out Cross-Validation engine
    └── run_error_analysis.py    # Error taxonomy and failure mode analyzer
```

---

## 2. Core Module Breakdown

### `main.py`
The central orchestration pipeline:
- `run_tracking(video, ...)`: Decodes video frames with OpenCV, runs YOLOv8 vehicle detection (`car`, `bus`, `truck`, `motorcycle`, `bicycle`), and associates tracks across frames using ByteTrack.
- `render(video, tracks, events, ...)`: Overlays vehicle bounding boxes, past trajectory trails, active overtaking interaction indicators, and legal status banners.
- `save_clips(video, events, ...)`: Slices and exports high-resolution video snippets of detected overtaking events.
- `process(video, config_path, ...)`: Executes the full 4-stage pipeline and exports `annotated.mp4`, `violations.csv`, `report.html`, and `evidence/`.

### `rules.py`
The traffic-law intelligence engine:
- `get_dominant_directions(tracks)`: Discovers road flow vectors using circular histogram peak detection on moving vehicle trajectories.
- `stitch_tracks(tracks)`: Joins broken track fragments resulting from temporary vehicle occlusions or ID switches.
- `detect_events(tracks, cfg)`: Evaluates vehicle pairs traveling in the same flow direction, checks for longitudinal order inversion (passing), computes lateral offset (left vs right), and validates safety clearance.
- `RULES`: Dictionary mapping rule codes to statutory references in the Rules of the Road Regulations 1989 and Motor Vehicles Act 1988.

### `evaluate.py`
Evaluation harness:
- `predict_from_tracks(clip)`: Rapidly evaluates rules on cached tracking data without re-running heavy neural network inference.
- `match_events(truth, pred, tol)`: Matches predicted overtakes to human-annotated ground truth within a temporal tolerance window ($tol = 2.0$ s).
- `compute_metrics(tp, fp, fn, true_pos_labels, pred_pos_labels)`: Calculates Precision, Recall, F1 Score, and Violation Status Label Accuracy.

### `test_rules.py`
Unit test suite verifying 17 distinct scenarios:
1. Left pass $\to$ `WRONG_SIDE_OVERTAKE`
2. Right pass $\to$ `LEGAL`
3. Solid line crossing $\to$ `DIVIDING_LINE_CROSSING`
4. Broken line crossing $\to$ No line violation
5. Junction passing $\to$ `OVERTAKE_IN_NO_OVERTAKE_ZONE`
6. Oncoming carriageway entry $\to$ `WRONG_SIDE_OF_ROAD`
7. Aggressive cut-in $\to$ `UNSAFE_CUT_IN`
8. Left pass allowed when front vehicle signals right turn $\to$ Lawful exception (Reg. 5)
9. Road patch homography mapping
10. Ground-plane mode left pass detection
11. Broken track ID switch stitching
12. Trajectory gap interpolation
13. Confidence filtering
14. Bird's-eye view speed estimation
15. Two-wheeler tight-gap overtaking
16. Motorcycle adaptive confidence thresholding
17. Bidirectional two-way road flow handling

---

## 3. Configuration Parameters (`config.json`)

| Parameter | Type | Default | Description |
| :--- | :---: | :---: | :--- |
| `drive_side` | `str` | `"left"` | Traffic drive side (`"left"` for India, `"right"` for US/EU). |
| `auto_direction` | `bool` | `true` | Automatically discovers road flow vectors using circular histograms. |
| `max_lat_factor` | `float` | `2.0` | Maximum lateral distance for adjacent lane passing (multiple of vehicle width). |
| `min_track_time_s` | `float` | `0.5` | Minimum tracking duration to filter out transient false detections. |
| `min_overlap_time_s` | `float` | `0.4` | Minimum temporal co-existence window for two vehicles to be considered an interaction pair. |
| `safe_gap` | `float` | `50` | Longitudinal clearance distance in pixels (or scale-normalized units). |
| `min_confidence` | `float` | `0.0` | Minimum confidence threshold for reported events. |
