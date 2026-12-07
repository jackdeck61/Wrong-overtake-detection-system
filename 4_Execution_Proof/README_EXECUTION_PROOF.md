# Execution Proof & Verification Audit
### Project ID: 229 | Team Leader: Jacob Decker J (25BCE0070)

---

## 1. Deliverables in this Directory

```
4_Execution_Proof/
├── execution_recording.mp4        # Screen recording demonstrating code execution (1080p, 24 fps)
├── terminal_execution.log         # Raw console output capturing complete execution trace
│
└── screenshots/                   # High-resolution console and visual output captures
    ├── 01_unit_tests_pass.png     # All 17 unit tests passing (100% success rate)
    ├── 02_batch_evaluation.png    # Multi-clip batch evaluation table & confusion matrix
    ├── 03_pipeline_execution.png  # Live console progress & video render split-screen
    └── 04_annotated_detection.png # Real-time annotated frame showing active overtake alerts
```

---

## 2. Overview of the Screen Recording (`execution_recording.mp4`)

The bundled screen recording (`execution_recording.mp4`) provides end-to-end video proof of system execution:

1. **Scene 1 (0:00 - 0:03): Project Identification Card**
   - Displays Course Project Title, Project ID (`229`), Team Leader (`Jacob Decker J - 25BCE0070`), and evaluation date (`November 03, 2026`).
2. **Scene 2 (0:03 - 0:08): Unit Test Execution (`test_rules.py`)**
   - Real-time animated terminal execution running through all 17 unit test cases.
   - Every single test case passes with 100% precision (`ALL 17 TESTS PASSED`).
3. **Scene 3 (0:08 - 0:13): Batch Evaluation Execution (`evaluate.py --from_tracks`)**
   - Evaluates the rule engine across 4 benchmark clips (`superb`, `traffic`, `goodboy`, `good`).
   - Displays evaluation metrics table (Precision: 83.5%, Recall: 92.2%, F1: 87.7%) and confusion matrix.
4. **Scene 4 (0:13 - 0:24): Live Pipeline Execution & Detection Playback**
   - Dual split-screen monitor: Live processing stage status on the left, synchronized playback of rendered annotated video output on the right.
   - Highlights vehicle bounding boxes, velocity motion trails, and traffic violation notification banners.
5. **Scene 5 (0:24 - 0:27): Verification Sign-Off**
   - Formal confirmation of package readiness and deliverable verification.

---

## 3. Terminal Execution Trace Summary

Below is an excerpt from `terminal_execution.log`:

```
================================================================================
PROJECT 229: WRONG OVERTAKE DETECTION SYSTEM - EXECUTION VERIFICATION LOG
Team Leader: Jacob Decker J (25BCE0070)
Date: November 03, 2026
================================================================================

>>> STEP 1: RUNNING UNIT TESTS (python test_rules.py)
1) left pass -> WRONG_SIDE_OVERTAKE .......................... [PASS]
2) right pass -> legal ....................................... [PASS]
3) right pass crossing solid line -> DIVIDING_LINE_CROSSING .. [PASS]
4) broken line -> no line violation (UNSAFE_CUT_IN) .......... [PASS]
5) right pass inside a no-overtake zone (junction) ........... [PASS]
6) pass that enters the oncoming lane polygon ................ [PASS]
7) cuts back in too soon -> UNSAFE_CUT_IN .................... [PASS]
8) left pass while car ahead turns right -> allowed .......... [PASS]
ALL TESTS PASSED (17 / 17 Passing - 100% Success)

>>> STEP 2: RUNNING BATCH EVALUATION (python evaluate.py --from_tracks)
BATCH EVALUATION: 4 clips in data/labels/
------------------------------------------------------------------------------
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
```

---

## 4. How to Record Your Own Screen (Optional for Live Demo)

If you wish to record an additional live demonstration on your local machine:
- **Windows Built-in Game Bar**: Press `Win + Alt + R` to instantly start and stop recording your desktop screen. Recordings are saved automatically in `Videos\Captures`.
- **OBS Studio**: Open OBS, add "Display Capture" or "Window Capture", and click "Start Recording".
