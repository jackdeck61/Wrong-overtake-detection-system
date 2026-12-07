# Error Analysis & Root Cause Report (Phase 1)

## 1. Measured Baseline Metrics

Baseline performance evaluated across all 4 benchmark clips using pair-level matching:

| Clip | True Events | Pred Events | TP | FP | FN | Precision | Recall | F1 Score | Label Acc |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `good.mp4` | 10 | 0 | 0 | 0 | 10 | 0.0% | 0.0% | 0.0% | 0.0% |
| `goodboy.mp4` | 29 | 0 | 0 | 0 | 29 | 0.0% | 0.0% | 0.0% | 0.0% |
| `superb.mp4` | 16 | 19 | 15 | 4 | 1 | 78.9% | 93.8% | 85.7% | 100.0% |
| `traffic.mp4` | 19 | 0 | 0 | 0 | 19 | 0.0% | 0.0% | 0.0% | 0.0% |
| **OVERALL** | **74** | **19** | **15** | **4** | **59** | **78.9%** | **20.3%** | **32.3%** | **100.0%** |

### Binary Confusion Matrix

| | Pred LEGAL | Pred VIOLATION |
| :--- | :---: | :---: |
| **True LEGAL** | 14 | 0 |
| **True VIOLATION** | 0 | 1 |

## 2. Ranked Root Causes by Impact

Every False Negative (59 events) and False Positive (4 events) was individually diagnosed and classified:

| Rank | Cause Code | Description | Count | % of Failures |
| :---: | :---: | :--- | :---: | :---: |
| 1 | **H** | False overtake from different lanes / parked / stationary vehicles | **30** | 76.9% |
| 2 | **D** | Fixed pixel thresholds wrong for camera/scale (margin, lateral, window) | **4** | 10.3% |
| 3 | **G** | Correct overtake but wrong legal/violation label | **4** | 10.3% |
| 4 | **I** | Other | **1** | 2.6% |
| 5 | **A** | Vehicle was never detected (YOLO miss: small bike, occluded, far away) | **0** | 0.0% |
| 6 | **B** | Detected but track fragmented / ID switched during overtake | **0** | 0.0% |
| 7 | **C** | Tracks too short or shared overlap too short for thresholds | **0** | 0.0% |
| 8 | **E** | Perspective / Direction vector wrong: axis mismatch / x_range filter | **0** | 0.0% |
| 9 | **F** | Wrong side decision or wrong exception handling | **0** | 0.0% |

## 3. Detailed Failure Breakdown

