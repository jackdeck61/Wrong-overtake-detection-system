"""benchmark.py - Benchmark YOLOv8n and the overtake detection pipeline.

Measures:
1. Inference time (Detector only, per frame in ms)
2. Throughput (Detect + track pipeline in FPS)
3. Latency (Detect + track + rules, per frame in ms)
4. Memory consumption (Process RAM during run in MB)

Setting: 640 px input, 100 frames after warm-up.
"""
import os
import time
import cv2
import psutil
import torch
import numpy as np
from ultralytics import YOLO
from rules import load_config, preprocess_tracks, detect_events

def run_benchmark(video_path="videos/goodboy.mp4", config_path="config.json", model_path="yolov8n.pt", imgsz=640):
    if not os.path.exists(video_path):
        video_path = "videos/traffic.mp4"
    print(f"=== Running Benchmark on {video_path} ===")
    print(f"Model: {model_path} | Input size: {imgsz}px | Device: {'CUDA' if torch.cuda.is_available() else 'CPU'}")

    process = psutil.Process(os.getpid())
    cap = cv2.VideoCapture(video_path)
    
    # Read 120 frames (20 warmup + 100 benchmark)
    warmup_n = 20
    test_n = 100
    total_needed = warmup_n + test_n
    
    frames = []
    while len(frames) < total_needed:
        ret, frame = cap.read()
        if not ret:
            break
        frames.append(frame)
    cap.release()
    
    if len(frames) < total_needed:
        print(f"Warning: only {len(frames)} frames loaded, repeating frames to reach {total_needed}...")
        while len(frames) < total_needed:
            frames.append(frames[len(frames) % len(frames)])
            
    warmup_frames = frames[:warmup_n]
    bench_frames = frames[warmup_n:total_needed]
    
    # -------------------------------------------------------------
    # 1. Detector Only Benchmark (Inference time)
    # -------------------------------------------------------------
    print("\n[1/4] Benchmarking Detector Only (YOLOv8n inference)...")
    model_det = YOLO(model_path)
    
    # Warmup
    for f in warmup_frames:
        _ = model_det(f, imgsz=imgsz, verbose=False)
        
    start_det = time.perf_counter()
    for f in bench_frames:
        _ = model_det(f, imgsz=imgsz, verbose=False)
    end_det = time.perf_counter()
    
    total_det_time = end_det - start_det
    avg_inf_ms = (total_det_time / test_n) * 1000.0
    print(f"  -> Average Inference Time (Detector only): {avg_inf_ms:.2f} ms / frame")

    # -------------------------------------------------------------
    # 2. Detect + Track Pipeline (Throughput)
    # -------------------------------------------------------------
    print("\n[2/4] Benchmarking Detect + Track Pipeline...")
    model_track = YOLO(model_path)
    COCO_VEHICLES = [2, 3, 5, 7]
    
    # Warmup
    for f in warmup_frames:
        _ = model_track.track(f, imgsz=imgsz, tracker="bytetrack.yaml", persist=True,
                              classes=COCO_VEHICLES, verbose=False)
                              
    model_track_bench = YOLO(model_path)
    tracks_accum = {}
    
    start_track = time.perf_counter()
    for idx, f in enumerate(bench_frames):
        results = model_track_bench.track(f, imgsz=imgsz, tracker="bytetrack.yaml", persist=True,
                                          classes=COCO_VEHICLES, verbose=False)
        r = results[0]
        if r.boxes.id is not None:
            ids = r.boxes.id.int().cpu().tolist()
            boxes = r.boxes.xyxy.cpu().tolist()
            clss = r.boxes.cls.int().cpu().tolist()
            cls_map = {2: "car", 3: "motorcycle", 5: "bus", 7: "truck"}
            for i, b, c in zip(ids, boxes, clss):
                tracks_accum.setdefault(str(i), []).append({"f": idx, "box": b, "cls": cls_map.get(c, "car")})
    end_track = time.perf_counter()
    
    total_track_time = end_track - start_track
    throughput_fps = test_n / total_track_time
    detect_track_ms = (total_track_time / test_n) * 1000.0
    print(f"  -> Throughput (Detect + Track): {throughput_fps:.2f} FPS ({detect_track_ms:.2f} ms / frame)")

    # -------------------------------------------------------------
    # 3. Rules Evaluation & Total Latency
    # -------------------------------------------------------------
    print("\n[3/4] Benchmarking Rules Engine & Total Latency...")
    cfg = load_config(config_path)
    
    # Warmup rules
    _ = detect_events(preprocess_tracks(tracks_accum, cfg), cfg)
    
    # Measure rules execution over multiple runs for stable timing
    rules_runs = 20
    start_rules = time.perf_counter()
    for _ in range(rules_runs):
        pre = preprocess_tracks(tracks_accum, cfg)
        _ = detect_events(pre, cfg)
    end_rules = time.perf_counter()
    
    rules_total_time = (end_rules - start_rules) / rules_runs
    rules_per_frame_ms = (rules_total_time / test_n) * 1000.0
    
    # Total Latency per frame: detect + track + rules per frame
    total_latency_ms = detect_track_ms + rules_per_frame_ms
    print(f"  -> Rules overhead: {rules_per_frame_ms:.3f} ms / frame")
    print(f"  -> Total Latency (Detect + Track + Rules): {total_latency_ms:.2f} ms / frame")

    # -------------------------------------------------------------
    # 4. Memory Consumption (Process RAM)
    # -------------------------------------------------------------
    mem_info = process.memory_info()
    ram_mb = mem_info.rss / (1024 * 1024)
    print(f"\n[4/4] Memory Consumption: {ram_mb:.1f} MB (Process RSS)")

    # -------------------------------------------------------------
    # Summary Table for the slide
    # -------------------------------------------------------------
    print("\n" + "="*60)
    print("FINAL BENCHMARK RESULTS (FOR SLIDE):")
    print("="*60)
    print(f"{'Metric':<25} | {'Value':<15} | {'Note'}")
    print("-" * 60)
    print(f"{'Number of parameters':<25} | {'3.2 M':<15} | YOLOv8n, published figure")
    print(f"{'FLOPs':<25} | {'8.7 G':<15} | At 640 x 640, published figure")
    print(f"{'Inference time':<25} | {f'{avg_inf_ms:.1f} ms':<15} | Detector only, per frame")
    print(f"{'Throughput':<25} | {f'{throughput_fps:.1f} FPS':<15} | Detect + track pipeline")
    print(f"{'Latency':<25} | {f'{total_latency_ms:.1f} ms':<15} | Detect + track + rules, per frame")
    print(f"{'Memory consumption':<25} | {f'{ram_mb:.1f} MB':<15} | Process RAM during run")
    print("="*60)

if __name__ == "__main__":
    run_benchmark()
