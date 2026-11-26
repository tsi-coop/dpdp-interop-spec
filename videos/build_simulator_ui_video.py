#!/usr/bin/env python3
"""Mock-up video of the proposed FUNCTIONAL simulator UI (docs/SIMULATOR-VERIFIER-SPEC.md). Nothing here is built yet.
Silent, subtitles burned in. Reuses helpers from build_video.py.   python3 videos/build_simulator_ui_video.py"""
import json, math, os, subprocess, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_video as bv
from PIL import Image, ImageDraw
HERE = bv.HERE; W, H, FPS, WPS = bv.W, bv.H, bv.FPS, 3.0
BG, FG, DIM, ACC, OK, WARN, BOX, BAD, LINE = "#0b1220", "#e2e8f0", "#94a3b8", "#38bdf8", "#4ade80", "#fbbf24", "#162033", "#f87171", "#2b3a55"
TEAL, PURPLE = "#2dd4bf", "#c4b5fd"
f = lambda s, b=False: bv.font("DejaVuSans-Bold.ttf" if b else "DejaVuSans.ttf", s)
m = lambda s: bv.font("DejaVuSansMono.ttf", s)
REQ = [r["id"] for r in json.load(open(os.path.join(HERE, "..", "spec", "requirements.json")))]
LANES = ["Principal", "CM-A Nidhi", "CM-B Kaveri", "Fiduciary", "CRM", "SMS"]; LX = [95, 220, 345, 470, 595, 720]
COL = {"ok": OK, "bad": BAD, "retry": WARN, "int": "#64748b"}
S01 = [(3, 2, "consent request", "ok"), (2, 1, "forwarded via registry", "ok"), (1, 0, "notice + purposes", "ok"), (0, 1, "grant KYC, deny marketing", "ok"), (1, 2, "signed PCA", "ok"), (2, 3, "PCA delivered", "ok"),
       (3, 4, "store(token)", "ok"), (3, 5, "store(token)", "ok"), (0, 1, "withdraw consent", "ok"), (1, 2, "erasure directive", "ok"),
       (2, 3, "directive + attestation", "ok"), (3, 4, "POST /erasure", "ok"), (4, 3, "signed ack", "ok"), (3, 5, "POST /erasure", "ok"),
       (5, 3, "signed ack", "ok"), (3, 2, "signed receipt", "ok"), (2, 1, "receipt relayed", "ok")]
NARR = ["Fiduciary asks its CM for consent: purposes and tokens only", "CM-B resolves the Principal's CM through the registry and forwards", "Principal's CM shows the notice and purposes", "Principal grants KYC and denies marketing",
        "CM-A issues a signed Portable Consent Artefact", "CM-B delivers the PCA to the fiduciary", "Fiduciary stores data at the CRM under an opaque token", "...and at the SMS gateway, same token",
        "Two weeks later the Principal withdraws", "CM-A sends the erasure directive, one hop", "CM-B relays it with a signed attestation", "Fiduciary orders the CRM to erase",
        "CRM returns a signed acknowledgement", "Fiduciary orders the SMS gateway to erase", "SMS returns a signed acknowledgement", "Fiduciary signs the erasure receipt", "Receipt returns to the Principal's CM"]

def chip(d, x, y, t, col, sz=12):
    w = d.textlength(t, font=f(sz, True)) + 14; d.rounded_rectangle((x, y, x + w, y + sz + 8), 9, outline=col, width=1); d.text((x + 7, y + 4), t, font=f(sz, True), fill=col); return x + w + 6
def wrapd(d, t, ft, w): return bv.wrap(d, t, ft, w)

