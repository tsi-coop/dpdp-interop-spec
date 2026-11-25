#!/usr/bin/env python3
"""Build videos/dpdp-simulator-walkthrough.mp4 (silent, subtitles burned in) from simulator-scenes.json.
Illustrative mock-up of a tool that is NOT built yet. Reuses the style helpers of build_video.py.
  python3 videos/build_simulator_video.py     # needs Pillow and GStreamer
"""
import json, math, os, subprocess, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_video as bv
from PIL import Image, ImageDraw
HERE = bv.HERE; S = json.load(open(os.path.join(HERE, "simulator-scenes.json")))
W, H, FPS, WPS = bv.W, bv.H, bv.FPS, 3.0
BG, FG, DIM, ACC, OK, WARN, BOX, BAD = bv.BG, bv.FG, bv.DIM, bv.ACC, bv.OK, bv.WARN, bv.BOX, "#f87171"
font, wrap = bv.font, bv.wrap
def box(d, x0, y0, x1, y1, label, outline="#475569", fill=BOX, sz=18, sub=None, w=2, col=FG):
    d.rounded_rectangle((x0, y0, x1, y1), 10, fill=fill, outline=outline, width=w)
    d.text(((x0 + x1) / 2, (y0 + y1) / 2 - (9 if sub else 0)), label, font=font("DejaVuSans-Bold.ttf", sz), fill=col, anchor="mm")
    if sub: d.text(((x0 + x1) / 2, (y0 + y1) / 2 + 14), sub, font=font("DejaVuSans.ttf", 13), fill=DIM, anchor="mm")
def arrow(d, x0, y0, x1, y1, col=DIM, both=False):
    d.line((x0, y0, x1, y1), fill=col, width=3); a = math.atan2(y1 - y0, x1 - x0)
    for (px, py, ang) in [(x1, y1, a)] + ([(x0, y0, a + math.pi)] if both else []):
        d.polygon([(px, py), (px - 12 * math.cos(ang - .4), py - 12 * math.sin(ang - .4)), (px - 12 * math.cos(ang + .4), py - 12 * math.sin(ang + .4))], fill=col)
def term(d, x, lines, cap, title, shown):
    d.rounded_rectangle((60, 120, W - 60, 560), 12, fill="#020617", outline="#334155"); d.rectangle((61, 121, W - 61, 152), fill="#1e293b")
    d.text((84, 137), title, font=font("DejaVuSansMono.ttf", 16), fill=DIM, anchor="lm"); y = 172
    for l in lines[:shown]:
        s = l.strip(); c = FG
        if s.startswith("$"): c = ACC
        elif s.endswith("✓") or s.startswith("✓"): c = OK
        elif s.endswith("✗") or s.startswith("✗") or "failed" in s: c = BAD
        elif s.startswith(("generated", "registered", "signed")): c = DIM
        if "✓" in l[-3:] or "✗" in l[-3:]:
            d.text((84, y), l[:-1], font=font("DejaVuSansMono.ttf", 17), fill=FG); d.text((W - 90, y), l[-1], font=font("DejaVuSansMono.ttf", 19), fill=OK if l[-1] == "✓" else BAD, anchor="ra")
        else: d.text((84, y), l, font=font("DejaVuSansMono.ttf", 17 if len(lines) > 10 else 19), fill=c)
        y += 31 if len(lines) > 10 else 34
    d.text((60, 580), cap, font=font("DejaVuSans.ttf", 18), fill=DIM)
