"""Test rules.py with FAKE trajectories (no video / YOLO needed).  Run: python test_rules.py
Road goes UP the image (direction (500,700)->(500,300)); left-hand traffic.
"""
import json, os, tempfile
from rules import load_config, detect_events


def make_track(x_of_t, y_of_t, n=100):
    return [{"f": t, "box": [x_of_t(t) - 20, y_of_t(t) - 40, x_of_t(t) + 20, y_of_t(t)], "cls": "car"}
            for t in range(n)]


def cfg(**extra):
    c = {"direction": [[500, 700], [500, 300]]}
    c.update(extra)
    p = os.path.join(tempfile.gettempdir(), "cfg_test.json")
    json.dump(c, open(p, "w"))
    return load_config(p)


def run(a, b, **extra):
    ev = detect_events({"1": a, "2": b}, cfg(**extra))
    print(ev)
    return ev


slow = make_track(lambda t: 500, lambda t: 600 - 3 * t)          # slow car at x=500
fast_y = lambda t: 700 - 6 * t

print("1) left pass -> WRONG_SIDE_OVERTAKE")
ev = run(slow, make_track(lambda t: 440, fast_y))
assert ev[0]["violations"] == ["WRONG_SIDE_OVERTAKE"]

print("2) right pass -> legal")
ev = run(slow, make_track(lambda t: 560, fast_y))
assert ev[0]["violations"] == []

print("3) right pass crossing solid line at x=530 -> DIVIDING_LINE_CROSSING")
ev = run(slow, make_track(lambda t: 600 - 2 * t, fast_y), center_line=[[530, 0], [530, 800]])
assert "DIVIDING_LINE_CROSSING" in ev[0]["violations"]

print("4) same but BROKEN line -> no line violation (it IS still a cut-in, correctly)")
ev = run(slow, make_track(lambda t: 600 - 2 * t, fast_y), center_line=[[530, 0], [530, 800]], line_type="broken")
assert "DIVIDING_LINE_CROSSING" not in ev[0]["violations"]

print("5) right pass inside a no-overtake zone (junction)")
zone = {"name": "junction", "type": "no_overtake", "points": [[400, 450], [700, 450], [700, 550], [400, 550]]}
ev = run(slow, make_track(lambda t: 560, fast_y), zones=[zone])
assert ev[0]["violations"] == ["OVERTAKE_IN_NO_OVERTAKE_ZONE"]

print("6) pass that enters the oncoming lane polygon")
onc = {"name": "oncoming", "type": "oncoming", "points": [[540, 0], [700, 0], [700, 800], [540, 800]]}
ev = run(slow, make_track(lambda t: 560, fast_y), zones=[onc])
assert ev[0]["violations"] == ["WRONG_SIDE_OF_ROAD"]

print("7) cuts back in too soon -> UNSAFE_CUT_IN")
cut = make_track(lambda t: 560 if t < 40 else max(500, 560 - 4 * (t - 40)), fast_y)
ev = run(slow, cut)
assert "UNSAFE_CUT_IN" in ev[0]["violations"]

print("8) left pass while car ahead turns right -> allowed")
turning = make_track(lambda t: 500 + (2 * (t - 20) if t > 20 else 0), lambda t: 600 - 3 * t)
ev = run(turning, make_track(lambda t: 440, fast_y))
assert ev[0]["violations"] == []

print("ALL TESTS PASSED")

# ---- new tests: ground-plane mode and track stitching ----
from rules import stitch_tracks, preprocess_tracks, _homography, _warp
import numpy as np

print("9) homography maps road patch corners to a rectangle")
H = _homography([(300, 700), (600, 700), (500, 300), (400, 300)], [(0, 400), (140, 400), (140, 0), (0, 0)])
out = _warp(H, [(300, 700), (600, 700), (500, 300), (400, 300)])
assert np.allclose(out, [(0, 400), (140, 400), (140, 0), (0, 0)], atol=1e-6)

print("10) ground-plane mode still flags a left pass")
g = {"image_points": [[400, 700], [600, 700], [600, 300], [400, 300]], "width_m": 10, "length_m": 20}
ev = run(slow, make_track(lambda t: 440, fast_y), ground=g)
assert ev[0]["violations"] == ["WRONG_SIDE_OVERTAKE"]

