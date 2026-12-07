# User Guide: Wrong Overtaking & Traffic Violation Detection System
### Project ID: 229 | Team Leader: Jacob Decker J (25BCE0070)

---

## 1. System Requirements & Prerequisites

### Minimum System Specifications
- **Operating System**: Windows 10/11 (64-bit), Ubuntu 20.04/22.04 LTS, or macOS 12+
- **Processor**: Intel Core i5 / AMD Ryzen 5 (4 cores or more)
- **RAM**: 8 GB minimum (16 GB recommended for 4K video rendering)
- **Python Version**: Python 3.9, 3.10, 3.11, or 3.12 (Python 3.10 / 3.11 recommended)
- **GPU (Optional)**: NVIDIA GPU with CUDA 11.8+ for accelerated YOLOv8 inference (CPU inference is fully supported out-of-the-box).

---

## 2. Environment Setup & Installation

### Step 2.1: Open Terminal / PowerShell
Open your terminal application (PowerShell or Command Prompt on Windows, Bash on Linux/macOS) and navigate into the `1_Source_Code` directory:
```bash
cd "229_Jacob Decker J/1_Source_Code"
```

### Step 2.2: Create and Activate Virtual Environment
It is strongly recommended to use a clean Python virtual environment:

**On Windows:**
```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
```
*(If PowerShell restricts script execution, run: `Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass`)*

**On Linux / macOS:**
```bash
python3 -m venv venv
source venv/bin/activate
```

### Step 2.3: Install Required Dependencies
Install the required packages using the bundled `requirements.txt`:
```bash
pip install -r requirements.txt
```

The installed core dependencies include:
- `ultralytics` ($\ge 8.0.0$): YOLOv8 object detection and ByteTrack tracking runtime.
- `opencv-python` ($\ge 4.8.0$): Video frame decoding, geometric overlays, and evidence clip writing.
- `numpy` ($\ge 1.23.0$): Vectorized spatial math, trajectory clustering, and coordinate transformations.
- `shapely` ($\ge 2.0.0$): Road polygons, solid dividing lines, and intersection tests.
- `streamlit` ($\ge 1.25.0$): Interactive web application frontend.
- `pandas` ($\ge 1.5.0$): Tabular evaluation and metrics computation.

---

## 3. Step-by-Step Execution & Verification Guide

### Test 1: Run the Complete Unit Test Suite (17/17 Tests)
To verify that all traffic rules, boundary geometry checks, coordinate transformations, and ID-stitchers function with 100% precision:
```bash
python test_rules.py
```
**Expected Output:**
```
1) left pass -> WRONG_SIDE_OVERTAKE
2) right pass -> legal
3) right pass crossing solid line -> DIVIDING_LINE_CROSSING
4) broken line -> no line violation (UNSAFE_CUT_IN)
5) right pass inside a no-overtake zone (junction)
6) pass that enters oncoming lane polygon -> WRONG_SIDE_OF_ROAD
7) cut back before safe gap -> UNSAFE_CUT_IN
8) left pass while car ahead turns right -> allowed
...
ALL 17 TESTS PASSED
```

---

### Test 2: Run Fast Batch Evaluation on Cached Tracks
Evaluate the algorithm against human-annotated ground-truth labels across all 4 benchmark video scenes:
```bash
python evaluate.py --from_tracks
```
**Expected Output:**
```
==============================================================================
BATCH EVALUATION: 4 clips in data/labels/
==============================================================================
Clip             |  True |  Pred |   TP |   FP |   FN |   Prec | Recall |     F1 | LblAcc
------------------------------------------------------------------------------
good             |     6 |     4 |    4 |    0 |    2 | 100.0% |  66.7% |  80.0% | 100.0%
goodboy          |    29 |    34 |   28 |    6 |    1 |  82.4% |  96.6% |  88.9% |  78.6%
superb           |    25 |    31 |   24 |    7 |    1 |  77.4% |  96.0% |  85.7% |  95.8%
traffic          |    17 |    16 |   15 |    1 |    2 |  93.8% |  88.2% |  90.9% |  86.7%
------------------------------------------------------------------------------
OVERALL          |    77 |    85 |   71 |   14 |    6 |  83.5% |  92.2% |  87.7% |  87.3%

Confusion Matrix (Status):
                 Pred LEGAL  Pred VIOLATION
  True LEGAL             46               8
  True VIOLATION          1              16
==============================================================================
```