def base(sc, frac=1.0):
    im = Image.new("RGB", (W, H), BG); d = ImageDraw.Draw(im); v, x = sc["visual"], sc["data"]
    if v == "title":
        d.text((W // 2, 230), sc["title"], font=font("DejaVuSans-Bold.ttf", 54), fill=FG, anchor="mm")
        d.text((W // 2, 310), x["sub"], font=font("DejaVuSans.ttf", 30), fill=ACC, anchor="mm"); d.text((W // 2, 440), x["tag"], font=font("DejaVuSans.ttf", 21), fill=WARN, anchor="mm")
    else:
        d.text((60, 40), sc["title"], font=font("DejaVuSans-Bold.ttf", 40), fill=FG); d.line((60, 100, 300, 100), fill=ACC, width=4)
    if v == "bullets":
        y = 150
        for it in x["items"]:
            ls = wrap(d, it, font("DejaVuSans.ttf", 30), 1100); d.ellipse((64, y + 12, 78, y + 26), fill=ACC)
            for l in ls: d.text((100, y), l, font=font("DejaVuSans.ttf", 30), fill=FG); y += 40
            y += 24
    elif v == "cards":
        n = len(x["cards"]); cw = (W - 120 - 24 * (n - 1)) // n
        for i, (hd, sub, tx) in enumerate(x["cards"]):
            cx = 60 + i * (cw + 24); d.rounded_rectangle((cx, 140, cx + cw, 480), 14, fill=BOX, outline=ACC, width=2)
            d.text((cx + 24, 165), hd, font=font("DejaVuSans-Bold.ttf", 30), fill=FG); d.text((cx + 24, 212), sub, font=font("DejaVuSans.ttf", 21), fill=ACC)
            for j, l in enumerate(wrap(d, tx, font("DejaVuSans.ttf", 23), cw - 48)): d.text((cx + 24, 262 + 34 * j), l, font=font("DejaVuSans.ttf", 23), fill=DIM)
    elif v == "swap":
        names = ["Registry", "CM-A", "CM-B", "Fiduciary", "CRM", "SMS"]
        d.text((60, 130), "Today: the demo", font=font("DejaVuSans-Bold.ttf", 24), fill=DIM); d.text((W - 60, 132), "all seven services are ours", font=font("DejaVuSans.ttf", 20), fill=DIM, anchor="ra")
        for i, nm in enumerate(names): box(d, 60 + i * 200, 170, 220 + i * 200, 240, nm, sub="ours")
        d.text((60, 330), "With the tool", font=font("DejaVuSans-Bold.ttf", 24), fill=ACC)
        d.text((W - 60, 332), "one service is yours, the rest simulate its peers", font=font("DejaVuSans.ttf", 20), fill=ACC, anchor="ra")
        for i, nm in enumerate(names):
            if nm == "CRM": box(d, 60 + i * 200, 370, 220 + i * 200, 440, "YOUR SYSTEM", outline=WARN, fill="#3b2f0a", w=3, sz=16, sub="system under test", col=WARN)
            else: box(d, 60 + i * 200, 370, 220 + i * 200, 440, nm, outline=ACC, sub="simulated")
        d.text((W // 2, 520), "Your system is tested by realistic peers. It can be written in any language.", font=font("DejaVuSans.ttf", 24), fill=OK, anchor="mm")
    elif v == "arch":
        d.rounded_rectangle((50, 125, 700, 470), 14, outline=ACC, width=2); d.text((70, 142), "SIMULATOR (self-hosted container)", font=font("DejaVuSans-Bold.ttf", 17), fill=ACC, anchor="lm")
        box(d, 80, 175, 300, 235, "Fiduciary sim", sub="sends directives"); box(d, 80, 265, 300, 325, "CM-B sim", sub="relays, attests"); box(d, 80, 355, 300, 415, "Registry sim", sub="signed snapshot, test CA")
        box(d, 400, 245, 600, 345, "Fault proxy", outline=WARN, sub="delay, drop, replay, skew", col=WARN)
        for yy in (205, 295, 385): arrow(d, 300, yy, 400, 295 if yy != 295 else 295)
        box(d, 780, 245, 1220, 345, "YOUR PROCESSOR (SUT)", outline=WARN, fill="#3b2f0a", w=3, sz=22, col=WARN, sub="any language, any host")
        arrow(d, 600, 285, 780, 285, both=False); arrow(d, 780, 315, 600, 315, col=OK)
        d.text((690, 262), "POST /erasure", font=font("DejaVuSansMono.ttf", 13), fill=DIM, anchor="mm"); d.text((690, 340), "signed ack", font=font("DejaVuSansMono.ttf", 13), fill=OK, anchor="mm")
        box(d, 80, 505, 380, 575, "Message recorder", sub="every request and response"); box(d, 470, 505, 800, 575, "Offline verifier", sub="signatures, chains, receipts", outline=ACC); box(d, 890, 505, 1220, 575, "Report", sub="per requirement, with evidence", outline=OK)
        arrow(d, 380, 540, 470, 540); arrow(d, 800, 540, 890, 540); arrow(d, 380, 470, 380, 505, col=DIM) if False else None
    elif v in ("term", "run"):
        lines = x["lines"]; shown = len(lines) if v == "term" else max(1, math.ceil(frac * len(lines)))
        term(d, 0, lines, x["cap"] if "cap" in x else "", x["title"], shown if v == "run" else max(1, math.ceil(frac * len(lines))))
    elif v == "report":
        d.rounded_rectangle((60, 120, W - 60, 530), 12, fill=BOX, outline="#475569", width=2)
        d.text((90, 142), "Interop report  |  role: processor  |  suite v0.1  |  spec v0.1", font=font("DejaVuSans-Bold.ttf", 20), fill=FG); y = 190
        for rid, tx, st in x["rows"]:
            col = {"PASS": OK, "FAIL": BAD}.get(st, DIM); d.line((90, y - 6, W - 90, y - 6), fill="#334155")
            d.text((90, y + 4), rid, font=font("DejaVuSansMono.ttf", 21), fill=ACC); d.text((250, y + 4), tx, font=font("DejaVu" + "Sans.ttf", 22), fill=FG)
            d.rounded_rectangle((W - 260, y, W - 100, y + 34), 17, outline=col, width=2); d.text((W - 180, y + 17), st, font=font("DejaVuSans-Bold.ttf", 17), fill=col, anchor="mm"); y += 42
        d.text((W // 2, 568), x["foot"], font=font("DejaVuSans.ttf", 19), fill=WARN, anchor="mm")
    d.text((60, 698), "dpdp-interop-spec  |  ILLUSTRATIVE MOCK-UP: the simulator is not built yet  |  not legal advice", font=font("DejaVuSans.ttf", 15), fill="#64748b")
    return im
def main():
    tmp = tempfile.mkdtemp(prefix="dpdp-simvideo-", dir=os.environ.get("VIDEO_TMP")); fr = os.path.join(tmp, "frames"); os.makedirs(fr); n, t, k, tl = 0, 0.0, 1, []
    for sc in S["scenes"]:
        cs = bv.cues(sc["narration"]); t0 = t
        for i, c in enumerate(cs):
            dur = max(1.8, len(c.split()) / WPS + 0.3); p = os.path.join(tmp, f"c{k}.png"); bv.subtitle(base(sc, (i + 1) / len(cs)), c).save(p)
            for _ in range(round(dur * FPS)): os.link(p, os.path.join(fr, f"{n:05}.png")); n += 1
            t += round(dur * FPS) / FPS; k += 1
        p = os.path.join(tmp, f"pad{k}.png"); base(sc).save(p)
        for _ in range(int(0.8 * FPS)): os.link(p, os.path.join(fr, f"{n:05}.png")); n += 1
        t += int(0.8 * FPS) / FPS; tl.append((sc["title"], t0, t))
    out = os.path.join(HERE, "dpdp-simulator-walkthrough.mp4")
    subprocess.run(["gst-launch-1.0", "-q", "multifilesrc", f"location={fr}/%05d.png", "index=0", f"caps=image/png,framerate={FPS}/1", "!", "pngdec", "!", "videoconvert", "!",
                    "x264enc", "key-int-max=10", "bitrate=600", "speed-preset=medium", "!", "video/x-h264,profile=high", "!", "mp4mux", "faststart=true", "!", "filesink", f"location={out}"], check=True)
    for a, b, c in tl: print(f"{b:6.1f}-{c:6.1f}s  {a}")
    print(f"total {t:.0f}s -> {out}"); print("frames in", tmp)
if __name__ == "__main__": main()
