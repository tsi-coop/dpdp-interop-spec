#!/usr/bin/env python3
"""Mock-up video of the proposed drag-and-drop SCENARIO BUILDER (not built yet). Silent, subtitles burned in.
   python3 videos/build_builder_video.py"""
import json, math, os, subprocess, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_video as bv
from PIL import Image, ImageDraw
HERE = bv.HERE; W, H, FPS, WPS = bv.W, bv.H, bv.FPS, 3.0
BG, FG, DIM, ACC, OK, WARN, BOX, BAD, LINE = "#0b1220", "#e2e8f0", "#94a3b8", "#38bdf8", "#4ade80", "#fbbf24", "#162033", "#f87171", "#2b3a55"
f = lambda s, b=False: bv.font("DejaVuSans-Bold.ttf" if b else "DejaVuSans.ttf", s)
m = lambda s: bv.font("DejaVuSansMono.ttf", s)
TYPES = {"principal": ("Data Principal", "#38bdf8"), "fiduciary": ("Data Fiduciary", "#fbbf24"), "cm": ("Consent Manager", "#2dd4bf"), "processor": ("Data Processor", "#c4b5fd"), "store": ("Data Store", "#86efac"), "registry": ("Registry", "#64748b")}
WIRE = {"consent": ("consent link", "#2dd4bf"), "data": ("data link", "#86efac"), "erasure": ("erasure link", "#fbbf24"), "auto": ("auto (registry)", "#475569")}
NODES = {"pr": ("principal", "Rohan", "rohan@nidhicm…", 215, 190), "cma": ("cm", "Nidhi CM", "CM-A", 385, 190), "cmb": ("cm", "Kaveri CM", "CM-B", 555, 190), "fid": ("fiduciary", "Deccan Hotels", "IN-DF-DECCAN-8821", 725, 190),
         "erp": ("store", "Guest ERP", "system of record", 555, 400), "proc": ("processor", "CRM vendor", "proc_crm_01", 725, 345), "db": ("store", "CRM database", "holds copies", 725, 495), "reg": ("registry", "Registry", "auto-added", 385, 400)}
WIRES = {"pr_cma": ("pr", "cma", "consent"), "fid_cmb": ("fid", "cmb", "consent"), "cma_cmb": ("cma", "cmb", "auto"), "fid_proc": ("fid", "proc", "erasure"), "proc_db": ("proc", "db", "data"), "fid_erp": ("fid", "erp", "data"), "reg_cma": ("reg", "cma", "auto"), "reg_cmb": ("reg", "cmb", "auto")}
PAL = ["principal", "fiduciary", "cm", "processor", "store"]; PALY = {t: 150 + 62 * i for i, t in enumerate(PAL)}
NW, NH = 128, 60
ease = lambda x: x * x * (3 - 2 * x); clamp = lambda x, a=0, b=1: max(a, min(b, x)); seg = lambda p, a, b: clamp((p - a) / (b - a))
FIDP = [("Name", "Deccan Grand Hotels Pvt Ltd"), ("Fiduciary ID", "IN-DF-DECCAN-8821"), ("Domain", "deccanhotels.example.in"), ("Notice", "check-in privacy notice v2 (en)"), ("## Consent definition", ""), ("Purpose 1", "KYC · required"), ("  categories", "GOVERNMENT_ID_REF, CONTACT_NUMBER"), ("Purpose 2", "Loyalty marketing · optional"), ("  categories", "EMAIL, CONTACT_NUMBER"), ("Retention", "30 days after purpose ends"), ("Statutory hold", "TAX_GST_INVOICE")]
PROPS = {"fid": ("Data Fiduciary", FIDP),
 "cmb": ("Consent Manager", [("Name", "Kaveri CM"), ("cm_id", "IN-DPB-CM-0029"), ("Domain", "kavericm.example.in"), ("Role", "Fiduciary's CM (CM-B)"), ("Registry status", "ACTIVE ▾")]),
 "pr": ("Data Principal", [("Alias", "rohan"), ("Handle", "rohan@nidhicm.example.in"), ("Home CM", "wire me to a CM"), ("## Choices", ""), ("KYC", "grant ✓"), ("Marketing", "deny ✗"), ("Withdraws", "after 14 days")]),
 "cma": ("Consent Manager", [("Name", "Nidhi CM"), ("cm_id", "IN-DPB-CM-0014"), ("Domain", "nidhicm.example.in"), ("Role", "Principal's CM (CM-A)"), ("Registry status", "ACTIVE ▾")]),
 "proc": ("Data Processor", [("Name", "CRM vendor"), ("ID", "proc_crm_01"), ("Mode", "push ▾"), ("Behaviour", "good ▾"), ("Domain", "crm.deccanhotels.example.in")]),
 "db": ("Data Store", [("Name", "CRM database"), ("Operated by", "the processor"), ("## Holds personal data", ""), ("Fields", "name ✓ email ✓ phone ✓"), ("Keyed by", "opaque token")]),
 "erp": ("Data Store", [("Name", "Guest ERP"), ("Operated by", "the fiduciary"), ("## Holds personal data", ""), ("Fields", "name ✓ email ✓ phone ✓ ID ✓"), ("Keyed by", "guest id")])}