def frame(d, scenario, msgs, n, sel=None, tab="Narration", hl=None, play=True, strip=None, banner=True, nar=None):
    d.rectangle((0, 0, W, 44), fill="#0f1a2e"); d.text((18, 22), "DPDP Interop Simulator", font=f(18, True), fill=FG, anchor="lm")
    x = 280
    for t in (f"Scenario: {scenario} ▾", "Data ▾", "World ▾", "Faults ▾", "Export"):
        w = d.textlength(t, font=f(14)) + 24; d.rounded_rectangle((x, 9, x + w, 35), 7, fill=BOX, outline=LINE); d.text((x + 12, 22), t, font=f(14), fill=FG, anchor="lm"); x += w + 10
    if banner:
        d.rectangle((0, 44, W, 68), fill="#3b2f0a"); d.text((18, 56), "⚠ Demonstrator: plaintext HTTP, test keys, synthetic data, heuristic PII guard. MOCK-UP: not built yet.", font=f(13), fill=WARN, anchor="lm")
    d.text((40, 84), "Sequence diagram (every arrow is a real message)", font=f(13), fill=DIM)
    for nm, xx in zip(LANES, LX):
        tw = d.textlength(nm, font=f(13, True)) + 16; d.rounded_rectangle((xx - tw / 2, 100, xx + tw / 2, 124), 12, fill=BOX, outline=LINE); d.text((xx, 112), nm, font=f(13, True), fill=FG, anchor="mm")
        d.line((xx, 128, xx, 566), fill="#1b2840", width=2)
    sp = 435 / len(msgs); sp = min(sp, 29); y = 146
    for i, (a, b, lab, st) in enumerate(msgs):
        if i >= n: break
        cur = i == n - 1; c = COL[st]; w = 4 if cur else 2
        if i == sel: d.rounded_rectangle((36, y - 14, 762, y + 13), 6, outline=ACC, width=2)
        if a == b: d.text((LX[a] + 10, y), "↻ " + lab, font=f(12, cur), fill=c, anchor="lm")
        else:
            x0, x1 = LX[a], LX[b]; sg = 1 if x1 > x0 else -1
            if st == "bad": d.line((x0, y, (x0 + x1) / 2, y), fill=c, width=w); d.text(((x0 + x1) / 2, y), "✗", font=f(18, True), fill=c, anchor="mm")
            else:
                d.line((x0, y, x1 - sg * 9, y), fill=c, width=w); d.polygon([(x1, y), (x1 - sg * 11, y - 5), (x1 - sg * 11, y + 5)], fill=c)
            d.text(((x0 + x1) / 2, y - 10), lab, font=f(12, cur), fill=FG if cur else "#9fb0c8", anchor="mm")
        d.text((26, y), str(i + 1), font=f(11), fill=DIM, anchor="mm"); y += sp
    # right panel
    d.rounded_rectangle((780, 78, W - 24, 566), 10, fill="#0e1729", outline=LINE)
    x = 794
    for t in ("Narration", "Inspector", "Party view", "Coverage"):
        w = d.textlength(t, font=f(14, t == tab)) + 22; d.rounded_rectangle((x, 88, x + w, 114), 7, fill=BOX if t == tab else "#0e1729", outline=ACC if t == tab else LINE)
        d.text((x + 11, 101), t, font=f(14, t == tab), fill=ACC if t == tab else DIM, anchor="lm"); x += w + 6
    # bottom bar
    d.rectangle((0, 580, W, 640), fill="#0f1a2e"); x = 24
    for t in ("prev", "play" if not play else "pause", "next"):
        d.rounded_rectangle((x, 592, x + 40, 628), 8, fill=BOX, outline=LINE); cx = x + 20
        if t == "play": d.polygon([(cx - 6, 600), (cx - 6, 620), (cx + 8, 610)], fill=FG)
        elif t == "pause": d.rectangle((cx - 7, 600, cx - 2, 620), fill=FG); d.rectangle((cx + 2, 600, cx + 7, 620), fill=FG)
        elif t == "prev": d.rectangle((cx - 8, 600, cx - 6, 620), fill=FG); d.polygon([(cx + 8, 600), (cx + 8, 620), (cx - 5, 610)], fill=FG)
        else: d.rectangle((cx + 6, 600, cx + 8, 620), fill=FG); d.polygon([(cx - 8, 600), (cx - 8, 620), (cx + 5, 610)], fill=FG)
        x += 48
    d.text((x + 6, 610), "1x", font=f(14), fill=DIM, anchor="lm"); tl = (x + 50, 900); d.line((tl[0], 610, tl[1], 610), fill=LINE, width=6)
    tot = max(len(msgs), 1); d.line((tl[0], 610, tl[0] + (tl[1] - tl[0]) * n / tot, 610), fill=ACC, width=6); d.ellipse((tl[0] + (tl[1] - tl[0]) * n / tot - 8, 602, tl[0] + (tl[1] - tl[0]) * n / tot + 8, 618), fill=FG)
    d.text((tl[1] + 14, 610), f"step {min(n, tot)}/{tot}", font=f(13), fill=DIM, anchor="lm")
    if strip: d.text((W - 24, 610), strip, font=f(13, True), fill=OK, anchor="rm")
    return