print("11) broken track (ID switch) is stitched, overtake is still found")
whole = make_track(lambda t: 560, fast_y)
part1 = [p for p in whole if p["f"] < 45]
part2 = [p for p in whole if p["f"] >= 50]           # tracker lost the car for 5 frames, new ID
c = cfg()
tr = preprocess_tracks({"1": slow, "2": part1, "3": part2}, c)
assert len(tr) == 2, len(tr)
ev = detect_events(tr, c)
assert ev and ev[0]["violations"] == []
print("ALL NEW TESTS PASSED")

# ---- upgrade tests: gap filling, confidence, speed ----
from rules import _prepare, _axes

print("12) gaps in a track are filled")
gappy = [p for p in make_track(lambda t: 500, lambda t: 600 - 3 * t) if not 30 <= p["f"] < 45]
c = cfg()
f_, r_ = _axes(c)
T = _prepare({"1": gappy}, f_, r_, c["params"])
assert (np.diff(T["1"]["frames"]) == 1).all()

print("13) every event has a confidence; min_confidence filters")
ev = run(slow, make_track(lambda t: 560, fast_y))
assert 0 < ev[0]["confidence"] <= 1
assert detect_events({"1": slow, "2": make_track(lambda t: 560, fast_y)}, cfg(params={"min_confidence": 1.01})) == []

print("14) speed estimate in ground-plane mode (slow 13.5 km/h, fast 27 km/h)")
ev = run(slow, make_track(lambda t: 560, fast_y), ground=g, fps=25)
assert abs(ev[0]["speed_overtaker_kmph"] - 27) < 1.5 and abs(ev[0]["speed_overtaken_kmph"] - 13.5) < 1.5
print("ALL UPGRADE TESTS PASSED")

# ---- bike tests ----
from rules import filter_by_conf
print("15) bike overtake with short overlap + tight gap is caught; same movement by a car is not")
short = lambda cls: [dict(p, cls=cls) for p in make_track(lambda t: 488, lambda t: 700 - 12 * t, n=18)]
ev = run(slow, short("motorcycle"))
assert ev and ev[0]["violations"] == ["WRONG_SIDE_OVERTAKE"]
assert detect_events({"1": slow, "2": short("car")}, cfg()) == []

print("16) lower confidence threshold for bikes")
mixed = {"a": [{"f": 0, "box": [0, 0, 1, 1], "cls": "car", "c": 0.25}],
         "b": [{"f": 0, "box": [0, 0, 1, 1], "cls": "motorcycle", "c": 0.25}]}
assert list(filter_by_conf(mixed, 0.35, 0.2)) == ["b"]
print("ALL BIKE TESTS PASSED")

# ---- two-way road tests ----
print("17) two-way road: overtakes detected in both forward and opposite directions")
# Forward vehicles: moving from y=600 to y=100
fwd_slow = make_track(lambda t: 470, lambda t: 600 - 4 * t)
fwd_fast = make_track(lambda t: 530, lambda t: 700 - 8 * t)
# Opposite vehicles: moving from y=100 to y=600
opp_slow = make_track(lambda t: 400, lambda t: 100 + 4 * t)
opp_fast = make_track(lambda t: 340, lambda t: 50 + 8 * t)

two_way_tracks = {"1": fwd_slow, "2": fwd_fast, "3": opp_slow, "4": opp_fast}
events_2way = detect_events(two_way_tracks, cfg(two_way=True))
print("Two-way detected events:", events_2way)
assert len(events_2way) == 2
# One forward overtake (#2 passes #1)
fwd_ov = [e for e in events_2way if e["overtaker"] == "2" and e["overtaken"] == "1"]
assert len(fwd_ov) == 1 and fwd_ov[0]["direction"] == "FORWARD"
# One opposite overtake (#4 passes #3)
opp_ov = [e for e in events_2way if e["overtaker"] == "4" and e["overtaken"] == "3"]
assert len(opp_ov) == 1 and opp_ov[0]["direction"] == "OPPOSITE"
print("ALL TWO-WAY TESTS PASSED")