def chip(d, x, y, t, col, sz=12):
    w = d.textlength(t, font=f(sz, True)) + 14; d.rounded_rectangle((x, y, x + w, y + sz + 8), 9, outline=col, width=1); d.text((x + 7, y + 4), t, font=f(sz, True), fill=col); return x + w + 6
def edge_pt(a, b):
    (_, _, _, ax, ay), (_, _, _, bx, by) = NODES[a], NODES[b]; dx, dy = bx - ax, by - ay
    k = min((NW / 2 + 4) / abs(dx) if dx else 9e9, (NH / 2 + 4) / abs(dy) if dy else 9e9)
    return (ax + dx * k, ay + dy * k), (bx - dx * k, by - dy * k)
def arrow(d, p0, p1, col, w=3, dash=False, head=True):
    (x0, y0), (x1, y1) = p0, p1
    if dash:
        L = math.hypot(x1 - x0, y1 - y0); n = int(L // 12)
        for i in range(0, n, 2): d.line((x0 + (x1 - x0) * i / n, y0 + (y1 - y0) * i / n, x0 + (x1 - x0) * (i + 1) / n, y0 + (y1 - y0) * (i + 1) / n), fill=col, width=w)
    else: d.line((x0, y0, x1, y1), fill=col, width=w)
    if head:
        a = math.atan2(y1 - y0, x1 - x0); d.polygon([(x1, y1), (x1 - 12 * math.cos(a - .4), y1 - 12 * math.sin(a - .4)), (x1 - 12 * math.cos(a + .4), y1 - 12 * math.sin(a + .4))], fill=col)
def draw_node(d, nid, sel=False, badge=None, ghost=None, glow=None):
    t, lab, sub, cx, cy = NODES[nid]; cx, cy = ghost or (cx, cy); col = TYPES[t][1]
    x0, y0, x1, y1 = cx - NW / 2, cy - NH / 2, cx + NW / 2, cy + NH / 2
    if sel or glow: d.rounded_rectangle((x0 - 5, y0 - 5, x1 + 5, y1 + 5), 14, outline=glow or "#e2e8f0", width=2)
    d.rounded_rectangle((x0, y0, x1, y1), 10, fill="#122036" if t != "registry" else "#0e1729", outline=col, width=3 if t != "registry" else 1)
    if t == "store": d.ellipse((x0 + 6, y0 - 6, x1 - 6, y0 + 10), fill="#122036", outline=col, width=2)
    d.rectangle((x0 + 3, y0 + 12 if t == "store" else y0 + 3, x0 + 8, y1 - 3), fill=col) if False else None
    d.text((cx, cy - 8), lab, font=f(14, True), fill=FG, anchor="mm"); d.text((cx, cy + 12), sub, font=f(10), fill=DIM, anchor="mm")
    if badge: chip(d, x0, y1 + 4, badge[0], badge[1], 10)

def scene_img(sc, p):
    """sc['fn'](p) -> state dict"""
    st = sc["fn"](p); im = Image.new("RGB", (W, H), BG); d = ImageDraw.Draw(im)
    # top bar
    d.rectangle((0, 0, W, 44), fill="#0f1a2e"); d.text((18, 22), "DPDP Scenario Builder", font=f(18, True), fill=FG, anchor="lm"); x = 260
    for t in ("Scenario: untitled ▾", "Presets ▾", "Save", "Verify mode ▾"):
        w = d.textlength(t, font=f(14)) + 24; d.rounded_rectangle((x, 9, x + w, 35), 7, fill=BOX, outline=LINE); d.text((x + 12, 22), t, font=f(14), fill=FG, anchor="lm"); x += w + 10
    rb = st.get("run_on"); d.rounded_rectangle((W - 130, 8, W - 20, 36), 8, fill="#14532d" if rb else "#166534", outline=OK, width=3 if rb else 1); d.text((W - 75, 22), "▶ Run" if not st.get("running") else "● Running", font=f(15, True), fill=OK, anchor="mm")
    d.rectangle((0, 44, W, 66), fill="#3b2f0a"); d.text((18, 55), "⚠ Demonstrator: plaintext HTTP, test keys, synthetic data, heuristic PII guard. Not legal advice. MOCK-UP: not built yet.", font=f(13), fill=WARN, anchor="lm")
    # palette
    d.rectangle((0, 66, 140, 640), fill="#0e1729"); d.line((140, 66, 140, 640), fill=LINE); d.text((14, 92), "PALETTE", font=f(12, True), fill=DIM); d.text((14, 112), "drag onto canvas", font=f(11), fill=DIM)
    for t in PAL:
        y = PALY[t]; d.rounded_rectangle((12, y - 22, 128, y + 22), 8, fill=BOX, outline=TYPES[t][1], width=2); d.text((70, y), TYPES[t][0].replace("Data ", "Data\n") if False else TYPES[t][0], font=f(12, True), fill=FG, anchor="mm")
    d.text((14, 476), "WIRES", font=f(12, True), fill=DIM)
    for i, k in enumerate(("consent", "data", "erasure")): d.line((14, 504 + 24 * i, 40, 504 + 24 * i), fill=WIRE[k][1], width=3); d.text((48, 504 + 24 * i), WIRE[k][0], font=f(11), fill=FG, anchor="lm")
    # canvas grid
    for gx in range(150, 880, 40):
        for gy in range(80, 640, 40): d.point((gx, gy), fill="#1a2740")
    shown = st.get("nodes", set()); wires = st.get("wires", {})
    for wid, q in wires.items():
        a, b, k = WIRES[wid]
        if a not in shown or b not in shown: continue
        p0, p1 = edge_pt(a, b); col = st.get("wire_col", {}).get(wid, WIRE[k][1]); q = clamp(q); end = (p0[0] + (p1[0] - p0[0]) * q, p0[1] + (p1[1] - p0[1]) * q)
        arrow(d, p0, end, col, 4 if wid in st.get("wire_hl", ()) else 3, dash=(k in ("auto",)), head=q >= 1 and k != "auto")
        if q >= 1 and st.get("wire_labels", True) and k != "auto" and math.hypot(p1[0] - p0[0], p1[1] - p0[1]) > 120:
            mx, my = (p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2; tw = d.textlength(WIRE[k][0], font=f(10)) + 10; d.rounded_rectangle((mx - tw / 2, my - 9, mx + tw / 2, my + 9), 8, fill=BG, outline=col); d.text((mx, my), WIRE[k][0], font=f(10), fill=col, anchor="mm")
    if st.get("wire_drag"):
        a, pt = st["wire_drag"]; ax, ay = NODES[a][3], NODES[a][4]; arrow(d, (ax + NW / 2, ay), pt, ACC, 3, dash=True, head=False); d.ellipse((pt[0] - 6, pt[1] - 6, pt[0] + 6, pt[1] + 6), fill=ACC)
    for nid in shown: draw_node(d, nid, sel=nid == st.get("sel"), badge=st.get("badges", {}).get(nid), glow=st.get("glow", {}).get(nid))
    for dt in st.get("dots", []):
        a, b, q, col, lab = dt; p0, p1 = edge_pt(a, b); x, y = p0[0] + (p1[0] - p0[0]) * q, p0[1] + (p1[1] - p0[1]) * q
        d.ellipse((x - 8, y - 8, x + 8, y + 8), fill=col, outline="white", width=2)
        tw = d.textlength(lab, font=f(11, True)) + 12; d.rounded_rectangle((x - tw / 2, y - 30, x + tw / 2, y - 12), 8, fill="#020617", outline=col); d.text((x, y - 21), lab, font=f(11, True), fill=col, anchor="mm")
    for nid, (txt, col) in st.get("marks", {}).items():
        cx, cy = NODES[nid][3], NODES[nid][4]; tw = d.textlength(txt, font=f(11, True)) + 12; d.rounded_rectangle((cx - tw / 2, cy + 36, cx + tw / 2, cy + 56), 8, fill="#020617", outline=col); d.text((cx, cy + 46), txt, font=f(11, True), fill=col, anchor="mm")
    if st.get("ghost"): t, pos = st["ghost"]; col = TYPES[t][1]; d.rounded_rectangle((pos[0] - NW / 2, pos[1] - NH / 2, pos[0] + NW / 2, pos[1] + NH / 2), 10, fill="#122036", outline=col, width=3); d.text(pos, TYPES[t][0], font=f(13, True), fill=FG, anchor="mm")
    if st.get("toast"):
        txt, col = st["toast"]; tw = d.textlength(txt, font=f(15, True)) + 30; d.rounded_rectangle((515 - tw / 2, 580, 515 + tw / 2, 618), 10, fill="#020617", outline=col, width=2); d.text((515, 599), txt, font=f(15, True), fill=col, anchor="mm")
    if st.get("note"): d.text((160, 88), st["note"], font=f(13), fill=DIM)
    # right panel
    d.rounded_rectangle((890, 76, W - 16, 634), 10, fill="#0e1729", outline=LINE)
    mode = st.get("panel")
    if mode == "props":
        nid, k = st["props"]; title, rows = PROPS[nid]; d.text((906, 96), "Properties: " + title, font=f(15, True), fill=ACC); y = 128
        for i, (kk, vv) in enumerate(rows[: int(k)]):
            if kk.startswith("## "): d.text((906, y + 4), kk[3:], font=f(13, True), fill=WARN); y += 28; continue
            hl = st.get("prop_hl") == kk; d.text((906, y), kk, font=f(12), fill=DIM); ls = bv.wrap(d, vv, f(12, True), 190) or [""]
            d.rounded_rectangle((1040, y - 4, W - 28, y + 6 + 17 * len(ls)), 6, fill="#0b1220", outline=BAD if hl else LINE, width=2 if hl else 1)
            for j, l in enumerate(ls): d.text((1048, y + 17 * j), l, font=f(12, True), fill=BAD if hl else FG)
            y += 14 + 17 * len(ls) + 4
    elif mode == "log":
        d.text((906, 96), "Live API calls", font=f(15, True), fill=ACC); y = 128
        for ln, col in st["log"][-17:]:
            for l in bv.wrap(d, ln, m(11), 355)[:2]: d.text((906, y), l, font=m(11), fill=col); y += 15
            y += 5
    elif mode == "inspect":
        d.text((906, 96), "Wire: CM-A → CM-B (consent link)", font=f(14, True), fill=ACC); y = 126
        for ln in st["lines"]:
            col = OK if ln.startswith("✓") else (BAD if ln.startswith("✗") else (WARN if ln.startswith("##") else FG)); d.text((906, y), ln.lstrip("# "), font=m(12) if not ln.startswith("##") else f(13, True), fill=col); y += 20 if not ln.startswith("##") else 26
    elif mode == "legend":
        d.text((906, 96), "How it works", font=f(15, True), fill=ACC); y = 130
        for ln in st["lines"]:
            for l in bv.wrap(d, ln, f(14), 350): d.text((906, y), l, font=f(14), fill=FG); y += 22
            y += 12
    elif mode == "report":
        d.text((906, 96), "Verify mode (SUT = CRM vendor)", font=f(15, True), fill=ACC); y = 132
        for rid, tx, s in st["rows"]:
            c = OK if s == "PASS" else (BAD if s == "FAIL" else DIM); d.text((906, y), rid, font=m(12), fill=ACC); d.text((975, y), tx, font=f(12), fill=FG); d.rounded_rectangle((1196, y - 3, 1262, y + 17), 9, outline=c); d.text((1229, y + 7), s, font=f(10, True), fill=c, anchor="mm"); y += 30
        d.text((906, 560), "Test result on a test trust root.", font=f(11), fill=WARN); d.text((906, 576), "Not a certificate. No compliance claim.", font=f(11), fill=WARN)
    # cursor
    if st.get("cursor"): cx, cy = st["cursor"]; d.polygon([(cx, cy), (cx, cy + 18), (cx + 5, cy + 14), (cx + 9, cy + 22), (cx + 12, cy + 20), (cx + 8, cy + 13), (cx + 14, cy + 13)], fill="white", outline="black")
    d.text((24, 700), "dpdp-interop-spec  |  MOCK-UP of the proposed Scenario Builder: not built yet  |  synthetic data  |  not legal advice", font=f(14), fill="#64748b")
    return im

def title_img(sc):
    im = Image.new("RGB", (W, H), BG); d = ImageDraw.Draw(im)
    if sc["id"] == "title":
        d.text((W // 2, 230), "The Scenario Builder", font=f(52, True), fill=FG, anchor="mm"); d.text((W // 2, 310), "Drag, drop, wire, run: how it would look", font=f(28), fill=ACC, anchor="mm"); d.text((W // 2, 440), "MOCK-UP  |  nothing here is built yet  |  all data is synthetic", font=f(21), fill=WARN, anchor="mm")
    else:
        d.text((60, 40), "What this gives people", font=f(40, True), fill=FG); d.line((60, 100, 300, 100), fill=ACC, width=4); y = 150
        for it in sc["items"]:
            d.ellipse((64, y + 12, 78, y + 26), fill=ACC)
            for l in bv.wrap(d, it, f(30), 1100): d.text((100, y), l, font=f(30), fill=FG); y += 40
            y += 24
    d.text((60, 698), "dpdp-interop-spec  |  MOCK-UP: not built yet  |  not legal advice", font=f(15), fill="#64748b"); return im

# ---------- scene state functions ----------
def mix(a, b, q): return (a[0] + (b[0] - a[0]) * q, a[1] + (b[1] - a[1]) * q)
def pal_pos(t): return (70, PALY[t])
def drag(st, t, nid, p, a, b):
    q = seg(p, a, b)
    if 0 < q < 1: pos = mix(pal_pos(t), NODES[nid][3:5], ease(q)); st["cursor"] = pos; st["ghost"] = (t, pos); return False
    if q >= 1: st["nodes"].add(nid); st["cursor"] = (NODES[nid][3] + 30, NODES[nid][4] + 20); return True
    st["cursor"] = (70, PALY[t]); return False
def wire(st, wid, p, a, b, ghost_from=None):
    q = seg(p, a, b); wa, wb, _ = WIRES[wid]
    if 0 < q < 1:
        port = NODES[wa]; tgt = NODES[wb]; pt = mix((port[3] + NW / 2, port[4]), (tgt[3] - NW / 2, tgt[4]), ease(q)); st["wire_drag"] = (wa, pt); st["cursor"] = pt
    elif q >= 1: st["wires"][wid] = clamp(seg(p, b, b + 0.06) + 0.0, 0, 1) if False else 1.0; st["wires"][wid] = 1.0
def base_state(): return {"nodes": set(), "wires": {}, "panel": "legend", "lines": []}
def f_tour(p):
    st = base_state(); st["lines"] = ["1. Drag a node from the palette onto the canvas", "2. Select it and describe it in the properties panel", "3. Wire nodes together. The wire type says what flows", "4. Press Run and watch the data and API calls"]
    st["cursor"] = (300 + 200 * seg(p, 0, 1), 300 + 80 * math.sin(seg(p, 0, 1) * 6)); return st
def f_fid(p):
    st = base_state(); placed = drag(st, "fiduciary", "fid", p, 0.05, 0.3)
    if placed: st["sel"] = "fid"; st["panel"] = "props"; st["props"] = ("fid", 1 + seg(p, 0.35, 0.95) * len(FIDP))
    return st
def f_cm(p):
    st = base_state(); st["nodes"] = {"fid"}; st["panel"] = "props"; st["props"] = ("fid", 11)
    placed = drag(st, "cm", "cmb", p, 0.05, 0.3)
    if placed: st["sel"] = "cmb"; st["props"] = ("cmb", 1 + seg(p, 0.32, 0.6) * 5); st["nodes"].add("reg"); st["marks"] = {"reg": ("added automatically", DIM)} if p < 0.62 else {}
    if p > 0.62: st["props"] = ("cmb", 5); wire(st, "fid_cmb", p, 0.62, 0.85); st["sel"] = None
    if p > 0.85: st["wires"]["reg_cmb"] = 1.0; st["toast"] = ("✓ consent link: Fiduciary → its own CM", OK)
    return st
def f_pr(p):
    st = base_state(); st["nodes"] = {"fid", "cmb", "reg"}; st["wires"] = {"fid_cmb": 1.0, "reg_cmb": 1.0}; st["panel"] = "props"; st["props"] = ("cmb", 5)
    if drag(st, "cm", "cma", p, 0.03, 0.2): st["sel"] = "cma"; st["props"] = ("cma", 1 + seg(p, 0.2, 0.32) * 5); st["wires"]["reg_cma"] = 1.0
    if p > 0.34 and drag(st, "principal", "pr", p, 0.34, 0.54): st["sel"] = "pr"; st["props"] = ("pr", 1 + seg(p, 0.55, 0.8) * 7)
    elif p > 0.34 and "pr" not in st["nodes"]: pass
    if p > 0.8: wire(st, "pr_cma", p, 0.8, 0.93); st["sel"] = None
    if p > 0.93: st["toast"] = ("✓ Home CM set. CMs find each other via the registry", OK); st["wires"]["cma_cmb"] = 1.0
    return st
BASE_ALL = lambda: {"nodes": {"fid", "cmb", "cma", "pr", "reg"}, "wires": {"fid_cmb": 1.0, "reg_cmb": 1.0, "reg_cma": 1.0, "pr_cma": 1.0, "cma_cmb": 1.0}, "panel": "legend", "lines": []}
def f_sys(p):
    st = BASE_ALL(); st["panel"] = "props"; st["props"] = ("cma", 5)
    if drag(st, "processor", "proc", p, 0.02, 0.15): st["sel"] = "proc"; st["props"] = ("proc", 5)
    if p > 0.17 and drag(st, "store", "db", p, 0.17, 0.3): st["sel"] = "db"; st["props"] = ("db", 5)
    if p > 0.32 and drag(st, "store", "erp", p, 0.32, 0.45): st["sel"] = "erp"; st["props"] = ("erp", 5)
    st["nodes"] |= {n for n in ("proc", "db", "erp") if (n == "proc" and p > 0.15) or (n == "db" and p > 0.3) or (n == "erp" and p > 0.45)}
    if p > 0.48: wire(st, "fid_proc", p, 0.48, 0.58); st["sel"] = None
    if p > 0.6: wire(st, "proc_db", p, 0.6, 0.68)
    if p > 0.7: wire(st, "fid_erp", p, 0.7, 0.78)
    if 0.82 < p < 1.0:
        q = seg(p, 0.82, 0.93); a, b = NODES["pr"], NODES["erp"]; st["wire_drag"] = ("pr", mix((a[3] + NW / 2, a[4]), (b[3], b[4] - 30), ease(min(q, 1)))); st["cursor"] = st["wire_drag"][1]
        if p > 0.93: st["wire_drag"] = None; st["toast"] = ("✗ Refused: a Principal never wires to a data store (PRI-002)", BAD); st["cursor"] = (330, 300)
    return st
HOPS = [("fid", "cmb", "consent request"), ("cmb", "cma", "forward (registry)"), ("cma", "pr", "notice + purposes"), ("pr", "cma", "grant KYC, deny mkt"), ("cma", "cmb", "signed PCA"), ("cmb", "fid", "PCA delivered"),
        ("fid", "erp", "store guest data"), ("fid", "proc", "store(token)"), ("proc", "db", "store"), ("pr", "cma", "withdraw"), ("cma", "cmb", "erasure directive"), ("cmb", "fid", "directive + attestation"),
        ("fid", "proc", "POST /erasure"), ("proc", "db", "erase"), ("proc", "fid", "signed ack"), ("fid", "cmb", "signed receipt"), ("cmb", "cma", "receipt relayed")]
LOGS = ["POST /consent/request  tok only  ✓ schema", "forward to CM-A (resolved via registry)", "notice shown to Principal", "grant KYC, deny marketing", "PCA signed (EdDSA) ✓", "PCA verified by fiduciary ✓",
        "ERP: guest record stored (fiduciary's own)", "store(tok_8f3a…) → CRM vendor", "CRM database: copy stored under token", "Principal withdraws", "erasure directive, one hop", "relay attestation signed ✓",
        "POST /erasure → CRM vendor", "CRM database: copy erased", "signed ack ✓ bound to item", "receipt: PARTIAL_WITH_LEGAL_HOLD", "receipt relayed to CM-A"]
def wire_between(a, b):
    for wid, (x, y, k) in WIRES.items():
        if {x, y} == {a, b}: return wid
def f_run(p):
    st = BASE_ALL(); st["nodes"] |= {"proc", "db", "erp"}; st["wires"].update({"fid_proc": 1.0, "proc_db": 1.0, "fid_erp": 1.0}); st["panel"] = "log"; st["log"] = []; st["running"] = p > 0.04; st["run_on"] = p < 0.06; st["wire_labels"] = False
    if p < 0.04: st["cursor"] = (W - 75, 22); return st
    hp = (p - 0.04) / 0.94 * len(HOPS); i = min(int(hp), len(HOPS) - 1); q = hp - i
    for j in range(i): st["log"].append((f"{j + 1}. {HOPS[j][2]}: {LOGS[j]}", OK if "✓" in LOGS[j] else FG))
    a, b, lab = HOPS[i]; col = "#fbbf24" if i >= 9 else "#38bdf8"; st["dots"] = [(a, b, ease(q), col, lab)]; st["log"].append((f"{i + 1}. {lab}", ACC)); st["wire_hl"] = {wire_between(a, b)}
    if i >= 14: st["marks"] = {"db": ("erased ✓", OK), "erp": ("held: GST invoice", WARN)}
    return st
def f_inspect(p):
    st = BASE_ALL(); st["nodes"] |= {"proc", "db", "erp"}; st["wires"].update({"fid_proc": 1.0, "proc_db": 1.0, "fid_erp": 1.0}); st["wire_labels"] = False; st["wire_hl"] = {"cma_cmb"}; st["wire_col"] = {"cma_cmb": ACC}
    st["cursor"] = mix((300, 450), (470, 195), ease(seg(p, 0, 0.3))); st["panel"] = "inspect" if p > 0.3 else "legend"; st["lines"] = ["Select a wire to see its calls"] if p <= 0.3 else \
        ["## Request", "POST /dpdp/v1/consent/artefact", "X-Request-ID: 7c1e4b2a-…", "## Payload fields", "typ        dpdp-pca+jwt", "iss        nidhicm.example.in", "sub_token  tok_8f3a91…   [opaque token]", "purposes   KYC ✓  marketing ✗   [protocol]", "signature  [signature]", "name/email/phone   none   [personal data: 0]", "## Checks", "✓ signature valid (JWKS)", "✓ schema pca-payload", "✓ no personal data on this wire", "rules: SIG-001 SIG-003 PRI-002"]
    if p > 0.3: st["lines"] = [l for i, l in enumerate(st["lines"]) if i < 2 + int(seg(p, 0.35, 0.9) * (len(st["lines"]) - 2))]
    return st
def f_change(p):
    st = BASE_ALL(); st["nodes"] |= {"proc", "db", "erp"}; st["wires"].update({"fid_proc": 1.0, "proc_db": 1.0, "fid_erp": 1.0}); st["wire_labels"] = False
    if p < 0.5:
        st["panel"] = "props"; st["sel"] = "fid"; rows = list(FIDP); st["props"] = ("fid", 11); st["prop_hl"] = "Purpose 1" if p > 0.12 else None
        PROPS["fid"] = ("Data Fiduciary", [(k, ("KYC · contact rohan@example.in" if (k == "Purpose 1" and p > 0.12) else v)) for k, v in FIDP]); st["cursor"] = (1100, 270)
        if p > 0.3: st["run_on"] = True; st["running"] = p > 0.34; st["dots"] = [("fid", "cmb", ease(seg(p, 0.34, 0.46)), BAD, "consent request")] if p < 0.46 else []
        if p >= 0.46: st["wire_col"] = {"fid_cmb": BAD}; st["marks"] = {"cmb": ("✗ 400 ERR_PII_IN_PAYLOAD (BLD-001)", BAD)}; st["toast"] = ("Nothing forwarded: personal data cannot ride in the protocol", BAD)
    else:
        PROPS["fid"] = ("Data Fiduciary", FIDP); q = seg(p, 0.5, 1.0); st["panel"] = "props"; st["sel"] = "proc"; st["props"] = ("proc", 5); st["prop_hl"] = "Behaviour"
        PROPS["proc"] = ("Data Processor", [(k, ("down ▾" if k == "Behaviour" else v)) for k, v in [("Name", "CRM vendor"), ("ID", "proc_crm_01"), ("Mode", "push ▾"), ("Behaviour", "good ▾"), ("Domain", "crm.deccanhotels.example.in")]])
        if q < 0.15: st["cursor"] = (1100, 232)
        else:
            st["running"] = True
            if q < 0.5: st["dots"] = [("fid", "proc", ease(seg(q, 0.15, 0.5)), WARN, "POST /erasure")]
            if q >= 0.5: st["wire_col"] = {"fid_proc": WARN}; st["marks"] = {"proc": ("✗ 503, retry ×3 (FAN-003)", WARN)}
            if q >= 0.75: st["marks"]["fid"] = ("receipt INCOMPLETE: CRM UNCONFIRMED", WARN); st["toast"] = ("Must not report COMPLETED_FULL (FAN-003)", WARN)
    return st
def f_save(p):
    st = BASE_ALL(); st["nodes"] |= {"proc", "db", "erp"}; st["wires"].update({"fid_proc": 1.0, "proc_db": 1.0, "fid_erp": 1.0}); st["wire_labels"] = False
    st["badges"] = {"proc": ("external: https://crm.acme.example", WARN)} if p > 0.35 else {}; st["panel"] = "legend"
    st["lines"] = ["Save the graph as a scenario file. Share it, version it, replay it.", "Load presets S01 to S15, then modify them.", "Replace any node with your own system by URL (or sandboxed file)."] if p < 0.6 else []
    if p > 0.6: st["panel"] = "report"; k = int(seg(p, 0.62, 0.95) * 6); st["rows"] = [("FAN-004", "directive accepted", "PASS"), ("FAN-005", "ack signed and bound", "PASS"), ("SIG-003", "bad signature refused", "FAIL"), ("SEC-002", "replay refused", "PASS"), ("FAN-006", "pull mode", "N/T"), ("SEC-001", "mTLS", "N/T")][:k]
    return st
SCENES = [
 {"id": "title", "title_only": True, "narr": "This is a mock-up of the scenario builder we would create: a drag and drop canvas where you build a consent ecosystem, wire it together, and watch it run. Nothing here is built yet, and all data is synthetic."},
 {"id": "tour", "fn": f_tour, "narr": "The idea is simple. Drag a node from the palette onto the canvas. Describe it in the properties panel. Wire nodes together, where the type of wire says what flows. Then press run, and watch the data and the API calls."},
 {"id": "fid", "fn": f_fid, "narr": "Start with a Data Fiduciary, say a hotel. In its properties you describe the consent itself: the purposes, the data categories for each, whether each is required, retention, and statutory holds. This is the consent definition, and everything downstream is built from it."},
 {"id": "cm", "fn": f_cm, "narr": "Add a Consent Manager, the fiduciary's own. Give it an identity and a domain. The registry appears automatically. Now wire the fiduciary to it. The builder knows the rules, so it only offers wires the protocol allows."},
 {"id": "pr", "fn": f_pr, "narr": "Add a Data Principal and set their choices: grant the required purpose, deny marketing, withdraw after two weeks. Add the principal's own Consent Manager, and wire the principal to it. The two Consent Managers find each other through the registry, with no wire needed."},
 {"id": "sys", "fn": f_sys, "narr": "Now the systems that hold personal data. Add a Data Processor, and Data Stores: the fiduciary's own ERP, and the processor's database. Wire them. Try something wrong, like connecting a Principal to a data store, and the builder refuses, and says which rule it breaks."},
 {"id": "run", "fn": f_run, "narr": "Press run. Consent flows from the fiduciary to the principal through the Consent Managers, and the signed artefact comes back. Data lands in the ERP, and a copy at the processor under an opaque token. Then the principal withdraws, and the erasure travels the same wires, with acknowledgements and a receipt. Every call is logged as it happens."},
 {"id": "inspect", "fn": f_inspect, "narr": "Click any wire to inspect its calls. Here is the one between the two Consent Managers. Every field is tagged: opaque token, protocol metadata, signature, and personal data. On this wire, personal data is zero, and the checks that proved it are listed with their requirement IDs."},
 {"id": "change", "fn": f_change, "narr": "Change a property and see the outcome change. Put an email address in a purpose description, and the request is refused at the first hop. Set the processor to down, and the fiduciary retries, escalates, and honestly reports an incomplete receipt instead of claiming success."},
 {"id": "save", "fn": f_save, "narr": "Save the graph as a scenario file, and share it. Start from presets, then modify them. And replace any node with your own system, by URL or file. The same canvas then becomes a test: your system is judged on the same wires, and you get a per-requirement report."},
 {"id": "close", "items": ["Build a consent ecosystem by dragging and wiring", "Describe consent through properties, and see it flow", "See every API call and what each party can see", "Swap in your own system and run the same scenario as a test"],
  "narr": "That is the scenario builder: describe the parties, wire them, watch the data and the calls, then swap in your own system and test it. Feedback on this mock-up is welcome, before we build."}]
def main():
    tmp = tempfile.mkdtemp(prefix="dpdp-bvideo-", dir=os.environ.get("VIDEO_TMP")); fr = os.path.join(tmp, "frames"); os.makedirs(fr); n, t, k, tl = 0, 0.0, 1, []
    for sc in SCENES:
        cs = bv.cues(sc["narr"]); durs = [max(1.8, len(c.split()) / WPS + 0.3) for c in cs]; tot = sum(durs); t0 = t; el = 0.0; static = sc.get("title_only") or "items" in sc; cache = {}
        if static: sc["img"] = title_img({"id": sc["id"], "items": sc.get("items", [])})
        for c, dur in zip(cs, durs):
            nf = round(dur * FPS)
            for j in range(nf):
                p = min((el + j / FPS) / tot, 0.999)
                if static: key = c; base = sc["img"]
                else: key = (round(p, 3), c); base = None
                if key not in cache:
                    img = sc["img"] if static else scene_img(sc, p); pth = os.path.join(tmp, f"f{k}.png"); k += 1; bv.subtitle(img, c).save(pth); cache[key] = pth
                os.link(cache[key], os.path.join(fr, f"{n:05}.png")); n += 1
            el += nf / FPS; t += nf / FPS
        endimg = sc["img"] if static else scene_img(sc, 0.999); ep = os.path.join(tmp, f"end{k}.png"); k += 1; endimg.save(ep)
        for _ in range(int(0.8 * FPS)): os.link(ep, os.path.join(fr, f"{n:05}.png")); n += 1
        t += int(0.8 * FPS) / FPS; tl.append((sc["id"], t0, t))
    out = os.path.join(HERE, "dpdp-scenario-builder-mockup.mp4")
    subprocess.run(["gst-launch-1.0", "-q", "multifilesrc", f"location={fr}/%05d.png", "index=0", f"caps=image/png,framerate={FPS}/1", "!", "pngdec", "!", "videoconvert", "!", "x264enc", "key-int-max=10", "bitrate=700", "speed-preset=medium", "!", "video/x-h264,profile=high", "!", "mp4mux", "faststart=true", "!", "filesink", f"location={out}"], check=True)
    for a, b, c in tl: print(f"{b:6.1f}-{c:6.1f}s  {a}")
    print(f"total {t:.0f}s -> {out}"); print("frames in", tmp)
if __name__ == "__main__": main()