def panel_narr(d, n, msgs, hl=None):
    y = 130
    d.text((800, y), "What is happening", font=f(15, True), fill=FG); y += 30
    for i in range(max(0, n - 4), n):
        c = FG if i == n - 1 else "#7e8ea8"
        for l in wrapd(d, f"{i + 1}. " + NARR[i] if i < len(NARR) else f"{i + 1}. {msgs[i][2]}", f(14, i == n - 1), 420): d.text((800, y), l, font=f(14, i == n - 1), fill=c); y += 21
        y += 8
    if n: chip(d, 800, 520, "spec §5.1  FLO-001 .. FLO-004", ACC)

def panel_inspector(d, data):
    y = 128
    for ln in data:
        if ln.startswith("## "): d.text((800, y), ln[3:], font=f(14, True), fill=ACC); y += 24; continue
        col = FG
        if "VALID" in ln or "✓" in ln: col = OK
        if "✗" in ln or "REFUSED" in ln: col = BAD
        if ln.startswith("  "): col = "#b7c4d9" if col == FG else col
        d.text((800, y), ln, font=m(13), fill=col); y += 20

def panel_party(d, cols, strip):
    cw = 146
    for i, (title, rows) in enumerate(cols):
        x = 794 + i * (cw + 6); d.rounded_rectangle((x, 126, x + cw, 500), 8, fill=BOX, outline=LINE); d.text((x + cw / 2, 144), title, font=f(14, True), fill=FG, anchor="mm"); y = 168
        for t, k in rows:
            col = {"pii": BAD, "tok": PURPLE, "meta": DIM, "sig": TEAL, "zero": OK}[k]
            ls = wrapd(d, t, m(11), cw - 14)
            for l in ls: d.text((x + 8, y), l, font=m(11), fill=col); y += 15
            lab = {"pii": "personal data", "tok": "opaque token", "meta": "protocol metadata", "sig": "signature", "zero": "none held"}[k]
            d.text((x + 8, y), "· " + lab, font=f(10), fill=col); y += 22
    x = 794
    for t, c in (("personal data", BAD), ("opaque token", PURPLE), ("protocol", DIM), ("signature", TEAL)): x = chip(d, x, 510, t, c, 11)
    for i, l in enumerate(wrapd(d, strip, f(12), 430)): d.text((794, 536 + 16 * i), l, font=f(12), fill=OK)