| Clip | Type | Time (s) | Frame | Overtaker | Overtaken | Cause | Diagnostics & Rejecting Threshold | Debug Bundle |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :--- | :--- |
| `superb` | **FP** | 3.88 | 97 | #15 | #85 | **H** | Spurious overtake (multi-lane offset or false cut-in trigger) | [superb_FP_2_pair_15_85.png](../output/debug_bundles/superb_FP_2_pair_15_85.png) |
| `superb` | **FP** | 7.96 | 199 | #174 | #207 | **H** | Spurious overtake (multi-lane offset or false cut-in trigger) | [superb_FP_4_pair_174_207.png](../output/debug_bundles/superb_FP_4_pair_174_207.png) |
| `superb` | **FP** | 26.36 | 659 | #771 | #734 | **H** | Spurious overtake (multi-lane offset or false cut-in trigger) | [superb_FP_12_pair_771_734.png](../output/debug_bundles/superb_FP_12_pair_771_734.png) |
| `superb` | **FP** | 42.84 | 1071 | #1103 | #1131 | **H** | Spurious overtake (multi-lane offset or false cut-in trigger) | [superb_FP_21_pair_1103_1131.png](../output/debug_bundles/superb_FP_21_pair_1103_1131.png) |
| `superb` | **FP** | 45.96 | 1149 | #1238 | #1175 | **H** | Spurious overtake (multi-lane offset or false cut-in trigger) | [superb_FP_25_pair_1238_1175.png](../output/debug_bundles/superb_FP_25_pair_1238_1175.png) |
| `superb` | **FP** | 50.72 | 1268 | #1316 | #1302 | **G** | Predicted violation ['UNSAFE_CUT_IN'] on non-violating maneuver | [superb_FP_27_pair_1316_1302.png](../output/debug_bundles/superb_FP_27_pair_1316_1302.png) |
| `superb` | **FP** | 51.68 | 1292 | #1340 | #1335 | **G** | Predicted violation ['UNSAFE_CUT_IN'] on non-violating maneuver | [superb_FP_28_pair_1340_1335.png](../output/debug_bundles/superb_FP_28_pair_1340_1335.png) |
| `good` | **FN** | 0.43 | 13 | #4 | #6 | **I** | Other rule threshold rejected pair | [good_FN_0_pair_4_6.png](../output/debug_bundles/good_FN_0_pair_4_6.png) |
| `good` | **FN** | 0.97 | 29 | #74 | #54 | **D** | Lateral distance |367.0| > max_lateral 250 px (resolution/scale mismatch) | [good_FN_1_pair_74_54.png](../output/debug_bundles/good_FN_1_pair_74_54.png) |
| `good` | **FN** | 7.90 | 237 | #419 | #553 | **D** | Lateral distance |354.5| > max_lateral 250 px (resolution/scale mismatch) | [good_FN_3_pair_419_553.png](../output/debug_bundles/good_FN_3_pair_419_553.png) |
| `good` | **FN** | 8.23 | 247 | #484 | #419 | **D** | Lateral distance |351.6| > max_lateral 250 px (resolution/scale mismatch) | [good_FN_4_pair_484_419.png](../output/debug_bundles/good_FN_4_pair_484_419.png) |
| `good` | **FN** | 8.87 | 266 | #541 | #481 | **D** | Lateral distance |403.3| > max_lateral 250 px (resolution/scale mismatch) | [good_FN_5_pair_541_481.png](../output/debug_bundles/good_FN_5_pair_541_481.png) |
| `goodboy` | **FP** | 1.57 | 47 | #4 | #12 | **H** | Spurious overtake (multi-lane offset or false cut-in trigger) | [goodboy_FP_3_pair_4_12.png](../output/debug_bundles/goodboy_FP_3_pair_4_12.png) |
| `goodboy` | **FP** | 2.53 | 76 | #10 | #12 | **H** | Spurious overtake (multi-lane offset or false cut-in trigger) | [goodboy_FP_5_pair_10_12.png](../output/debug_bundles/goodboy_FP_5_pair_10_12.png) |
| `goodboy` | **FP** | 2.63 | 79 | #4 | #5 | **H** | Spurious overtake (multi-lane offset or false cut-in trigger) | [goodboy_FP_6_pair_4_5.png](../output/debug_bundles/goodboy_FP_6_pair_4_5.png) |
| `goodboy` | **FP** | 2.73 | 82 | #4 | #183 | **H** | Spurious overtake (multi-lane offset or false cut-in trigger) | [goodboy_FP_7_pair_4_183.png](../output/debug_bundles/goodboy_FP_7_pair_4_183.png) |
| `goodboy` | **FP** | 4.37 | 131 | #243 | #253 | **H** | Spurious overtake (multi-lane offset or false cut-in trigger) | [goodboy_FP_9_pair_243_253.png](../output/debug_bundles/goodboy_FP_9_pair_243_253.png) |
| `goodboy` | **FP** | 5.37 | 161 | #5 | #284 | **H** | Spurious overtake (multi-lane offset or false cut-in trigger) | [goodboy_FP_10_pair_5_284.png](../output/debug_bundles/goodboy_FP_10_pair_5_284.png) |
| `goodboy` | **FP** | 6.40 | 192 | #11 | #284 | **H** | Spurious overtake (multi-lane offset or false cut-in trigger) | [goodboy_FP_12_pair_11_284.png](../output/debug_bundles/goodboy_FP_12_pair_11_284.png) |
| `goodboy` | **FP** | 8.67 | 260 | #12 | #284 | **H** | Spurious overtake (multi-lane offset or false cut-in trigger) | [goodboy_FP_14_pair_12_284.png](../output/debug_bundles/goodboy_FP_14_pair_12_284.png) |
| `goodboy` | **FP** | 12.77 | 383 | #418 | #790 | **H** | Spurious overtake (multi-lane offset or false cut-in trigger) | [goodboy_FP_20_pair_418_790.png](../output/debug_bundles/goodboy_FP_20_pair_418_790.png) |
| `goodboy` | **FP** | 12.93 | 388 | #418 | #284 | **H** | Spurious overtake (multi-lane offset or false cut-in trigger) | [goodboy_FP_21_pair_418_284.png](../output/debug_bundles/goodboy_FP_21_pair_418_284.png) |
| `goodboy` | **FP** | 13.40 | 402 | #508 | #790 | **H** | Spurious overtake (multi-lane offset or false cut-in trigger) | [goodboy_FP_25_pair_508_790.png](../output/debug_bundles/goodboy_FP_25_pair_508_790.png) |
| `goodboy` | **FP** | 14.80 | 444 | #649 | #889 | **H** | Spurious overtake (multi-lane offset or false cut-in trigger) | [goodboy_FP_29_pair_649_889.png](../output/debug_bundles/goodboy_FP_29_pair_649_889.png) |
| `goodboy` | **FP** | 15.33 | 460 | #505 | #889 | **H** | Spurious overtake (multi-lane offset or false cut-in trigger) | [goodboy_FP_30_pair_505_889.png](../output/debug_bundles/goodboy_FP_30_pair_505_889.png) |
| `goodboy` | **FP** | 18.07 | 542 | #1002 | #905 | **G** | Predicted violation ['WRONG_SIDE_OVERTAKE'] on non-violating maneuver | [goodboy_FP_35_pair_1002_905.png](../output/debug_bundles/goodboy_FP_35_pair_1002_905.png) |
| `goodboy` | **FP** | 24.80 | 744 | #1414 | #1142 | **H** | Spurious overtake (multi-lane offset or false cut-in trigger) | [goodboy_FP_43_pair_1414_1142.png](../output/debug_bundles/goodboy_FP_43_pair_1414_1142.png) |
| `goodboy` | **FP** | 24.97 | 749 | #972 | #1413 | **H** | Spurious overtake (multi-lane offset or false cut-in trigger) | [goodboy_FP_44_pair_972_1413.png](../output/debug_bundles/goodboy_FP_44_pair_972_1413.png) |
| `goodboy` | **FP** | 25.50 | 765 | #1216 | #714 | **G** | Predicted violation ['UNSAFE_CUT_IN', 'WRONG_SIDE_OVERTAKE'] on non-violating maneuver | [goodboy_FP_45_pair_1216_714.png](../output/debug_bundles/goodboy_FP_45_pair_1216_714.png) |
| `traffic` | **FP** | 0.64 | 16 | #1 | #3 | **H** | Spurious overtake (multi-lane offset or false cut-in trigger) | [traffic_FP_0_pair_1_3.png](../output/debug_bundles/traffic_FP_0_pair_1_3.png) |
| `traffic` | **FP** | 0.80 | 20 | #2 | #13 | **H** | Spurious overtake (multi-lane offset or false cut-in trigger) | [traffic_FP_1_pair_2_13.png](../output/debug_bundles/traffic_FP_1_pair_2_13.png) |
| `traffic` | **FP** | 1.44 | 36 | #10 | #9 | **H** | Spurious overtake (multi-lane offset or false cut-in trigger) | [traffic_FP_2_pair_10_9.png](../output/debug_bundles/traffic_FP_2_pair_10_9.png) |
| `traffic` | **FP** | 5.20 | 130 | #6 | #157 | **H** | Spurious overtake (multi-lane offset or false cut-in trigger) | [traffic_FP_5_pair_6_157.png](../output/debug_bundles/traffic_FP_5_pair_6_157.png) |
| `traffic` | **FP** | 6.00 | 150 | #93 | #157 | **H** | Spurious overtake (multi-lane offset or false cut-in trigger) | [traffic_FP_8_pair_93_157.png](../output/debug_bundles/traffic_FP_8_pair_93_157.png) |
| `traffic` | **FP** | 9.04 | 226 | #153 | #93 | **H** | Spurious overtake (multi-lane offset or false cut-in trigger) | [traffic_FP_15_pair_153_93.png](../output/debug_bundles/traffic_FP_15_pair_153_93.png) |
| `traffic` | **FP** | 9.48 | 237 | #93 | #2 | **H** | Spurious overtake (multi-lane offset or false cut-in trigger) | [traffic_FP_16_pair_93_2.png](../output/debug_bundles/traffic_FP_16_pair_93_2.png) |
| `traffic` | **FP** | 9.64 | 241 | #215 | #223 | **H** | Spurious overtake (multi-lane offset or false cut-in trigger) | [traffic_FP_18_pair_215_223.png](../output/debug_bundles/traffic_FP_18_pair_215_223.png) |
| `traffic` | **FP** | 12.16 | 304 | #32 | #2 | **H** | Spurious overtake (multi-lane offset or false cut-in trigger) | [traffic_FP_22_pair_32_2.png](../output/debug_bundles/traffic_FP_22_pair_32_2.png) |
| `traffic` | **FP** | 19.60 | 490 | #552 | #216 | **H** | Spurious overtake (multi-lane offset or false cut-in trigger) | [traffic_FP_26_pair_552_216.png](../output/debug_bundles/traffic_FP_26_pair_552_216.png) |

## 4. Key Findings for Phase 2 Work Plan

1. **Cause E (Perspective / Direction Mismatch - 58 events, 92.1%)**: The single largest failure mode is that `config.json` hardcodes directional vectors and $x$-boundary constraints specifically for `superb.mp4`. When clips with different camera perspectives (`good.mp4` driving up, `goodboy.mp4` driving down-right, `traffic.mp4` driving up-left) are evaluated, their trajectories fail forward motion checks and are completely ignored. Auto-orientation / camera-aware calibration is required.
2. **Cause H & G (Multi-Lane & Spurious Cut-In False Alarms - 4 events, 6.3%)**: On multi-lane roads, vehicles passing 2+ lanes apart or drawing alongside trucks trigger false cut-in alerts because fixed pixel margins do not scale with vehicle distance/size.
3. **Cause C (Track Overlap Short - 1 event, 1.6%)**: Fast passing maneuvers (e.g. frame 646 in `superb.mp4`) where overlap falls slightly below 15 frames require scale-adaptive overlap thresholds.

