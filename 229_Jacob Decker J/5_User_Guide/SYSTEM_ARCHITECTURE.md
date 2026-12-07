# System Architecture & Technical Specifications
### Project ID: 229 | Team Leader: Jacob Decker J (25BCE0070)

---

## 1. High-Level Architectural Pipeline

```
Raw CCTV Video / Camera Feed (360p - 4K)
               │
               ▼
┌─────────────────────────────────────────────────────────┐
│ 1. Perception Layer (YOLOv8 + ByteTrack)                │
│    - Class-specific confidence thresholds               │
│    - Vehicle bbox coordinates: [x1, y1, x2, y2]         │
│    - Timestamped track interpolation & trajectory logging│
└──────────────────────────────┬──────────────────────────┘
                               │
                               ▼
┌─────────────────────────────────────────────────────────┐
│ 2. Unsupervised Road Auto-Flow Discovery                │
│    - Circular histogram of vehicle displacement vectors │
│    - Dominant road heading discovery: v_flow = (dx, dy) │
│    - Separation of oncoming & same-direction flows      │
└──────────────────────────────┬──────────────────────────┘
                               │
                               ▼
┌─────────────────────────────────────────────────────────┐
│ 3. Trajectory Preprocessing & Stitching                 │
│    - Tracker ID switch resolution (stitch_tracks)       │
│    - Stationary & parked car filtering (disp < 15 px)   │
│    - Trajectory smoothing & gap imputation              │
└──────────────────────────────┬──────────────────────────┘
                               │
                               ▼
┌─────────────────────────────────────────────────────────┐
│ 4. Scale-Invariant Geometric Rule Engine                │
│    - Coordinate projection along flow vector v_flow     │
│    - Dimension normalization by vehicle bbox (W_veh, H) │
│    - Passing progression check (forward delta >= 0.35H) │
│    - Lateral offset classification: LEFT vs RIGHT       │
└──────────────────────────────┬──────────────────────────┘
                               │
                               ▼
┌─────────────────────────────────────────────────────────┐
│ 5. Traffic Law Violation Classifier                     │
│    - Left pass check -> WRONG_SIDE_OVERTAKE (Reg. 4)    │
│    - Center line intersection -> DIVIDING_LINE_CROSSING │
│    - Safe gap verification -> UNSAFE_CUT_IN             │
│    - Zone containment -> OVERTAKE_IN_NO_OVERTAKE_ZONE   │
└──────────────────────────────┬──────────────────────────┘
                               │
                               ▼
┌─────────────────────────────────────────────────────────┐
│ 6. Evidence Rendering & Audit Reporting                 │
│    - Annotated MP4 video with color-coded banners       │
│    - Structured CSV event log with legal references     │
│    - Interactive standalone HTML report with visuals    │
└─────────────────────────────────────────────────────────┘
```

---

## 2. Key Algorithmic Innovations

### A. Unsupervised Trajectory Auto-Flow Estimation (`rules.py`)
Traditional overtake detection systems rely on static line calibrations or hardcoded direction vectors in configuration files. This fails when camera perspectives change.

Our system calculates displacement vectors $\Delta \mathbf{p}_i = \mathbf{p}_{i, t_2} - \mathbf{p}_{i, t_1}$ for all moving tracks ($|\Delta \mathbf{p}_i| \ge 25$ px). It maps angles $\theta_i = \text{atan2}(\Delta y, \Delta x)$ onto a 36-bin circular histogram:
$$H_k = \sum_{i} |\Delta \mathbf{p}_i| \cdot \mathbb{I}(\theta_i \in \text{bin}_k)$$
The 1 or 2 primary peaks determine the forward and oncoming road flow vectors $\mathbf{v}_{\text{flow}}$ automatically.

### B. Scale-Invariant Spatial Thresholding
To support diverse video resolutions (from 360p `superb.mp4` to 4K `good.mp4`), all spatial thresholds are normalized by local vehicle dimensions ($W_{\text{veh}}, H_{\text{veh}}$):
- **Adjacent Lane Separation**:
  $$0.45 \cdot W_{\text{veh}} \le |d_{\text{lateral}}| \le 2.40 \cdot W_{\text{veh}}$$
- **Safe Longitudinal Cut-in Clearance**:
  $$d_{\text{longitudinal}} < 1.20 \cdot H_{\text{veh}} \quad \text{with} \quad |d_{\text{lateral}}| < 0.50 \cdot W_{\text{veh}}$$
- **Passing Progression**:
  $$\Delta d_{\text{forward}} \ge 0.35 \cdot H_{\text{veh}}$$

### C. Overlap-Safe Deduplication & Stitching
- Tracker ID switches occur frequently during vehicle occlusions. The `stitch_tracks()` module computes Euclidean distance, velocity coherence, and bounding box IoU across track endpoints separated by $\Delta t \le 0.5$ s to recombine broken fragments.
- Deduplication thresholds were calibrated to `iou_thresh = 0.55` and `iom_thresh = 0.65`, eliminating tracker artifacts without mistakenly deleting legitimate overtaking vehicles.

---

## 3. Statutory Legal References (India)

| Violation Code | Law Reference | Legal Rule Description |
| :--- | :--- | :--- |
| `WRONG_SIDE_OVERTAKE` | Rules of the Road Regs 1989, Reg. 4 (Exceptions: Reg. 5) | Vehicles in India must pass on the right of preceding traffic. Passing on the left is illegal unless the vehicle ahead signals a right turn. |
| `DIVIDING_LINE_CROSSING` | Reg. 17(2), IRC:35, MV Act s.119 | Crossing or straddling continuous solid yellow/white longitudinal road markings while overtaking. |
| `OVERTAKE_IN_NO_OVERTAKE_ZONE`| Reg. 6 | Executing an overtaking maneuver within designated critical zones (junctions, pedestrian crossings, bridges, sharp curves). |
| `WRONG_SIDE_OF_ROAD` | Motor Vehicles Act 1988, s.184 | Entering the oncoming carriageway polygon, constituting dangerous driving. |
| `UNSAFE_CUT_IN` | Reg. 6/7, MV Act s.184 | Re-entering the travel lane ahead of the overtaken vehicle before gaining safe longitudinal clearance. |