def scene_img(sc, state):
    im = Image.new("RGB", (W, H), BG); d = ImageDraw.Draw(im); kind = sc["kind"]
    msgs = sc.get("msgs", S01); n = state.get("n", len(msgs)); tab = sc.get("tab", "Narration")
    frame(d, sc.get("scn", "S01 Standard consent and withdrawal"), msgs, n, sc.get("sel"), tab, strip=sc.get("strip"), play=state.get("play", True))
    if kind == "narr": panel_narr(d, n, msgs)
    elif kind == "inspector": panel_inspector(d, sc["lines"])
    elif kind == "party": panel_party(d, sc["cols"], sc["strip2"])
    elif kind == "editor":
        d.text((800, 128), "Data editor  |  preset: Leaky ▾", font=f(14, True), fill=FG)
        y = 154
        for ln in sc["lines"]:
            col = BAD if "rohan.test@" in ln else FG; d.text((800, y), ln, font=m(12), fill=col); y += 18
        d.rounded_rectangle((794, 346, W - 38, 436), 8, fill="#2a1216", outline=BAD, width=2)
        for i, ln in enumerate(sc["resp"]): d.text((808, 358 + 20 * i), ln, font=m(13), fill=BAD if i == 0 else FG)
        d.text((800, 448), "Schema-aware: edits validate live against schemas/", font=f(12), fill=DIM)
        d.rounded_rectangle((800, 482, 940, 512), 8, outline=ACC, width=2); d.text((870, 497), "Send ▶", font=f(14, True), fill=ACC, anchor="mm")
        d.rounded_rectangle((950, 482, 1130, 512), 8, outline=DIM, width=1); d.text((1040, 497), "Send raw (edit JSON)", font=f(13), fill=DIM, anchor="mm")
    elif kind == "plugins":
        d.text((800, 128), "Processors in this world", font=f(15, True), fill=FG)
        for i, (nm, beh, extra) in enumerate(sc["procs"]):
            y = 160 + i * 58; d.rounded_rectangle((794, y, W - 38, y + 46), 8, fill=BOX, outline=LINE); d.text((808, y + 23), nm, font=f(14, True), fill=FG, anchor="lm")
            d.rounded_rectangle((900, y + 8, 1100, y + 38), 7, outline=WARN if beh != "good" else OK, width=2); d.text((910, y + 23), beh + " ▾", font=f(14), fill=WARN if beh != "good" else OK, anchor="lm")
            d.text((1108, y + 23), extra, font=f(11), fill=DIM, anchor="lm")
        y = 160 + len(sc["procs"]) * 58 + 8
        d.text((800, y), "+ Add processor", font=f(14, True), fill=ACC); d.text((800, y + 26), "by URL:  https://crm.acme.example", font=m(12), fill=FG); d.text((800, y + 46), "by file: my_processor.py (sandboxed)", font=m(12), fill=FG)
        for i, ln in enumerate(sc.get("verdict", [])): d.text((800, 520 + 20 * i), ln, font=m(12), fill=BAD if i == 0 else FG)
        if sc.get("dd"):
            d.rounded_rectangle((900, 214, 1100, 214 + 22 * len(sc["dd"]) + 8), 6, fill="#0b1220", outline=ACC)
            for j, t in enumerate(sc["dd"]): d.text((912, 230 + 22 * j), t, font=f(13, t == sc["ddsel"]), fill=ACC if t == sc["ddsel"] else FG, anchor="lm")

    elif kind == "faults":
        d.text((800, 128), "Fault panel", font=f(15, True), fill=FG); x = 800; y = 158
        for t, on in sc["btns"]:
            w = d.textlength(t, font=f(13)) + 20
            if x + w > W - 40: x = 800; y += 36
            d.rounded_rectangle((x, y, x + w, y + 28), 8, fill="#3b2f0a" if on else BOX, outline=WARN if on else LINE, width=2 if on else 1); d.text((x + 10, y + 14), t, font=f(13), fill=WARN if on else FG, anchor="lm"); x += w + 8
        y = 260; d.text((800, y), "Receipt chain for this erasure", font=f(14, True), fill=FG)
        for i, (t, c) in enumerate(sc["chain"][: state.get("rc", len(sc["chain"]))]):
            yy = y + 34 + i * 84; d.rounded_rectangle((800, yy, W - 38, yy + 68), 8, fill=BOX, outline=c, width=2)
            for j, l in enumerate(t): d.text((814, yy + 14 + 19 * j), l, font=m(12), fill=c if j == 0 else FG)
    elif kind == "coverage":
        d.text((800, 128), "Requirement coverage (48)", font=f(15, True), fill=FG)
        stt = sc["status"]; cols = 6
        for i, rid in enumerate(REQ):
            x = 800 + (i % cols) * 72; y = 156 + (i // cols) * 34; s = stt.get(rid, "none"); c = {"ok": OK, "ref": TEAL, "none": "#475569", "sim": "#475569"}[s]
            d.rounded_rectangle((x, y, x + 66, y + 28), 6, fill="#102a1c" if s == "ok" else ("#0f2b2b" if s == "ref" else "#111a2b"), outline=c, width=2 if s in ("ok", "ref") else 1)
            d.text((x + 33, y + 14), rid, font=m(11), fill=c if s != "sim" else "#64748b", anchor="mm")
        x = 800
        for t, c in (("exercised", OK), ("refused as expected", TEAL), ("not exercised", "#94a3b8")): x = chip(d, x, 450, t, c, 11)
        d.text((800, 485), sc.get("cnt", ""), font=f(13), fill=FG); d.text((800, 508), "Never says 'compliant' or 'certified'.", font=f(12), fill=WARN)
    elif kind == "tour":
        notes = [(262, 22, "1", "Pick scenario and data"), (400, 100, "2", "Live diagram of real messages"), (1244, 100, "3", "Evidence panel: inspector, party view, coverage"), (500, 600, "4", "Play, step, rewind"), (1262, 56, "5", "Always-on honesty banner")]
        for x, y, nn, t in notes:
            d.ellipse((x - 14, y - 14, x + 14, y + 14), fill=WARN); d.text((x, y), nn, font=f(15, True), fill="#111", anchor="mm")
        for i, (x, y, nn, t) in enumerate(notes):
            d.ellipse((60, 660 + 0, 60, 660), fill=BG)
        tx = 40
        d.rounded_rectangle((20, 646, W - 20, 690), 8, fill="#020617", outline=LINE); xx = 34
        for x, y, nn, t in notes:
            d.ellipse((xx, 658, xx + 20, 678), fill=WARN); d.text((xx + 10, 668), nn, font=f(12, True), fill="#111", anchor="mm"); d.text((xx + 26, 668), t, font=f(12), fill=FG, anchor="lm"); xx += d.textlength(t, font=f(12)) + 50
        panel_narr(d, n, msgs)
    elif kind == "title":
        d.rectangle((0, 0, W, H), fill=BG); d.text((W // 2, 230), sc["title"], font=f(52, True), fill=FG, anchor="mm"); d.text((W // 2, 310), sc["sub"], font=f(28), fill=ACC, anchor="mm"); d.text((W // 2, 440), sc["tag"], font=f(21), fill=WARN, anchor="mm")
    elif kind == "close":
        d.rectangle((0, 0, W, H), fill=BG); d.text((60, 40), sc["title"], font=f(40, True), fill=FG); d.line((60, 100, 300, 100), fill=ACC, width=4); y = 150
        for it in sc["items"]:
            ls = wrapd(d, it, f(30), 1100); d.ellipse((64, y + 12, 78, y + 26), fill=ACC)
            for l in ls: d.text((100, y), l, font=f(30), fill=FG); y += 40
            y += 24
    if kind not in ("title", "close"): d.text((24, 700), "dpdp-interop-spec  |  MOCK-UP of the proposed simulator: not built yet  |  synthetic data", font=f(14), fill="#64748b")
    else: d.text((60, 698), "dpdp-interop-spec  |  MOCK-UP: not built yet", font=f(15), fill="#64748b")
    return im

LEAKY = ["POST /dpdp/v1/consent/request", "{", '  "fiduciary_id": "IN-DF-DECCAN-8821",', '  "handle": "rohan@nidhicm.example.in",', '  "purposes": [{', '    "id": "kyc",', '    "description": "Verify ID, mail rohan.test@example.in",', '    "categories": ["identity"],', '    "retention_days": 365 }]', "}"]
FAULT_MSGS = [(3, 4, "POST /erasure", "ok"), (4, 3, "signed ack", "ok"), (3, 5, "POST /erasure", "bad"), (3, 5, "retry 1 (backoff)", "retry"), (3, 5, "retry 2 (backoff)", "retry"), (3, 3, "ERR_PROCESSOR_UNREACHABLE", "int"),
              (3, 2, "receipt seq 1: INCOMPLETE", "retry"), (3, 5, "retry after recovery", "ok"), (5, 3, "signed ack", "ok"), (3, 2, "receipt seq 2: PARTIAL_WITH_LEGAL_HOLD", "ok")]
PL_MSGS = [(3, 4, "POST /erasure", "ok"), (4, 3, "signed ack", "ok"), (3, 5, "POST /erasure", "ok"), (5, 3, "plain status: not signed", "bad")]
SCENES = [
 {"id": "title", "kind": "title", "title": "The Functional Simulator", "sub": "What it would look like in use", "tag": "MOCK-UP  |  nothing here is built yet  |  all data is synthetic", "n": 0,
  "narr": "This is a mock-up of the functional simulator we have specified: an app you open in a browser and click through. Nothing here is built yet. It shows what you would see."},
 {"id": "tour", "kind": "tour", "anim": (0, 6), "narr": "One screen. Pick a scenario and data at the top. The live sequence diagram on the left shows real messages. On the right, an evidence panel. Playback controls at the bottom, and an honesty banner that is always on."},
 {"id": "play", "kind": "narr", "anim": (0, 17), "narr": "Press play. A consent request is forwarded, the Principal grants one purpose and denies another, and a signed artefact is issued. The fiduciary stores data at processors under an opaque token. Two weeks later the Principal withdraws, and the erasure fans out, with signed acknowledgements and a signed receipt."},
 {"id": "inspect", "kind": "inspector", "sel": 4, "anim": (5, 5), "tab": "Inspector", "msgs": S01, "strip": "step 5/17 selected",
  "lines": ["## Message 5: CM-A → CM-B", "POST /dpdp/v1/consent/artefact", "  X-Request-ID: 7c1e4b2a-…-91f3", "  X-Timestamp: 2026-11-24T10:02:11Z", "## Decoded JWS", "  typ: dpdp-pca+jwt   alg: EdDSA   kid: nidhi-1", "  iss: https://nidhicm.example.in", "  sub_token: tok_8f3a91…   (opaque)", "  purposes: kyc ✓  marketing ✗", "  exp: 2027-11-24", "## Checks", "  ✓ signature VALID (JWKS of nidhicm.example.in)", "  ✓ schema pca-payload", "  ✓ no personal data in payload", "  rules: SIG-001  SIG-003  PRI-002", "[copy as curl]   [copy JSON]"],
  "narr": "Click any arrow and the inspector opens. Headers, the decoded signed token, who signed it, and the checks it passed, with the requirement IDs. You can copy it as a curl command and replay it against your own system."},
 {"id": "party", "kind": "party", "anim": (8, 8), "tab": "Party view", "strip": "CM-A personal fields: 0", 
  "cols": [("CM-A Nidhi", [("rohan@nidhicm…", "meta"), ("PCA + events", "sig"), ("tok_8f3a91", "tok"), ("no name, email, phone", "zero")]), ("Fiduciary", [("Rohan K., email, phone", "pii"), ("tok_8f3a91", "tok"), ("PCA", "sig")]), ("CRM", [("tok_8f3a91", "tok"), ("email, phone copy", "pii")])],
  "strip2": "Observed in this run: CM-A holds 0 personal-data content fields (identity and consent records only). CM-B holds 0 consent records. Heuristic, not a guarantee.",
  "narr": "The party view is the data-blindness demo. Choose who to look at, or compare side by side. The Consent Manager holds a handle, signed artefacts and an opaque token, and none of the fiduciary's personal data content. The fiduciary holds the person's data. The processor holds it only under the token. Anything personal that shows up at a Consent Manager is flagged in red."},
 {"id": "editor", "kind": "editor", "msgs": [(3, 2, "consent request", "bad")], "anim": (1, 1), "tab": "Inspector", "scn": "S06 Data blindness", "strip": "refused at the first hop",
  "lines": LEAKY, "resp": ["400  ERR_PII_IN_PAYLOAD", "rule: BLD-001  (spec 3.3)", "payload appears to contain personal data", "nothing was forwarded to CM-A"],
  "narr": "Now try to break it. Choose the Leaky preset, or type your own: here an email address inside a purpose description. Send it, and the protocol refuses at the first hop, with the error code, the rule, and nothing forwarded. Every preset is editable, and every edit is validated live against the schemas."},
 {"id": "plugin", "kind": "plugins", "msgs": PL_MSGS, "anim": (1, 4), "tab": "Inspector", "scn": "S04 Erasure with legal hold", "strip": "SMS: unsigned-ack",
  "procs": [("CRM", "good", "built-in"), ("SMS", "unsigned-ack", "built-in"), ("Acme billing", "URL", "external")], "dd": ["good", "slow", "flaky", "down", "no-ack", "bad-ack-token", "bad-ack-signature", "unsigned-ack", "leaky"], "ddsel": "unsigned-ack",
  "verdict": ["✗ FAN-005: ack not signed per §4.3", "  fiduciary cannot treat this as deleted", "  receipt shows SMS as UNCONFIRMED"],
  "narr": "Processors are pluggable. Pick a built-in behaviour for each: good, slow, flaky, down, or deliberately wrong, such as an acknowledgement that is not signed. Or add your own, by URL or as a sandboxed file. Run again, and the simulator judges your processor's answers, rule by rule."},
 {"id": "faults", "kind": "faults", "msgs": FAULT_MSGS, "anim": (1, 10), "tab": "Inspector", "scn": "S05 Processor unreachable", "strip": "SMS down, then recovered",
  "btns": [("delay", False), ("drop request", False), ("drop response", False), ("duplicate", False), ("replay", False), ("skew clock +400s", False), ("SMS down ●", True), ("suspend CM", False)],
  "chain": [(["receipt seq 1", "INCOMPLETE_PROCESSOR_UNCONFIRMED", "SMS: UNCONFIRMED   prev: none"], WARN), (["receipt seq 2  (chained)", "PARTIAL_WITH_LEGAL_HOLD", "prev_receipt_sha256: 9b4c…e1   SMS: acked"], OK)],
  "narr": "Faults are buttons. Take the SMS gateway down, and watch the fiduciary retry with backoff, escalate, and honestly report an incomplete receipt. Bring it back, and a second receipt, chained to the first, closes the case. The same panel can delay, drop, duplicate or replay a message, skew a clock, or suspend a Consent Manager."},
 {"id": "coverage", "kind": "coverage", "anim": (17, 17), "tab": "Coverage", "strip": "coverage updated",
  "status": {**{r: "ok" for r in ("PRI-001", "PRI-002", "PRI-003", "PRI-004", "DIR-005", "DIR-007", "BLD-001", "PCA-001", "SIG-001", "SIG-002", "EVT-001", "FLO-001", "FLO-002", "FLO-003", "ERQ-001", "HLD-001", "FAN-001", "FAN-002", "FAN-004", "FAN-005", "RCP-001", "RCP-002", "RCP-003", "RLY-001", "RLY-002", "RLY-003")}, **{r: "ref" for r in ("SIG-003", "SIG-004", "SEC-002", "SEC-003", "DIR-004", "FAN-003")}, "SEC-001": "sim"},
  "cnt": "Illustrative: 26 exercised, 6 refused as expected, 16 not exercised.",
  "narr": "A coverage panel tracks which of the forty-eight requirements this run exercised, which were refused as expected, and which are not covered. Export the run as a file, and a colleague can open and replay it offline. The same engine, with your own system in place of one of ours, becomes the verification kit."},
 {"id": "close", "kind": "close", "title": "What this gives people", "items": ["See the protocol work, with real signed messages", "Edit the data and watch what each party can and cannot see", "Break it on purpose, and see which rule fires", "Plug in a processor, then run the same scenarios as a test"],
  "narr": "That is the experience: see it work, change the data, break it on purpose, then plug in your own system and run the same scenarios as a test. Feedback on this mock-up is welcome, before we build it."},
]
def state_at(sc, p):
    a = sc.get("anim")
    if sc["kind"] in ("title", "close"): return {"n": 0}
    if not a: return {"n": len(sc.get("msgs", S01))}
    lo, hi = a; n = lo if lo == hi else min(hi, lo + int(p * (hi - lo + 1)))
    st = {"n": max(n, 1)} if sc["kind"] != "tour" else {"n": min(max(n * 3, 1), 17)}
    if sc["kind"] == "faults": st["rc"] = 0 if n < 7 else (1 if n < 10 else 2)
    st["play"] = n < hi
    return st
def main():
    tmp = tempfile.mkdtemp(prefix="dpdp-uivideo-", dir=os.environ.get("VIDEO_TMP")); fr = os.path.join(tmp, "frames"); os.makedirs(fr); n, t, k, tl = 0, 0.0, 1, []
    for sc in SCENES:
        cs = bv.cues(sc["narr"]); durs = [max(1.8, len(c.split()) / WPS + 0.3) for c in cs]; tot = sum(durs); t0 = t; el = 0.0; cache = {}
        for c, dur in zip(cs, durs):
            nf = round(dur * FPS)
            for j in range(nf):
                p = (el + j / FPS) / tot; st = state_at(sc, min(p, 0.999)); key = (json.dumps(st, sort_keys=True), c)
                if key not in cache:
                    p_ = os.path.join(tmp, f"f{k}.png"); k += 1; bv.subtitle(scene_img(sc, st), c).save(p_); cache[key] = p_
                os.link(cache[key], os.path.join(fr, f"{n:05}.png")); n += 1
            el += nf / FPS; t += nf / FPS
        endp = os.path.join(tmp, f"end{k}.png"); k += 1; scene_img(sc, state_at(sc, 0.999)).save(endp)
        for _ in range(int(0.8 * FPS)): os.link(endp, os.path.join(fr, f"{n:05}.png")); n += 1
        t += int(0.8 * FPS) / FPS; tl.append((sc["id"], t0, t))
    out = os.path.join(HERE, "dpdp-simulator-ui-mockup.mp4")
    subprocess.run(["gst-launch-1.0", "-q", "multifilesrc", f"location={fr}/%05d.png", "index=0", f"caps=image/png,framerate={FPS}/1", "!", "pngdec", "!", "videoconvert", "!", "x264enc", "key-int-max=10", "bitrate=700", "speed-preset=medium", "!", "video/x-h264,profile=high", "!", "mp4mux", "faststart=true", "!", "filesink", f"location={out}"], check=True)
    for a, b, c in tl: print(f"{b:6.1f}-{c:6.1f}s  {a}")
    print(f"total {t:.0f}s -> {out}"); print("frames in", tmp)
if __name__ == "__main__": main()
