#!/usr/bin/env python3
"""Build the intro video from videos/scenes.json: script.md, a .srt, and a silent MP4 with burned-in subtitles.

  python3 videos/build_video.py            # needs Pillow and GStreamer (gst-launch-1.0 with x264enc, mp4mux)

scenes.json is the single source of truth for narration, visuals and evidence pointers.
Subtitles are BURNED IN; captions-en.srt is deliberately not named after the MP4 so players do not auto-load it on top (that doubled the subtitles in cut 2). The cut is SILENT: subtitles are timed to a ~150 wpm reading pace, so a voiceover can be recorded from script.md
and the timings re-used. Slides are static (no animation) in this first cut.
"""
import json, os, shutil, subprocess, sys, tempfile
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__)); S = json.load(open(os.path.join(HERE, "scenes.json")))
W, H, FPS, WPS = 1280, 720, 5, 2.5
F = "/usr/share/fonts/truetype/dejavu/"
font = lambda n, s: ImageFont.truetype(F + n, s)
BG, FG, DIM, ACC, OK, WARN, BOX = "#0f172a", "#e2e8f0", "#94a3b8", "#38bdf8", "#4ade80", "#fbbf24", "#1e293b"

def wrap(d, text, f, width):
    lines, cur = [], ""
    for w in text.split():
        t = (cur + " " + w).strip()
        if d.textlength(t, font=f) <= width: cur = t
        else: lines.append(cur); cur = w
    return lines + ([cur] if cur else [])

def cues(narr):
    d = ImageDraw.Draw(Image.new("RGB", (10, 10))); f = font("DejaVuSans.ttf", 30); out, cur = [], []
    for w in narr.split():
        trial = cur + [w]
        if len(wrap(d, " ".join(trial), f, 1120)) > 2: out.append(cur); cur = [w]
        else: cur = trial
        if w[-1] in ".?!" and len(cur) >= 6: out.append(cur); cur = []
    if cur: out.append(cur)
    return [" ".join(c) for c in out]

