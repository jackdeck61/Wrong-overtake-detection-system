"""report.py - builds a single-file HTML report (open it in any browser, send it, or print to PDF)."""
import base64
import html
import os
from collections import Counter

from rules import RULES

CSS = """
body{font-family:Segoe UI,Arial,sans-serif;background:#f4f6f8;color:#1c2330;margin:0;padding:24px}
.wrap{max-width:1100px;margin:auto}h1{margin:0 0 4px}h2{margin-top:32px;border-bottom:2px solid #dde3ea;padding-bottom:6px}
.sub{color:#5b6677}.cards{display:flex;gap:14px;flex-wrap:wrap;margin-top:16px}
.card{background:#fff;border-radius:10px;padding:14px 20px;box-shadow:0 1px 3px #0002;min-width:150px}
.card b{display:block;font-size:30px}.red b{color:#d6342f}.green b{color:#2e8b3d}
.bar{display:flex;align-items:center;margin:6px 0}.bar span{width:300px}.bar i{display:block;height:16px;background:#d6342f;border-radius:4px}
.bar em{margin-left:8px;font-style:normal}
.tl{position:relative;height:34px;background:#fff;border-radius:8px;box-shadow:0 1px 3px #0002}
.tl u{position:absolute;top:6px;width:10px;height:22px;border-radius:3px;text-decoration:none}
table{border-collapse:collapse;width:100%;background:#fff;border-radius:8px;overflow:hidden;box-shadow:0 1px 3px #0002}
th,td{padding:8px 10px;text-align:left;border-bottom:1px solid #eef1f4;font-size:14px}th{background:#e8edf3}
.v{color:#d6342f;font-weight:600}.l{color:#2e8b3d;font-weight:600}
.gal{display:grid;grid-template-columns:repeat(auto-fill,minmax(320px,1fr));gap:14px}
.ev{background:#fff;border-radius:10px;overflow:hidden;box-shadow:0 1px 3px #0002}.ev img{width:100%;display:block}
.ev div{padding:10px 12px;font-size:13px}.note{font-size:12px;color:#5b6677;margin-top:30px}
"""


def _img(path):
    try:
        return "data:image/jpeg;base64," + base64.b64encode(open(path, "rb").read()).decode()
    except Exception:
        return ""


def make_report(events, out_dir, video_name, fps, n_frames, n_tracks):
    viol = [e for e in events if e["violations"]]
    by_type = Counter(v for e in viol for v in e["violations"])
    by_cls = Counter(e["overtaker_class"] for e in viol)
    dur = n_frames / fps if fps else 0
    mx = max(by_type.values(), default=1)

    bars = "".join(f'<div class="bar"><span>{html.escape(RULES[k]["description"][:60])}</span>'
                   f'<i style="width:{140 * n / mx}px"></i><em>{n}</em></div>' for k, n in by_type.items()) \
        or "<p>No violations detected.</p>"
    cls_txt = ", ".join(f"{k}: {n}" for k, n in by_cls.items()) or "none"
    marks = "".join(f'<u style="left:{100 * e["frame"] / max(1, n_frames):.1f}%;'
                    f'background:{"#d6342f" if e["violations"] else "#e8a317"}" '
                    f'title="{e["frame"] / fps:.1f}s #{e["overtaker"]}"></u>' for e in events)

    def sp(e):
        return f'{e["speed_overtaker_kmph"]} / {e["speed_overtaken_kmph"]}' if e.get("speed_overtaker_kmph") is not None else "-"

    rows = "".join(
        f'<tr><td>{e["frame"] / fps:.1f}s</td><td>{e["overtaker_class"]} #{e["overtaker"]}</td>'
        f'<td>#{e["overtaken"]}</td><td>{e.get("direction", "-")}</td><td>{e["side"]}</td>'
        f'<td class="{"v" if e["violations"] else "l"}">{"VIOLATION" if e["violations"] else "Legal"}</td>'
        f'<td>{html.escape(", ".join(e["violations"]) or "-")}</td><td>{e["confidence"]:.0%}</td><td>{sp(e)}</td></tr>'
        for e in events)

    gal = ""
    for e in events:
        src = _img(e.get("snapshot", ""))
        if not src:
            continue
        law = "".join(f'<br><b>{html.escape(RULES[v]["description"])}</b><br><i>{html.escape(RULES[v]["legal_ref"])}</i>'
                      for v in e["violations"]) or "<br>Legal overtake on the correct side."
        gal += (f'<div class="ev"><img src="{src}"><div>t = {e["frame"] / fps:.1f}s | '
                f'{e["overtaker_class"]} #{e["overtaker"]} [{e.get("direction", "")}] | confidence {e["confidence"]:.0%}{law}</div></div>')

    page = f"""<!doctype html><html><head><meta charset="utf-8"><title>Overtaking report</title>
<style>{CSS}</style></head><body><div class="wrap">
<h1>Wrong Overtaking Detection Report</h1>
<div class="sub">Video: {html.escape(os.path.basename(video_name))} | length {dur:.0f}s | {fps:.0f} fps | {n_frames} frames</div>
<div class="cards"><div class="card"><b>{n_tracks}</b>vehicles tracked</div>
<div class="card"><b>{len(events)}</b>overtakes found</div>
<div class="card red"><b>{len(viol)}</b>violations</div>
<div class="card green"><b>{len(events) - len(viol)}</b>legal overtakes</div></div>
<h2>Violation types</h2>{bars}<p class="sub">Violating vehicles - {html.escape(cls_txt)}</p>
<h2>Timeline (red = violation, amber = legal)</h2><div class="tl">{marks}</div>
<h2>All overtakes</h2><table><tr><th>Time</th><th>Overtaker</th><th>Overtaken</th><th>Direction</th><th>Side</th><th>Status</th>
<th>Violation</th><th>Confidence</th><th>Speed km/h (overtaker / overtaken)</th></tr>{rows}</table>
<h2>Evidence</h2><div class="gal">{gal}</div>
<p class="note">Automated screening using YOLOv8 + ByteTrack and rules based on the Rules of the Road Regulations, 1989.
Speeds are approximate and only shown when ground-plane calibration is used. Every flagged event should be verified by a human reviewer.</p>
</div></body></html>"""
    path = os.path.join(out_dir, "report.html")
    open(path, "w", encoding="utf-8").write(page)
    return path
