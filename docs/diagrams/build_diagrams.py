#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Generates the figures used by DPDP-CM-INTEROPERABILITY-SYSTEM-DESIGN.md and DPDP-CM-INTEROPERABILITY-WHITEPAPER.md.
Run:  python3 docs/diagrams/build_diagrams.py   (writes *.svg next to this file)"""
import os, math, sys
sys.path.insert(0, os.path.dirname(__file__))
from svglib import *
OUT = os.path.dirname(os.path.abspath(__file__))
P = lambda n: os.path.join(OUT, n)

ROHAN = ("Rohan", "Data Principal", C["rohan"], "#1f2430")
NIDHI = ("Nidhi CM", "CM-A · role CM", C["nidhi"], "#fff")
KAVERI = ("Kaveri CM", "CM-B relay · role CM", C["kaveri"], "#fff")
DECCAN = ("Deccan Grand Hotels", "fiduciary · role DF", C["deccan"], "#fff")
PROCS = ("CRM · SMS", "processors · role DP", C["proc"], "#fff")

# ---------------------------------------------------------------- sequences
def seq_consent():
    sequence(P("seq-consent.svg"), "Consent: request, decision and delivery over DX channels",
      [ROHAN, NIDHI, KAVERI, DECCAN],
      [('msg', "Deccan Grand Hotels", "Rohan", "1. hotel shows consent notice", C["consent"], None, "purposes, data categories, retention, notice ID"),
       ('msg', "Rohan", "Deccan Grand Hotels", "2. gives handle  rohan@nidhicm", C["consent"]),
       ('msg', "Deccan Grand Hotels", "Kaveri CM", "3. consent request", C["consent"], 'sync', "reply at once: PENDING + request_id"),
       ('self', "Kaveri CM", "4. registry snapshot: Nidhi CM is active", C["reg"]),
       ('msg', "Kaveri CM", "Nidhi CM", "5. forward request", C["consent"], 'sync', "reply at once: PENDING (unknown handles look the same)"),
       ('msg', "Rohan", "Nidhi CM", "6. reviews and approves", C["consent"], None, None, True),
       ('self', "Nidhi CM", "7. signs PCA + GRANTED event", C["consent"]),
       ('msg', "Nidhi CM", "Kaveri CM", "8. signed PCA + event", C["consent"], 'async'),
       ('msg', "Kaveri CM", "Deccan Grand Hotels", "9. delivers, adds relay attestation", C["consent"], 'async'),
       ('self', "Deccan Grand Hotels", "10. verifies offline, stores artefact_id + token", C["consent"])],
      w=1000, sub="Sync where a quick answer is needed; async where the decision must arrive reliably, however long the principal takes.")

def seq_erasure():
    sequence(P("seq-erasure.svg"), "Withdrawal and erasure: from the principal to every processor",
      [ROHAN, NIDHI, KAVERI, DECCAN, PROCS],
      [('div', "two weeks later: Rohan taps Withdraw / Delete"),
       ('msg', "Rohan", "Nidhi CM", "1. withdraws consent", C["erasure"]),
       ('self', "Nidhi CM", "2. signs WITHDRAWN event", C["erasure"]),
       ('msg', "Nidhi CM", "Kaveri CM", "3. erasure directive", C["erasure"], 'sync', "response carries CM-B's relay attestation"),
       ('msg', "Kaveri CM", "Deccan Grand Hotels", "4. directive forwarded", C["erasure"], 'sync', "2xx = accepted; processing stops"),
       ('self', "Deccan Grand Hotels", "5. purge, isolate legal-hold data", C["erasure"]),
       ('msg', "Deccan Grand Hotels", "CRM · SMS", "6. directive (push) or pull queue", C["erasure"], 'async', "carries artefact_id + opaque token only"),
       ('msg', "CRM · SMS", "Deccan Grand Hotels", "7. signed acknowledgements", C["erasure"], 'sync', "what was deleted, what is held by law"),
       ('self', "Deccan Grand Hotels", "8. signs chained receipt", C["erasure"], "COMPLETED · PARTIAL_WITH_LEGAL_HOLD · INCOMPLETE"),
       ('msg', "Deccan Grand Hotels", "Kaveri CM", "9. receipt", C["erasure"], 'async'),
       ('msg', "Kaveri CM", "Nidhi CM", "10. receipt + relay attestation", C["erasure"], 'async'),
       ('msg', "Nidhi CM", "Rohan", "11. confirms: purged vs retained", C["erasure"])],
      w=1120, sub="If a processor is down the receipt says INCOMPLETE, an escalation is raised, and a later chained receipt closes it. Never a false \"completed\".")

def seq_consent_simple():
    sequence(P("seq-consent-simple.svg"), "Consent: the request, the decision, the signed record",
      [ROHAN, NIDHI, KAVERI, DECCAN],
      [('msg', "Deccan Grand Hotels", "Rohan", "1. hotel shows its notice", C["consent"], None, "what data, why, for how long"),
       ('msg', "Rohan", "Deccan Grand Hotels", "2. gives his handle", C["consent"], None, "rohan@nidhicm"),
       ('msg', "Deccan Grand Hotels", "Kaveri CM", "3. asks for his consent", C["consent"]),
       ('msg', "Kaveri CM", "Nidhi CM", "4. passes the request on", C["consent"]),
       ('msg', "Rohan", "Nidhi CM", "5. reviews and approves", C["consent"], None, None, True),
       ('self', "Nidhi CM", "6. signs the consent record", C["consent"]),
       ('msg', "Nidhi CM", "Kaveri CM", "7. sends the signed record back", C["consent"]),
       ('msg', "Kaveri CM", "Deccan Grand Hotels", "8. delivers it, with its own signed note", C["consent"]),
       ('self', "Deccan Grand Hotels", "9. checks it and stores a reference, never the handle", C["consent"])],
      w=1000, sub="Every record is signed. The hotel never learns Rohan's handle.", legend=False)

def seq_erasure_simple():
    sequence(P("seq-erasure-simple.svg"), "Withdrawal and erasure: from Rohan to every processor",
      [ROHAN, NIDHI, KAVERI, DECCAN, PROCS],
      [('div', "later: Rohan withdraws his consent"),
       ('msg', "Rohan", "Nidhi CM", "1. withdraws consent", C["erasure"]),
       ('self', "Nidhi CM", "2. signs the withdrawal", C["erasure"]),
       ('msg', "Nidhi CM", "Kaveri CM", "3. orders erasure", C["erasure"]),
       ('msg', "Kaveri CM", "Deccan Grand Hotels", "4. passes the order on", C["erasure"]),
       ('self', "Deccan Grand Hotels", "5. stops processing, erases, keeps only what the law requires", C["erasure"]),
       ('msg', "Deccan Grand Hotels", "CRM · SMS", "6. tells each processor to erase", C["erasure"]),
       ('msg', "CRM · SMS", "Deccan Grand Hotels", "7. each confirms, signed", C["erasure"], None, "what was deleted, what is held by law"),
       ('self', "Deccan Grand Hotels", "8. signs a receipt", C["erasure"], "purged vs held by law"),
       ('msg', "Deccan Grand Hotels", "Nidhi CM", "9. receipt goes back through Kaveri", C["erasure"]),
       ('msg', "Nidhi CM", "Rohan", "10. shows what was erased and what is kept", C["erasure"])],
      w=1120, sub="If a processor has not confirmed, the receipt says incomplete. It never says complete too early.", legend=False)

def seq_data():
    sequence(P("seq-data.svg"), "The data leg: fiduciary to processor, per record and in bulk",
      [("Fiduciary app", "Deccan CMS", C["deccan"], "#fff"),
       ("Deccan node", "role DF", "#0f7a66", "#fff"),
       ("CRM node", "role DP", "#1f6c88", "#fff"),
       ("CRM app", "processor", C["proc"], "#fff")],
      [('msg', "Fiduciary app", "Deccan node", "1. execute_sync_request", C["data"], None, "Client API · dpdp_ref + payload"),
       ('self', "Deccan node", "2. role check · L1 schema · L2 masking", C["data"]),
       ('msg', "Deccan node", "CRM node", "3. signed call", C["data"], 'sync', "artefact_id · subject_ref · purpose_code"),
       ('self', "CRM node", "4. signature · registry role · L1 · L2", C["data"]),
       ('msg', "CRM node", "CRM app", "5. forwards to responder", C["data"]),
       ('msg', "CRM app", "CRM node", "6. governed reply", C["data"]),
       ('msg', "CRM node", "Fiduciary app", "7. reply, L2 verified at both ends", C["data"], None, "(via Deccan node)"),
       ('div', "bulk files: same contract model, async lane"),
       ('msg', "Fiduciary app", "Deccan node", "8. initiate_transfer (batch)", C["data"]),
       ('msg', "Deccan node", "CRM node", "9. signed package, sequence n, retried", C["data"], 'async'),
       ('self', "CRM node", "10. stored · Received", C["data"]),
       ('msg', "CRM app", "CRM node", "11. collects the batch", C["data"], None, "poll or hook (change C5)")],
      w=1000, sub="No Consent Manager appears here: the role lock keeps personal data off CM nodes.")

# ---------------------------------------------------------------- structure
def node_box(s, x, y, w, h, color, role, name, appline, badge=None, badgecol=None):
    s.rect(x, y, w, h, r=14, fill="#fff", stroke=color, sw=2.4)
    s.rect(x, y, w, 36, r=14, fill=color)
    s.rect(x, y + 20, w, 16, r=0, fill=color)
    s.text(x + w / 2, y + 24, name, size=14.5, weight="bold", fill="#fff", anchor="middle")
    s.text(x + 12, y + 58, f"Node · role {role}", size=11.5, weight="bold", fill=color)
    s.rect(x + 12, y + 70, w - 24, h - 120, r=8, fill="#f4f6f8", stroke="#d5d9df", sw=1.2)
    s.lines(x + 22, y + 92, appline, size=11.5, fill="#333", lh=1.35)
    if badge:
        s.pill(0, y + h - 24, badge, badgecol or color, size=10.5, h=22, x=x + 12)

def fig_architecture():
    s = SVG(1240, 800)
    s.title("The network at a glance", "Role-locked nodes. Trust and channels come from a signed registry. Consent and data travel on different planes.")
    # planes
    s.rect(150, 218, 510, 330, r=18, fill="#fffaf0", stroke=C["consent"], sw=1.6, dash="8 6")
    s.text(168, 242, "CONSENT PLANE  ·  content-blind", size=12.5, weight="bold", fill=C["consent"])
    s.rect(680, 218, 540, 330, r=18, fill="#f1faf8", stroke=C["erasure"], sw=1.6, dash="8 6")
    s.text(698, 242, "DATA PLANE  ·  data contracts, erasure", size=12.5, weight="bold", fill=C["erasure"])
    # registry
    s.rect(430, 100, 380, 70, r=14, fill="#eef0ff", stroke=C["reg"], sw=2.2)
    s.text(620, 128, "Registry operator", size=15, weight="bold", fill=C["reg"], anchor="middle")
    s.text(620, 150, "signed snapshot: role · keys · status of every node", size=12, fill="#444", anchor="middle")
    s.pill(0, 100, "stand-in · not in the message path", "#fff", color=C["reg"], size=10.5, h=22, x=480)
    # principal
    s.pill(62, 396, "Rohan", C["rohan"], "#1f2430", size=14, h=30, pad=16)
    s.text(62, 424, "principal", size=11, fill=C["mute"], anchor="middle")
    # nodes
    bx = [(170, "Nidhi CM", "CM", ["CM app", "CM-A functions", "handles · PCAs · events"], C["nidhi"]),
          (440, "Kaveri CM", "CM", ["CM app", "CM-B relay functions", "relays, never reads data"], C["kaveri"]),
          (722, "Deccan Grand Hotels", "DF", ["Fiduciary app / CMS", "consent records", "customer data"], C["deccan"])]
    for (x, name, role, app, col) in bx:
        node_box(s, x, 262, 190, 270, col, role, name, app + ["", ""], "no data contracts" if role == "CM" else "data contracts", C["red"] if role == "CM" else C["data"])
    procs = [(950, 262, "CRM (processor)", ["Processor app", "holds data under", "contract"]), (950, 400, "SMS (processor)", ["Processor app", "holds data under", "contract"])]
    for (x, y, name, app) in procs:
        s.rect(x, y, 250, 124, r=14, fill="#fff", stroke=C["proc"], sw=2.4)
        s.rect(x, y, 250, 34, r=14, fill=C["proc"]); s.rect(x, y + 20, 250, 14, r=0, fill=C["proc"])
        s.text(x + 125, y + 23, name, size=14, weight="bold", fill="#fff", anchor="middle")
        s.text(x + 12, y + 54, "Node · role DP", size=11.5, weight="bold", fill=C["proc"])
        s.lines(x + 12, y + 74, app, size=11.5, fill="#333")
        s.pill(0, y + 104, "data contracts", C["data"], size=10.5, h=20, x=x + 130)
    # registry dotted lines
    for cx in (265, 535, 817):
        s.arrow(cx, 172, cx, 258, C["reg"], 1.6, "4 5", head=8)
    s.arrow(1075, 172, 1075, 258, C["reg"], 1.6, "4 5", head=8)
    s.line(620, 170, 620, 190, C["reg"], 1.6, "4 5"); s.line(265, 190, 1075, 190, C["reg"], 1.6, "4 5")
    s.text(655, 207, "every node caches the snapshot", size=11, italic=True, fill=C["reg"])
    # links
    s.arrow(100, 396, 168, 396, C["consent"], 3, both=True)
    s.arrow(362, 396, 438, 396, C["consent"], 3.4, both=True)
    s.arrow(632, 396, 720, 396, C["consent"], 3.4, both=True)
    s.pill(400, 376, "CM↔CM", C["consent"], size=10, h=18, pad=7)
    s.pill(676, 376, "relay", C["consent"], size=10, h=18, pad=7)
    s.arrow(914, 320, 948, 320, C["data"], 3, head=10)
    s.arrow(914, 450, 948, 450, C["data"], 3, head=10)
    s.line(914, 320, 914, 450, C["data"], 3)
    s.arrow(948, 350, 916, 350, C["erasure"], 2.4, head=9, dash="6 4")
    s.pill(931, 300, "data", C["data"], size=9.5, h=17, pad=6)
    s.pill(931, 376, "acks", C["erasure"], size=9.5, h=17, pad=6)
    s.text(100, 380, "approves", size=10.5, italic=True, fill=C["mute"])
    # observer
    s.rect(150, 590, 1060, 64, r=14, fill="#f4f6f8", stroke="#9aa3ad", sw=1.6, dash="6 5")
    s.text(680, 618, "Observer: Simulator & Verifier", size=14, weight="bold", fill="#3a4350", anchor="middle")
    s.text(680, 640, "reads every node's audit stream; in test mode plays any missing party; synthetic data and test keys only", size=12, fill="#555", anchor="middle")
    # legend
    ly = 704
    for i, (col, t) in enumerate([(C["consent"], "consent and lifecycle (CM channel; handle used here)"), (C["data"], "data leg (opaque subject_ref, never the handle)"), (C["erasure"], "erasure directives, acknowledgements, receipts")]):
        x0 = 40 + i * 400
        s.line(x0, ly, x0 + 44, ly, col, 3.4); s.head(x0 + 44, ly, 0, col)
        s.text(x0 + 56, ly + 4, t, size=12, fill=C["mute"])
    s.text(40, 752, "Sync and async lanes of the same node carry every arrow. One role per node; the role is fixed at set-up and confirmed by the registry.", size=12, fill=C["mute"])
    s.save(P("fig-architecture.svg"))

def fig_node():
    s = SVG(1200, 680)
    s.title("Inside a node: what the node does and what the role application does")
    # app
    s.rect(34, 130, 260, 400, r=16, fill="#fff", stroke=C["deccan"], sw=2.4)
    s.rect(34, 130, 260, 40, r=16, fill=C["deccan"]); s.rect(34, 154, 260, 16, r=0, fill=C["deccan"])
    s.text(164, 157, "Role application", size=15, weight="bold", fill="#fff", anchor="middle")
    s.lines(54, 200, ["CM app: consent decisions,", "   PCAs, events, principal UI", "Fiduciary app / CMS: records,", "   notices, receipts, legal hold", "Processor app: deletes data,", "   signs acknowledgements"], size=12, fill="#333")
    s.pill(0, 420, "any language", "#eef1f4", color="#444", size=11, h=22, x=54)
    s.pill(0, 450, "talks to its own node only", "#eef1f4", color="#444", size=11, h=22, x=54)
    s.pill(0, 480, "idempotent by business id", "#eef1f4", color="#444", size=11, h=22, x=54)
    # arrows app <-> node
    s.arrow(296, 250, 372, 250, C["slate"], 3, head=10)
    s.text(334, 238, "Client API", size=11.5, weight="bold", anchor="middle", fill="#333")
    s.text(334, 268, "calls out", size=11, italic=True, anchor="middle", fill=C["mute"])
    s.arrow(372, 360, 296, 360, C["slate"], 3, head=10)
    s.text(334, 348, "responder", size=11.5, weight="bold", anchor="middle", fill="#333")
    s.text(334, 378, "sync in", size=11, italic=True, anchor="middle", fill=C["mute"])
    s.arrow(372, 440, 296, 440, C["slate"], 3, head=10, dash="8 5")
    s.text(334, 428, "collect / hook", size=11.5, weight="bold", anchor="middle", fill="#333")
    s.text(334, 458, "async in", size=11, italic=True, anchor="middle", fill=C["mute"])
    # node stack
    s.rect(374, 100, 520, 540, r=18, fill="#f8f9fb", stroke="#3a4350", sw=2.6)
    s.text(634, 130, "Node  (one role, one database)", size=15, weight="bold", anchor="middle")
    layers = [("Role lock", "one immutable role; checked on create, accept, send and receive", "#b4412e", "#fff"),
              ("Service channels", "contracts derived from the profile and the registry", C["reg"], "#fff"),
              ("Governance", "L1 structure · L2 PII · artefact checks (JWS, role, freshness)", C["consent"], "#fff"),
              (None, None, None, None),
              ("Signed peer messages", "per-message signature · nonce · sequence · mTLS", "#3a4350", "#fff"),
              ("Audit and trace", "both ends record every exchange; exportable", C["slate"], "#fff")]
    y = 148
    for name, sub, col, tc in layers:
        if name is None:
            s.rect(396, y, 236, 70, r=10, fill="#e8f1fb", stroke="#2b6cb0", sw=1.8)
            s.text(514, y + 28, "Sync lane", size=13.5, weight="bold", fill="#2b6cb0", anchor="middle")
            s.text(514, y + 50, "answer needed now", size=11.5, fill="#2b6cb0", anchor="middle")
            s.rect(646, y, 236, 70, r=10, fill="#f5eafa", stroke="#9b3fb5", sw=1.8)
            s.text(764, y + 28, "Async lane", size=13.5, weight="bold", fill="#9b3fb5", anchor="middle")
            s.text(764, y + 50, "durable · ordered · retried", size=11.5, fill="#9b3fb5", anchor="middle")
            y += 86
        else:
            s.rect(396, y, 486, 62, r=10, fill=col)
            s.text(412, y + 26, name, size=14, weight="bold", fill=tc)
            s.text(412, y + 46, sub, size=11.5, fill=tc, opacity=0.95)
            y += 76
    # right column
    s.rect(930, 130, 236, 84, r=12, fill="#eef0ff", stroke=C["reg"], sw=2)
    s.text(1048, 160, "Registry client", size=14, weight="bold", fill=C["reg"], anchor="middle")
    s.text(1048, 182, "verify · cache · status at call time", size=11, fill="#444", anchor="middle")
    s.arrow(930, 172, 884, 230, C["reg"], 2.2, head=9)
    s.rect(930, 250, 236, 100, r=12, fill="#fff6ea", stroke=C["consent"], sw=2)
    s.text(1048, 278, "Key custody", size=14, weight="bold", fill=C["consent"], anchor="middle")
    s.lines(1048, 300, ["transport key (node identity)", "artefact keys (sign JWS)"], size=11, fill="#444", anchor="middle")
    s.arrow(930, 310, 884, 330, C["consent"], 2.2, head=9)
    s.rect(930, 370, 236, 84, r=12, fill="#f3fbf5", stroke=C["green"], sw=2)
    s.text(1048, 398, "Artefact library", size=14, weight="bold", fill=C["green"], anchor="middle")
    s.text(1048, 420, "JCS canonical JSON · JWS sign/verify", size=11, fill="#444", anchor="middle")
    s.arrow(930, 410, 884, 340, C["green"], 2.2, head=9)
    s.rect(930, 500, 236, 90, r=12, fill="#fff", stroke="#3a4350", sw=2)
    s.text(1048, 530, "Peer nodes", size=14, weight="bold", anchor="middle")
    s.text(1048, 552, "signed sync calls and", size=11, fill="#444", anchor="middle")
    s.text(1048, 568, "async packages", size=11, fill="#444", anchor="middle")
    s.arrow(884, 546, 930, 546, "#3a4350", 3, both=True, head=10)
    s.text(40, 600, "The node gives the courier, trust, governance and audit. The application keeps every decision about consent and data.", size=12, fill=C["mute"])
    s.save(P("fig-node.svg"))

def fig_channels():
    s = SVG(1240, 620)
    s.title("From pairwise handshakes to \"register once\"")
    names = [("Nidhi CM", C["nidhi"]), ("Kaveri CM", C["kaveri"]), ("Tapti CM", "#b13a8a"), ("Deccan Grand Hotels", C["deccan"]), ("CRM", C["proc"]), ("SMS", C["proc"])]
    def ring(cx, cy, r):
        return [(cx + r * math.cos(math.radians(-90 + i * 60)), cy + r * math.sin(math.radians(-90 + i * 60))) for i in range(6)]
    # left
    s.text(300, 108, "Without a registry: each pair agrees by hand", size=14, weight="bold", fill=C["red"], anchor="middle")
    pts = ring(300, 330, 170)
    for i in range(6):
        for j in range(i + 1, 6):
            s.line(pts[i][0], pts[i][1], pts[j][0], pts[j][1], "#d9a099", 1.8)
    for (x, y), (n, col) in zip(pts, names):
        s.pill(x, y, n, col, size=11.5, h=26, pad=10)
    s.text(300, 560, "15 handshakes for 6 nodes; each new participant", size=12.5, fill=C["mute"], anchor="middle")
    s.text(300, 580, "repeats the work with everyone", size=12.5, fill=C["mute"], anchor="middle")
    s.line(620, 120, 620, 560, "#d8d4c6", 1.6, "6 6")
    # right
    s.text(930, 108, "Proposed: register once, the registry derives the channels", size=14, weight="bold", fill=C["green"], anchor="middle")
    pts2 = ring(930, 330, 190)
    for (x, y) in pts2:
        s.arrow(x, y, 930 + (x - 930) * 0.45 + (0), 330 + (y - 330) * 0.45, C["reg"], 1.4, "4 5", head=7, opacity=0.8)
    allowed = [(0, 1, C["consent"]), (1, 2, C["consent"]), (0, 2, C["consent"]), (1, 3, C["consent"]), (3, 4, C["data"]), (3, 5, C["data"])]
    for i, j, col in allowed:
        s.line(pts2[i][0], pts2[i][1], pts2[j][0], pts2[j][1], col, 3.2)
    s.rect(850, 270, 160, 120, r=14, fill="#eef0ff", stroke=C["reg"], sw=2.4)
    s.text(930, 312, "Registry", size=15, weight="bold", fill=C["reg"], anchor="middle")
    s.text(930, 334, "role · keys · status", size=11, fill="#444", anchor="middle")
    s.text(930, 352, "signed snapshot", size=11, fill="#444", anchor="middle")
    for (x, y), (n, col) in zip(pts2, names):
        s.pill(x, y, n, col, size=11.5, h=26, pad=10)
    s.text(930, 560, "Channels exist only where the role rules allow them:", size=12.5, fill=C["mute"], anchor="middle")
    s.text(930, 580, "CM↔CM, fiduciary→its own CM, fiduciary↔its processors", size=12.5, fill=C["mute"], anchor="middle")
    s.save(P("fig-channels.svg"))

def fig_rolelock():
    s = SVG(1200, 560)
    s.title("Role lock: who may reach whom", "One role per node. The registry, not the caller, says what the role is.")
    cols = ["Other CMs", "Its own CM", "Fiduciaries", "Processors", "Data contracts"]
    rows = [("CM", C["nidhi"], ["yes:relay", "n/a", "yes:its own", "no", "never"]),
            ("Fiduciary", C["deccan"], ["no", "yes:only this one", "yes:sharing only", "yes:its own", "yes:host / receive"]),
            ("Processor", C["proc"], ["no", "no", "yes:those it serves", "n/a", "yes:host / receive"])]
    x0, y0, cw, rh = 230, 150, 188, 84
    for i, c in enumerate(cols):
        s.text(x0 + i * cw + cw / 2, y0 - 12, c, size=13, weight="bold", anchor="middle", fill="#333")
    for r, (name, col, cells) in enumerate(rows):
        y = y0 + r * rh
        s.pill(0, y + rh / 2 - 4, name, col, size=14, h=32, pad=18, x=40)
        for i, cell in enumerate(cells):
            x = x0 + i * cw
            kind, _, txt = cell.partition(":")
            if kind == "yes": f, st, mark, mc = "#e9f7ef", C["green"], "✓", C["green"]
            elif kind in ("no", "never"): f, st, mark, mc = "#fdecea", C["red"], "✕", C["red"]
            else: f, st, mark, mc = "#f2f3f5", "#c8ccd2", "–", "#9aa0a8"
            s.rect(x + 6, y + 4, cw - 12, rh - 12, r=10, fill=f, stroke=st, sw=1.6)
            lab = txt or ("not allowed" if kind == "no" else ("never" if kind == "never" else "n/a"))
            if kind == "never": lab = "never: data content"
            s.text(x + cw / 2, y + 40, mark, size=22, weight="bold", fill=mc, anchor="middle")
            s.text(x + cw / 2, y + 62, lab, size=11, fill="#444", anchor="middle")
    yb = y0 + 3 * rh + 22
    s.rect(40, yb, 1120, 92, r=12, fill="#fff7ee", stroke=C["consent"], sw=1.6)
    s.text(58, yb + 26, "Enforced at four points, on both ends:", size=13, weight="bold", fill=C["consent"])
    for i, t in enumerate(["contract create", "invitation accept", "send (caller node)", "receive (receiver node)"]):
        s.pill(0, yb + 58, t, C["consent"], size=11.5, h=26, x=58 + i * 210)
    s.text(900, yb + 62, "plus a no-PII guard on every CM contract", size=11.5, italic=True, fill=C["mute"])
    s.save(P("fig-rolelock.svg"))

def fig_holds():
    s = SVG(1200, 560)
    s.title("What each node holds, and never holds")
    cards = [("CM node", C["nidhi"], ["principals and handles", "handle → token mapping", "PCAs, consent events, denials", "receipts, relay attestations", "audit trail"], ["fiduciary-held personal data content", "data contracts", "customer records"]),
             ("Fiduciary node", C["deccan"], ["customer data (own systems)", "PCA copies, token binding", "receipts, processor acks", "data-contract audit"], ["the handle outside the consent", "CM-to-CM relay traffic"]),
             ("Processor node", C["proc"], ["data received under contract", "erasure directives", "its own signed acks"], ["PCAs and notices", "handles", "any CM connection"])]
    for i, (name, col, holds, never) in enumerate(cards):
        x = 40 + i * 380
        s.rect(x, 100, 350, 370, r=16, fill="#fff", stroke=col, sw=2.4)
        s.rect(x, 100, 350, 40, r=16, fill=col); s.rect(x, 124, 350, 16, r=0, fill=col)
        s.text(x + 175, 127, name, size=15, weight="bold", fill="#fff", anchor="middle")
        s.text(x + 18, 168, "HOLDS", size=11.5, weight="bold", fill=C["green"])
        for k, t in enumerate(holds):
            s.text(x + 18, 192 + k * 24, "✓  " + t, size=12.5, fill="#333")
        s.text(x + 18, 330, "NEVER HOLDS", size=11.5, weight="bold", fill=C["red"])
        for k, t in enumerate(never):
            s.text(x + 18, 354 + k * 24, "✕  " + t, size=12.5, fill="#333")
    s.rect(40, 490, 1120, 46, r=12, fill="#fdf1f6", stroke=C["data"], sw=1.6)
    s.text(600, 519, "On the data leg the subject is an opaque subject_ref. The handle stays on the CM channel, so processors cannot correlate a person.", size=12.5, fill="#444", anchor="middle")
    s.save(P("fig-holds.svg"))

def fig_lanes():
    s = SVG(1200, 470)
    s.title("Two lanes, one rule of thumb")
    for i, (name, col, sub, items) in enumerate([
        ("SYNC lane", "#2b6cb0", "an answer is needed now", ["submit and forward a consent request", "erasure directive with relay attestation", "pull the pending erasure list", "a per-record data call", "status check"]),
        ("ASYNC lane", "#9b3fb5", "must arrive eventually, in order, with evidence", ["consent decision: PCA, event, denial", "lifecycle events (ordered)", "push erasure directive to a processor", "receipts back down the chain", "bulk data files"])]):
        x = 40 + i * 570
        s.rect(x, 100, 550, 300, r=16, fill="#fff", stroke=col, sw=2.4)
        s.rect(x, 100, 550, 44, r=16, fill=col); s.rect(x, 126, 550, 18, r=0, fill=col)
        s.text(x + 20, 130, name, size=16, weight="bold", fill="#fff")
        s.text(x + 530, 130, sub, size=12, fill="#fff", anchor="end")
        for k, t in enumerate(items):
            s.circle(x + 28, 180 + k * 40, 5, col)
            s.text(x + 44, 185 + k * 40, t, size=13.5, fill="#333")
    s.text(40, 430, "Sync: held connection, default 10 s, one call. Async: staged, signed, sequenced, retried with backoff, recorded on both ends.", size=12.5, fill=C["mute"])
    s.save(P("fig-lanes.svg"))

def fig_phases():
    s = SVG(1240, 420)
    s.title("Phasing: the first slice proves the data leg and the erasure leg")
    ph = [("0", "Agree design", "validation spikes · profile and peer protocol drafted · no code", "#8a94a0"),
          ("1", "Fiduciary + processor", "role lock · profile channels · artefact layer · erasure + data leg on real nodes", C["deccan"]),
          ("2", "CMs and registry", "handle resolution · consent flow · relay attestation · add a CM, no fiduciary change", C["nidhi"]),
          ("3", "Prove it", "attested return paths · two fiduciaries · simulated vs real traces", C["consent"]),
          ("4", "Harden and publish", "mTLS · key custody · second implementation · spec rewrite", C["kaveri"])]
    x = 34
    for i, (n, t, d, col) in enumerate(ph):
        w = 232
        s.poly([(x, 120), (x + w - 22, 120), (x + w, 160), (x + w - 22, 200), (x, 200), (x + 22 if i else x, 160)], col)
        s.text(x + (44 if i else 26), 168, f"{n}  {t}", size=14, weight="bold", fill="#fff")
        s.rect(x + 6, 214, w - 30, 120, r=10, fill="#fff", stroke=col, sw=1.6)
        words = d.split(" · ")
        for k, wd in enumerate(words):
            s.text(x + 16, 242 + k * 24, "· " + wd, size=11.5, fill="#333")
        x += w
    s.text(40, 380, "Each phase ends with a stated exit test. Nothing is changed in the spec or in DX Node until the design review gate is passed.", size=12.5, fill=C["mute"])
    s.save(P("fig-phases.svg"))

def fig_testworld():
    s = SVG(1240, 560)
    s.title("One scenario, two worlds, one comparison")
    # builder
    s.rect(40, 110, 340, 250, r=16, fill="#fff", stroke=C["nidhi"], sw=2.4)
    s.rect(40, 110, 340, 40, r=16, fill=C["nidhi"]); s.rect(40, 134, 340, 16, r=0, fill=C["nidhi"])
    s.text(210, 137, "Simulator", size=15, weight="bold", fill="#fff", anchor="middle")
    s.lines(60, 182, ["reference actors play the parties", "set the data and inject faults", "step, inspect, export the run", "party view: who holds what"], size=12.5, fill="#333", lh=1.5)
    s.pill(0, 332, "simulated · self-hosted", "#eef1ff", color=C["nidhi"], size=11, h=22, x=60)
    # network
    s.rect(860, 110, 340, 250, r=16, fill="#fff", stroke=C["deccan"], sw=2.4)
    s.rect(860, 110, 340, 40, r=16, fill=C["deccan"]); s.rect(860, 134, 340, 16, r=0, fill=C["deccan"])
    s.text(1030, 137, "Real node network", size=15, weight="bold", fill="#fff", anchor="middle")
    s.lines(880, 182, ["real nodes, real signatures", "registry-derived channels", "your own system plugs in", "audit streams exported"], size=12.5, fill="#333", lh=1.5)
    s.pill(0, 332, "real · self-hosted · test keys", "#e9f7f3", color=C["deccan"], size=11, h=22, x=880)
    # scenario in middle
    s.rect(470, 130, 300, 90, r=14, fill="#fff8e8", stroke=C["consent"], sw=2.2)
    s.text(620, 164, "Scenario file", size=15, weight="bold", fill=C["consent"], anchor="middle")
    s.text(620, 188, "steps · data · faults · expected results", size=11.5, fill="#444", anchor="middle")
    s.text(620, 206, "requirement IDs", size=11.5, fill="#444", anchor="middle")
    s.arrow(470, 175, 384, 200, C["consent"], 2.6, head=10)
    s.arrow(770, 175, 856, 200, C["consent"], 2.6, head=10)
    # traces
    s.rect(470, 290, 300, 70, r=14, fill="#fff", stroke="#3a4350", sw=2.2)
    s.text(620, 322, "Trace comparison", size=15, weight="bold", anchor="middle")
    s.text(620, 344, "same steps, same artefacts, same outcome?", size=11.5, fill="#444", anchor="middle")
    s.arrow(384, 330, 466, 326, C["nidhi"], 2.6, head=10)
    s.arrow(856, 330, 774, 326, C["deccan"], 2.6, head=10)
    # verifier
    s.rect(40, 410, 1160, 100, r=16, fill="#f4f6f8", stroke="#9aa3ad", sw=1.8, dash="7 5")
    s.text(60, 440, "Verifier", size=15, weight="bold", fill="#3a4350")
    s.text(60, 464, "conformance vectors check every signed artefact offline; behaviour scenarios drive a system under test; a per-requirement report", size=12.5, fill="#444")
    s.text(60, 486, "PASS · FAIL · NOT TESTABLE EXTERNALLY · NOT COVERED YET. No total score, no \"compliant\" verdict: a pass is not a certification.", size=12.5, fill="#444")
    s.arrow(620, 362, 620, 408, "#9aa3ad", 2, head=9, dash="5 4")
    s.save(P("fig-testworld.svg"))

def fig_problem():
    s = SVG(1240, 430)
    s.title("The problem in one picture: consent and data are both split across parties")
    # the two planes, colour coded as in the network figure: consent (orange) and data (teal)
    s.rect(20, 78, 565, 314, r=16, fill="#fffaf0", stroke=C["consent"], sw=1.6, dash="8 6")
    s.text(36, 100, "CONSENT PLANE  ·  who agreed to what", size=12.5, weight="bold", fill=C["consent"])
    s.rect(700, 78, 520, 314, r=16, fill="#f1faf8", stroke=C["erasure"], sw=1.6, dash="8 6")
    s.text(716, 100, "DATA PLANE  ·  personal data and erasure", size=12.5, weight="bold", fill=C["erasure"])
    # Rohan
    s.pill(80, 250, "Rohan", C["rohan"], "#1f2430", size=14, h=30, pad=16)
    parties = [(300, 150, "Nidhi CM", C["nidhi"]), (470, 330, "Kaveri CM", C["kaveri"]), (640, 240, "Hotel (fiduciary)", C["deccan"]), (1000, 140, "SMS processor", C["proc"]), (1000, 250, "CRM processor", C["proc"]), (1000, 360, "Analytics processor", C["proc"])]
    for x, y, n, c in parties:
        s.pill(x, y, n, c, size=13, h=30, pad=14)
    s.arrow(110, 240, 250, 160, C["consent"], 2.4, head=9, both=True)
    s.arrow(325, 170, 440, 312, C["red"], 2.4, head=9, both=True, dash="3 5")
    s.arrow(520, 322, 590, 262, C["consent"], 2.4, head=9, both=True)
    s.text(345, 235, "?", size=26, weight="bold", fill=C["red"])
    s.text(255, 265, "how do two CMs talk?", size=11.5, italic=True, fill=C["red"])
    for y in (140, 250, 360):
        s.arrow(730, 240, 920, y, C["erasure"], 2.4, head=9)
    s.text(790, 170, "data copies", size=11.5, italic=True, fill=C["erasure"])
    s.text(790, 330, "who deleted what?", size=11.5, italic=True, fill=C["red"])
    s.text(40, 410, "Many CMs, many fiduciaries, many processors: without a shared channel each pair integrates alone, and withdrawal cannot be proved end to end.", size=12.5, fill=C["mute"])
    s.save(P("fig-problem.svg"))

def fig_fourcorner():
    s = SVG(1200, 470)
    s.title("The four-corner model", "Four parties sit at the four corners. Each end talks only to its own access point.")
    L, R, T, B = 250, 950, 150, 340
    corners = [(L, T, "Rohan", "Corner 1: Data Principal", C["rohan"], "#1f2430"),
               (L, B, "Nidhi CM (CM-A)", "Corner 2: Rohan's access point", C["nidhi"], "#fff"),
               (R, B, "Kaveri CM (CM-B)", "Corner 3: the hotel's access point", C["kaveri"], "#fff"),
               (R, T, "Hotel", "Corner 4: Data Fiduciary", C["deccan"], "#fff")]
    # no direct link across the top
    s.line(L + 100, T, R - 100, T, "#b9bec6", 2, dash="4 6")
    s.text(600, T - 12, "no direct link between the two ends", size=12, italic=True, anchor="middle", fill=C["mute"])
    # registry in the middle, dashed to the two access points
    s.rect(480, 218, 240, 54, r=12, fill="#eef3fb", stroke=C["reg"], sw=1.6)
    s.text(600, 242, "Signed registry", size=14, weight="bold", anchor="middle", fill=C["reg"])
    s.text(600, 262, "not in the message path", size=11.5, anchor="middle", fill=C["mute"])
    s.arrow(500, 272, L + 90, B - 36, C["reg"], 1.8, dash="5 4", head=8)
    s.arrow(700, 272, R - 90, B - 36, C["reg"], 1.8, dash="5 4", head=8)
    # connections
    s.arrow(L, T + 38, L, B - 38, C["consent"], 2.6, head=10, both=True)
    s.arrow(R, T + 38, R, B - 38, C["consent"], 2.6, head=10, both=True)
    s.arrow(L + 110, B, R - 110, B, C["consent"], 3.2, head=11, both=True)
    s.text(L + 14, 250, "own CM", size=11, italic=True, fill=C["mute"])
    s.text(R - 14, 250, "own CM", size=11, italic=True, anchor="end", fill=C["mute"])
    s.text(600, B - 12, "access points exchange messages directly", size=12.5, weight="bold", anchor="middle", fill=C["consent"])
    for x, y, n, sub, col, fg in corners:
        s.rect(x - 105, y - 36, 210, 72, r=14, fill=col)
        s.text(x, y - 4, n, size=15, weight="bold", anchor="middle", fill=fg)
        s.text(x, y + 18, sub, size=11, anchor="middle", fill=fg)
    s.text(40, 420, "Consent plane only. Consent Managers carry consent, never personal data.", size=12.5, fill=C["mute"])
    s.text(40, 442, "The data leg between the hotel and its processors is direct, node to node, and is not part of the four corners.", size=12.5, fill=C["mute"])
    s.save(P("fig-fourcorner.svg"))

if __name__ == "__main__":
    for f in (seq_consent, seq_erasure, seq_consent_simple, seq_erasure_simple, seq_data, fig_architecture, fig_node, fig_channels, fig_rolelock, fig_holds, fig_lanes, fig_phases, fig_testworld, fig_problem, fig_fourcorner):
        f()
    print("done")