def base(scene):
    im = Image.new("RGB", (W, H), BG); d = ImageDraw.Draw(im); v, x = scene["visual"], scene["data"]
    if v == "title":
        t1, _, t2 = scene["title"].partition(": ")
        d.text((W // 2, 190), t1 + ":", font=font("DejaVuSans-Bold.ttf", 40), fill=FG, anchor="mm")
        d.text((W // 2, 250), t2, font=font("DejaVuSans-Bold.ttf", 40), fill=FG, anchor="mm")
        for i, l in enumerate(wrap(d, x["sub"], font("DejaVuSans.ttf", 30), 1120)): d.text((W // 2, 310 + 42 * i), l, font=font("DejaVuSans.ttf", 30), fill=ACC, anchor="mm")
        d.text((W // 2, 440), x["tag"], font=font("DejaVuSans.ttf", 22), fill=WARN, anchor="mm")
    else:
        d.text((60, 40), scene["title"], font=font("DejaVuSans-Bold.ttf", 40), fill=FG)
        d.line((60, 100, 300, 100), fill=ACC, width=4)
    if v == "bullets":
        y = 150
        for it in x["items"]:
            ls = wrap(d, it, font("DejaVuSans.ttf", 32), 1100)
            d.ellipse((64, y + 12, 78, y + 26), fill=ACC)
            for l in ls: d.text((100, y), l, font=font("DejaVuSans.ttf", 32), fill=FG); y += 42
            y += 22
    elif v == "terminal":
        d.rounded_rectangle((60, 130, W - 60, 540), 12, fill="#020617", outline="#334155")
        y = 150
        for l in x["lines"]:
            c = OK if l.startswith(("✓", "ALL")) else (ACC if l.startswith("$") else FG)
            d.text((84, y), l, font=font("DejaVuSansMono.ttf", 22), fill=c); y += 40 if len(x["lines"]) < 9 else 36
        d.text((60, 552), x["caption"], font=font("DejaVuSans.ttf", 20), fill=DIM)
    elif v == "receipt":
        for cx, head, col, items in ((60, "PURGED", OK, x["purged"]), (660, "RETAINED UNDER LEGAL HOLD", WARN, x["retained"])):
            d.rounded_rectangle((cx, 130, cx + 560, 400), 12, fill=BOX, outline=col, width=2)
            d.text((cx + 24, 148), head, font=font("DejaVuSans-Bold.ttf", 24), fill=col)
            for i, it in enumerate(items): d.text((cx + 24, 205 + 44 * i), it, font=font("DejaVuSansMono.ttf", 22), fill=FG)
        d.rounded_rectangle((60, 430, W - 60, 490), 30, fill=BOX, outline=ACC, width=2)
        d.text((W // 2, 460), "signed receipt:  " + x["status"], font=font("DejaVuSansMono.ttf", 26), fill=ACC, anchor="mm")
        d.text((W // 2, 520), x["note"], font=font("DejaVuSans.ttf", 22), fill=DIM, anchor="mm")
    elif v == "cards":
        n = len(x["cards"]); cols = x["cols"]; rows = -(-n // cols); cw = (W - 120 - 24 * (cols - 1)) // cols; chh = 190 if rows == 2 else 250
        for i, (hd, sub, tx) in enumerate(x["cards"]):
            cx, cy = 60 + (i % cols) * (cw + 24), 130 + (i // cols) * (chh + 24)
            d.rounded_rectangle((cx, cy, cx + cw, cy + chh), 14, fill=BOX, outline=ACC if sub else "#475569", width=2)
            d.text((cx + 24, cy + 20), hd, font=font("DejaVuSans-Bold.ttf", 28), fill=FG); d.text((cx + 24, cy + 62), sub, font=font("DejaVuSans.ttf", 20), fill=ACC)
            for j, l in enumerate(wrap(d, tx, font("DejaVuSans.ttf", 22), cw - 48)): d.text((cx + 24, cy + 102 + 30 * j), l, font=font("DejaVuSans.ttf", 22), fill=DIM)
        if x["footer"]: d.text((W // 2, 130 + chh + 60), x["footer"], font=font("DejaVuSans.ttf", 24), fill=OK, anchor="mm")
    elif v == "nxn":
        for px, head, note, mesh in ((60, x["left"], x["lnote"], True), (660, x["right"], x["rnote"], False)):
            d.rounded_rectangle((px, 120, px + 560, 480), 14, fill=BOX, outline="#475569", width=2)
            d.text((px + 280, 145), head, font=font("DejaVuSans-Bold.ttf", 26), fill=FG, anchor="mm")
            ey = [230, 330, 430 - 20]; ex, cxx = px + 110, px + 450
            for i, yy in enumerate(ey):
                d.rounded_rectangle((ex - 60, yy - 22, ex + 60, yy + 22), 8, outline=ACC, width=2); d.text((ex, yy), f"Enterprise {i + 1}", font=font("DejaVuSans.ttf", 16), fill=FG, anchor="mm")
                d.rounded_rectangle((cxx - 55, yy - 22, cxx + 55, yy + 22), 8, outline=WARN, width=2); d.text((cxx, yy), f"CM {i + 1}", font=font("DejaVuSans.ttf", 18), fill=FG, anchor="mm")
            if mesh:
                for yy in ey:
                    for y2 in ey: d.line((ex + 60, yy, cxx - 55, y2), fill="#ef4444", width=2)
            else:
                for yy in ey: d.line((ex + 60, yy, cxx - 55, yy), fill=OK, width=3)
                for a_, b_ in ((0, 1), (1, 2)): d.line((cxx, ey[a_] + 22, cxx, ey[b_] - 22), fill=ACC, width=3)
                d.line((cxx + 55, ey[0], cxx + 80, ey[0]), fill=ACC, width=3); d.line((cxx + 80, ey[0], cxx + 80, ey[2]), fill=ACC, width=3); d.line((cxx + 80, ey[2], cxx + 55, ey[2]), fill=ACC, width=3)
            d.text((px + 280, 462), note, font=font("DejaVuSans.ttf", 20), fill="#ef4444" if mesh else OK, anchor="mm")
        for l_i, l in enumerate(wrap(d, x["foot"], font("DejaVuSans.ttf", 19), 1160)): d.text((W // 2, 510 + 26 * l_i), l, font=font("DejaVuSans.ttf", 19), fill=DIM, anchor="mm")
    elif v == "dashboard":
        d.rounded_rectangle((60, 120, W - 60, 540), 14, fill=BOX, outline="#475569", width=2)
        d.text((90, 140), "My consents", font=font("DejaVuSans-Bold.ttf", 28), fill=FG); d.text((W - 90, 146), "handle: " + x["handle"], font=font("DejaVuSansMono.ttf", 20), fill=ACC, anchor="ra")
        y = 200
        for ent, purpose, on in x["rows"]:
            d.line((90, y - 8, W - 90, y - 8), fill="#334155", width=1)
            d.text((90, y + 6), ent, font=font("DejaVuSans-Bold.ttf", 24), fill=FG); d.text((390, y + 8), purpose, font=font("DejaVuSans.ttf", 22), fill=DIM)
            d.rounded_rectangle((W - 230, y + 4, W - 150, y + 40), 18, fill=OK if on else "#475569"); kx = W - 168 if on else W - 212
            d.ellipse((kx, y + 8, kx + 28, y + 36), fill="white"); y += 60
        d.rounded_rectangle((90, 470, 400, 520), 10, outline=WARN, width=2); d.text((245, 495), "Withdraw a consent", font=font("DejaVuSans.ttf", 22), fill=WARN, anchor="mm")
        d.text((60, 552), x["caption"], font=font("DejaVuSans.ttf", 20), fill=DIM)
    elif v == "federated":
        xs = [60, 370, 680, 990]; names = [("Data Principal", "the person"), ("CM-A", "the person's CM"), ("CM-B", "the CM it connects to"), ("Data Fiduciary", "the enterprise")]
        d.text((W // 2, 150), "the person's handle:  rohan@nidhicm.example.in   (alias@cm_domain)", font=font("DejaVuSansMono.ttf", 22), fill=ACC, anchor="mm")
        for i, (xx, (a, b)) in enumerate(zip(xs, names)):
            d.rounded_rectangle((xx, 210, xx + 230, 330), 12, fill=BOX, outline=ACC if i in (1, 2) else "#475569", width=3)
            d.text((xx + 115, 252), a, font=font("DejaVuSans-Bold.ttf", 26), fill=FG, anchor="mm")
            for j, l in enumerate(wrap(d, b, font("DejaVuSans.ttf", 14), 214)): d.text((xx + 115, 292 + 20 * j), l, font=font("DejaVuSans.ttf", 14), fill=DIM, anchor="mm")
            if i < 3: d.line((xx + 232, 270, xs[i + 1] - 2, 270), fill=DIM, width=3)
        d.line((xs[2] + 115, 335, xs[2] + 115, 372), fill=DIM, width=3); d.text((xs[2] + 115, 395), "single hop to ANY other CM:", font=font("DejaVuSans.ttf", 20), fill=ACC, anchor="mm")
        d.rounded_rectangle((xs[1] - 40, 430, xs[2] + 270, 480), 10, outline="#475569", width=2)
        d.text(((xs[1] + xs[2] + 230) // 2, 455), "CM-A  =  Nidhi  |  Tapti  |  any registered CM", font=font("DejaVuSans.ttf", 22), fill=FG, anchor="mm")
        d.rounded_rectangle((xs[3], 350, xs[3] + 230, 420), 12, fill=BOX, outline="#475569"); d.text((xs[3] + 115, 385), "Data Processors", font=font("DejaVuSans.ttf", 22), fill=FG, anchor="mm"); d.line((xs[3] + 115, 332, xs[3] + 115, 350), fill=DIM, width=3)
        d.text((W // 2, 520), "The enterprise builds ONE integration (CM-B). A new CM needs no new integration work from it.", font=font("DejaVuSans.ttf", 24), fill=OK, anchor="mm")
        d.text((W // 2, 555), x["note"], font=font("DejaVuSans.ttf", 20), fill=WARN, anchor="mm")
    elif v == "flow":
        fl = S["flow"]; lx = fl["lane_x"]; AMB, TEAL = WARN, "#2dd4bf"; hl = set(x["hl"]); sp = fl["split"]; phase = AMB if min(hl) < sp else TEAL
        for nm, xx in zip(fl["lanes"], lx):
            tw = d.textlength(nm, font=font("DejaVuSans-Bold.ttf", 16)) + 24
            d.rounded_rectangle((xx - tw / 2, 112, xx + tw / 2, 142), 15, fill=BOX, outline="#475569"); d.text((xx, 127), nm, font=font("DejaVuSans-Bold.ttf", 16), fill=FG, anchor="mm")
            d.line((xx, 146, xx, 560), fill="#243049", width=2)
        y = 172
        for n, a, b, lab in fl["steps"]:
            if n == sp:
                d.line((20, y - 4, 710, y - 4), fill="#475569", width=1); d.text((365, y - 4), " two weeks later ", font=font("DejaVuSans.ttf", 13), fill=DIM, anchor="mm"); y += 12
            on = n in hl; col = (AMB if n < sp else TEAL) if on else "#334155"; tcol = FG if on else "#7a8aa5"; f = font("DejaVuSans-Bold.ttf" if on else "DejaVuSans.ttf", 14)
            if a == b:
                d.text((lx[a] - 12, y), lab, font=f, fill=tcol, anchor="rm"); d.text((lx[a] + 4, y), "\u21bb", font=font("DejaVuSans.ttf", 18), fill=col, anchor="lm")
            else:
                x0, x1 = lx[a], lx[b]; sg = 1 if x1 > x0 else -1
                d.line((x0, y, x1 - sg * 8, y), fill=col, width=3 if on else 2); d.polygon([(x1, y), (x1 - sg * 10, y - 5), (x1 - sg * 10, y + 5)], fill=col)
                if n in fl["bidir"]: d.polygon([(x0, y), (x0 + 10, y - 5), (x0 + 10, y + 5)], fill=col)
                d.text(((x0 + x1) / 2, y - 9), lab, font=f, fill=tcol, anchor="mm")
            y += 25
        d.rounded_rectangle((735, 112, W - 40, 566), 12, fill="#020617", outline=phase, width=2)
        d.text((755, 136), x["panel"], font=font("DejaVuSans-Bold.ttf", 21), fill=phase, anchor="lm"); yy = 168
        for ln in x["lines"]:
            if ln.startswith("# "): d.text((755, yy), ln[2:], font=font("DejaVuSans-Bold.ttf", 17), fill=ACC, anchor="lm"); yy += 25
            else: d.text((755, yy), ln, font=font("DejaVuSansMono.ttf", 16), fill=FG, anchor="lm"); yy += 22
        yy = max(yy + 8, 470) if yy < 470 else yy + 8
        d.line((755, yy - 4, W - 60, yy - 4), fill="#334155", width=1)
        for ln in wrap(d, "Never passed: " + x["never"], font("DejaVuSans.ttf", 16), W - 60 - 755): d.text((755, yy + 10), ln, font=font("DejaVuSans.ttf", 16), fill="#f87171", anchor="lm"); yy += 22
        d.text((W - 60, 700), "Flow adapted from the TSI TechAdvisory post (Nov 2026)", font=font("DejaVuSans.ttf", 13), fill="#64748b", anchor="rm")
    d.text((60, 698), "dpdp-interop-spec  |  v0.1 Early Draft  |  silent cut " + str(S.get("cut", 1)) + "", font=font("DejaVuSans.ttf", 15), fill="#64748b")
    return im

def subtitle(im, text):
    im = im.copy(); d = ImageDraw.Draw(im, "RGBA"); f = font("DejaVuSans.ttf", 30); ls = wrap(d, text, f, 1120)
    top = 640 - 40 * (len(ls) - 1) - 12
    d.rounded_rectangle((70, top, W - 70, 690), 10, fill=(0, 0, 0, 190))
    for i, l in enumerate(ls): d.text((W // 2, top + 28 + 40 * i), l, font=f, fill="white", anchor="mm")
    return im

def tc(t): ms = int(round(t * 1000)); return f"{ms // 3600000:02}:{ms // 60000 % 60:02}:{ms // 1000 % 60:02},{ms % 1000:03}"

def script_md(timeline):
    L = [f"# Script: {S['title']}", "", f"**Version:** {S['version']}  ", f"**Target audience:** {S['audience']}  ", f"**Goal:** {S['goal']}", "", f"**Cut:** {S.get('cut', 1)} (silent, subtitles burned in)  ", f"**Narrative:** " + " > ".join(S.get("narrative", [])), "",
         "> Generated by `build_video.py` from `scenes.json`. Edit `scenes.json`, not this file. Timings assume a silent cut read at about 150 words per minute.", "",
         "| # | Time | Narrative part | Scene | Visual |", "| :-- | :-- | :-- | :-- | :-- |"]
    for i, (sc, t0, t1) in enumerate(timeline, 1): L.append(f"| {i} | {t0:5.1f}-{t1:5.1f}s | {sc.get('part', '')} | {sc['title']} | {sc['visual']} |")
    L.append("")
    for i, (sc, t0, t1) in enumerate(timeline, 1):
        L += [f"## {i}. {sc['title']} ({t0:.0f}-{t1:.0f}s) [{sc.get('part', '')}]", "", f"**Narration / subtitles:** {sc['narration']}", "", f"**Backed by:** {sc['evidence']}", ""]
    L += ["## Decisions so far", ""] + [f"* {q}" for q in S.get("decisions", [])] + [""]
    L += ["## Questions to settle before the next cut", ""] + [f"{i}. {q}" for i, q in enumerate(S.get("review_questions", []), 1)] + [""]
    return "\n".join(L)

def main():
    tmp = tempfile.mkdtemp(prefix="dpdp-video-", dir=os.environ.get("VIDEO_TMP")); fr = os.path.join(tmp, "frames"); os.makedirs(fr); n, t, srt, tl, k = 0, 0.0, [], [], 1
    for sc in S["scenes"]:
        b = base(sc); t0 = t
        for c in cues(sc["narration"]):
            dur = max(1.8, len(c.split()) / WPS + 0.3); p = os.path.join(tmp, f"cue{k}.png"); subtitle(b, c).save(p)
            srt.append(f"{k}\n{tc(t)} --> {tc(t + dur)}\n" + "\n".join(wrap(ImageDraw.Draw(Image.new('RGB', (9, 9))), c, font('DejaVuSans.ttf', 30), 1120)) + "\n")
            for _ in range(round(dur * FPS)): os.link(p, os.path.join(fr, f"{n:05}.png")); n += 1
            t += round(dur * FPS) / FPS; k += 1
        pad = os.path.join(tmp, f"pad{k}.png"); b.save(pad)
        for _ in range(int(0.7 * FPS)): os.link(pad, os.path.join(fr, f"{n:05}.png")); n += 1
        t += int(0.7 * FPS) / FPS; tl.append((sc, t0, t))
    open(os.path.join(HERE, "captions-en.srt"), "w").write("\n".join(srt)); open(os.path.join(HERE, "script.md"), "w").write(script_md(tl) + "\n")
    out = os.path.join(HERE, "dpdp-interop-intro.mp4")
    subprocess.run(["gst-launch-1.0", "-q", "multifilesrc", f"location={fr}/%05d.png", "index=0", f"caps=image/png,framerate={FPS}/1", "!", "pngdec", "!", "videoconvert", "!",
                    "x264enc", "key-int-max=10", "bitrate=600", "speed-preset=medium", "!", "video/x-h264,profile=high", "!", "mp4mux", "faststart=true", "!", "filesink", f"location={out}"], check=True)
    print(f"{len(S['scenes'])} scenes, {k - 1} subtitle cues, {t:.0f}s -> {out}"); print("frames kept in", tmp)

if __name__ == "__main__": main()