---

### Test 3: Run Full End-to-End Pipeline on Raw Video
Run vehicle detection (YOLOv8), multi-object tracking (ByteTrack), trajectory auto-flow clustering, overtake classification, evidence rendering, and HTML report generation:
```bash
python main.py ../2_Dataset_Samples/clips/superb.mp4 --config config.json
```
**Options and Flags:**
- `--reuse`: Reuses precomputed `output/tracks.json` to skip YOLO detection and run instantaneous rule evaluation.
- `--no_clips`: Disables cutting individual short video clips for each overtake event (speeds up execution).
- `--bike_mode`: Activates adaptive thresholds for high-density motorcycle and two-wheeler traffic.
- `--min_conf 0.5`: Hides low-confidence overtake events ($< 50\%$).
- `--out <dir>`: Sets custom output folder (defaults to `output/`).

**Generated Deliverables:**
Upon completion, the following files are produced in `output/`:
1. `output/annotated.mp4`: Fully rendered video with bounding boxes, velocity trails, and color-coded status banners.
2. `output/violations.csv`: Comprehensive tabular log of every overtaking event with exact timestamps, vehicle classes, IDs, legal descriptions, and statutory references.
3. `output/report.html`: Standalone interactive HTML report with embedded event cards, stats, and snapshots.
4. `output/evidence/`: Individual video clips (`clip_*_VIOLATION.mp4`) and high-resolution JPEG snapshots of every detected event.

---

### Test 4: Launch Interactive Streamlit Web App
To use the browser-based dashboard for drag-and-drop video analysis:
```bash
streamlit run app.py
```
1. Open your web browser at `http://localhost:8501`.
2. Upload any CCTV footage (e.g. `../2_Dataset_Samples/clips/traffic.mp4`).
3. Click **"Analyse video"**.
4. View real-time video playback, interactive data tables, violation summaries, and downloadable CSV logs.

---

### Test 5: Run Leave-One-Clip-Out Cross-Validation (LOOCV)
To reproduce the rigorous generalization benchmark where hyperparameters are tuned strictly on training scenes and evaluated strictly on unseen held-out clips:
```bash
python tools/leave_one_out_cv.py
```
**LOOCV Held-Out Performance:**
- Precision: **81.4%**
- Recall: **90.9%**
- F1 Score: **85.9%**
- Label Accuracy: **92.9%**

---

## 4. Visual Classification Scheme & Legend

The rendered output video (`annotated.mp4`) uses a strict color-coded taxonomy to facilitate real-time traffic monitoring:

| Visual Color | Bounding Box & Banner | Meaning |
| :--- | :--- | :--- |
| **RED** | `[RED Bounding Box]` | **Traffic Violation**: Wrong side overtake, solid line crossing, or unsafe cut-in. |
| **ORANGE** | `[ORANGE Bounding Box]` | **Legal Overtake**: Successfully passed to the right within permissible lane limits. |
| **BLUE** | `[BLUE Bounding Box]` | **Vehicle Being Overtaken**: Preceding vehicle in the active passing pair. |
| **GREEN** | `[GREEN Bounding Box]` | **Normal Traffic**: Vehicles proceeding in lawful flow without active passing interactions. |

---

## 5. Troubleshooting & FAQs

### Q1: `ModuleNotFoundError: No module named 'ultralytics'` or other package?
**Solution**: Ensure your virtual environment is activated, then run:
```bash
pip install -r requirements.txt
```

### Q2: OpenCV Video playback issue on older browsers?
**Solution**: The pipeline uses standard OpenCV `mp4v` codec. For direct playback in browsers that lack native MPEG-4 Part 2 decoders, open the video in VLC Media Player or use Windows Media Player. If `ffmpeg` is installed on your machine, `app.py` automatically transcodes clips to H.264 (`yuv420p`).

### Q3: How to test on a custom video?
**Solution**:
1. Place your video in `1_Source_Code/my_video.mp4`.
2. Run:
```bash
python main.py my_video.mp4 --config config.json
```
The automated trajectory auto-flow algorithm will automatically determine the dominant road directions and classify overtakes without requiring manual road calibrations.

---

*Document Author: Jacob Decker J (Project ID: 229) | November 03, 2026*
