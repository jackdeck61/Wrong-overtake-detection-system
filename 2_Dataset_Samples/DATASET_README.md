# Dataset Samples & Annotation Guide
### Project ID: 229 | Team Leader: Jacob Decker J (25BCE0070)

---

## 1. Benchmark Clips Overview

The dataset includes 4 representative real-world traffic scenes captured across varied camera perspectives, resolutions, and traffic compositions in Indian left-hand driving environments:

| Clip Name | Resolution | Framerate | Duration | Frame Count | Primary Traffic Characteristics |
| :--- | :---: | :---: | :---: | :---: | :--- |
| **`superb.mp4`** | 640 x 360 | 25.0 fps | 61.5 s | 1538 frames | Multi-lane highway, mixed car/bus traffic, aggressive overtakes & cut-ins. |
| **`traffic.mp4`** | 640 x 360 | 25.0 fps | 35.6 s | 891 frames | Moderate urban traffic, regular lane passing, straight overhead view. |
| **`goodboy.mp4`** | 640 x 360 | 25.0 fps | 47.7 s | 1192 frames | High-density urban arterial, dense vehicle clusters, heavy occlusions. |
| **`good.mp4`** | 2160 x 3840 (4K) | 30.0 fps | 10.7 s | 320 frames | High-resolution elevated pedestrian bridge view, extreme vertical perspective. |

---

## 2. Directory Structure

```
2_Dataset_Samples/
├── clips/          # Raw video files (.mp4)
│   ├── superb.mp4
│   ├── traffic.mp4
│   ├── goodboy.mp4
│   └── good.mp4
│
├── tracks/         # Cached ByteTrack trajectories (.json)
│   ├── superb.json
│   ├── traffic.json
│   ├── goodboy.json
│   └── good.json
│
├── labels/         # Ground-truth annotations (.json)
│   ├── superb.json
│   ├── traffic.json
│   ├── goodboy.json
│   └── good.json
│
└── configs/        # Clip-specific road geometries (.json)
    ├── superb.json
    ├── traffic.json
    ├── goodboy.json
    └── good.json
```

---

## 3. Data Schema Specifications

### A. Trajectory Tracks Schema (`tracks/*.json`)
Tracks are saved as a dictionary where keys are string vehicle IDs:
```json
{
  "475": [
    {
      "f": 450,
      "t": 18.0,
      "box": [310.2, 185.4, 380.6, 245.1],
      "cls": "car",
      "conf": 0.88
    }
  ],
  "__meta__": {
    "video": "superb.mp4",
    "fps": 25.0,
    "width": 640,
    "height": 360,
    "total_frames": 1538
  }
}
```

### B. Ground-Truth Labels Schema (`labels/*.json`)
Event labels record human-verified passing interactions:
```json
[
  {
    "time_s": 19.04,
    "frame": 476,
    "overtaker": "475",
    "overtaken": "474",
    "side": "RIGHT",
    "status": "VIOLATION",
    "violations": ["UNSAFE_CUT_IN"],
    "description": "Car #475 cut sharply across front bumper of Car #474"
  }
]
```

### C. Clip Configurations Schema (`configs/*.json`)
Stores calibrated directional headings, center lines, and no-overtake zones:
```json
{
  "calibration_size": [640, 360],
  "drive_side": "left",
  "auto_direction": true,
  "line_type": "broken",
  "two_way": true,
  "params": {
    "min_track_time_s": 0.5,
    "safe_gap": 50,
    "margin": 10
  }
}
```
