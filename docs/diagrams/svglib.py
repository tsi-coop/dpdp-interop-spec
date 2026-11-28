# SPDX-License-Identifier: Apache-2.0
"""Tiny SVG helpers in the style of the TSI TechAdvisory post figures
(light card, coloured pills, dashed lifelines)."""
import html, math

FONT = 'font-family="Helvetica, Arial, \'DejaVu Sans\', sans-serif"'
MONO = 'font-family="\'DejaVu Sans Mono\', Menlo, monospace"'
C = dict(consent="#c97d10", erasure="#149d84", data="#c0397a", slate="#5b6573",
         nidhi="#3b4fd8", kaveri="#8a3fd0", deccan="#149d84", rohan="#e8a33d",
         proc="#2d7f9d", reg="#5b6bd6", ink="#1f2430", mute="#6b7280", line="#b9bec6",
         red="#c0392b", green="#1e8e5a", card="#fbfaf6", edge="#e4dfd0")

def esc(s): return html.escape(str(s), quote=False)

def tw(s, size, bold=False):
    return len(s) * size * (0.60 if bold else 0.53)

class SVG:
    def __init__(self, w, h, bg="#ffffff", frame=True):
        self.w, self.h, self.parts = w, h, []
        if frame:
            self.parts.append(f'<rect x="6" y="6" width="{w-12}" height="{h-12}" rx="18" fill="{bg}" stroke="{C["edge"]}" stroke-width="2"/>')
        else:
            self.parts.append(f'<rect width="{w}" height="{h}" fill="{bg}"/>')
        self.defs = []
        self._mk = {}

    def marker(self, color):
        # arrowheads are drawn as polygons, no markers needed
        return color

    def add(self, s): self.parts.append(s)

    def text(self, x, y, s, size=13, weight="normal", fill=None, anchor="start", italic=False, mono=False, opacity=None):
        fill = fill or C["ink"]
        st = ' font-style="italic"' if italic else ''
        op = f' opacity="{opacity}"' if opacity else ''
        fam = MONO if mono else FONT
        self.add(f'<text x="{x:.1f}" y="{y:.1f}" {fam} font-size="{size}" font-weight="{weight}" fill="{fill}" text-anchor="{anchor}"{st}{op}>{esc(s)}</text>')

    def lines(self, x, y, arr, size=13, lh=1.35, **kw):
        for i, s in enumerate(arr):
            self.text(x, y + i * size * lh, s, size=size, **kw)

    def rect(self, x, y, w, h, r=10, fill="#fff", stroke=None, sw=1.6, dash=None, opacity=None):
        d = f' stroke-dasharray="{dash}"' if dash else ''
        s = f' stroke="{stroke}" stroke-width="{sw}"' if stroke else ''
        o = f' opacity="{opacity}"' if opacity else ''
        self.add(f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{r}" fill="{fill}"{s}{d}{o}/>')

    def pill(self, cx, cy, s, fill, color="#fff", size=12.5, weight="bold", h=None, pad=12, anchor="middle", x=None):
        h = h or size + 11
        w = tw(s, size, weight == "bold") + pad * 2
        x0 = cx - w / 2 if x is None else x
        self.rect(x0, cy - h / 2, w, h, r=h / 2, fill=fill)
        self.text(x0 + w / 2, cy + size * 0.34, s, size=size, weight=weight, fill=color, anchor="middle")
        return w

    def line(self, x1, y1, x2, y2, stroke=None, sw=2, dash=None, opacity=None):
        stroke = stroke or C["line"]
        d = f' stroke-dasharray="{dash}"' if dash else ''
        o = f' opacity="{opacity}"' if opacity else ''
        self.add(f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="{stroke}" stroke-width="{sw}"{d}{o} stroke-linecap="round"/>')

    def head(self, x, y, ang, color, size=11):
        a = math.radians(ang)
        p1 = (x, y)
        p2 = (x - size * math.cos(a) + size * 0.5 * math.sin(a), y - size * math.sin(a) - size * 0.5 * math.cos(a))
        p3 = (x - size * math.cos(a) - size * 0.5 * math.sin(a), y - size * math.sin(a) + size * 0.5 * math.cos(a))
        self.add(f'<polygon points="{p1[0]:.1f},{p1[1]:.1f} {p2[0]:.1f},{p2[1]:.1f} {p3[0]:.1f},{p3[1]:.1f}" fill="{color}"/>')

    def arrow(self, x1, y1, x2, y2, color=None, sw=2.6, dash=None, both=False, head=11, opacity=None):
        color = color or C["slate"]
        ang = math.degrees(math.atan2(y2 - y1, x2 - x1))
        a = math.radians(ang)
        sx, sy = (x1 + head * 0.8 * math.cos(a), y1 + head * 0.8 * math.sin(a)) if both else (x1, y1)
        ex, ey = x2 - head * 0.8 * math.cos(a), y2 - head * 0.8 * math.sin(a)
        self.line(sx, sy, ex, ey, color, sw, dash, opacity)
        self.head(x2, y2, ang, color, head)
        if both: self.head(x1, y1, ang + 180, color, head)

    def poly(self, pts, fill, stroke=None, sw=1.5):
        p = " ".join(f"{x:.1f},{y:.1f}" for x, y in pts)
        s = f' stroke="{stroke}" stroke-width="{sw}"' if stroke else ''
        self.add(f'<polygon points="{p}" fill="{fill}"{s}/>')

    def circle(self, cx, cy, r, fill, stroke=None, sw=1.5):
        s = f' stroke="{stroke}" stroke-width="{sw}"' if stroke else ''
        self.add(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r}" fill="{fill}"{s}/>')

    def title(self, s, sub=None, x=34, y=44):
        self.text(x, y, s, size=22, weight="bold")
        self.line(x, y + 10, x + 120, y + 10, "#38b6e8", 3)
        if sub: self.text(x, y + 32, sub, size=12.5, fill=C["mute"])

    def save(self, path):
        body = "\n".join(self.parts)
        open(path, "w").write(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {self.w} {self.h}" width="{self.w}" height="{self.h}">\n{body}\n</svg>\n')


def sequence(path, title, actors, steps, w=1200, sub=None, legend=True, rowh=60, top=None, notes=None):
    """actors: list of (name, sub, fill, textcolor). steps: tuples, see below.
    ('msg', frm, to, label, color, lane, note, both) lane in None|'sync'|'async'
    ('self', actor, label, color, note)
    ('div', text)"""
    n = len(actors)
    margin = 110
    xs = [margin + i * (w - 2 * margin) / (n - 1) for i in range(n)]
    ix = {a[0]: xs[i] for i, a in enumerate(actors)}
    head_y = 100 if not title else 112
    # compute height
    y = head_y + 56
    pos = []
    for st in steps:
        if st[0] == 'div': pos.append(y + 24); y += 52
        elif st[0] == 'self': pos.append(y); y += rowh + (16 if st[4:5] and st[4] else 0)
        else:
            extra = 18 if (len(st) > 6 and st[6]) else 0
            pos.append(y); y += rowh + extra
    h = int(y + (84 if legend else 30) + (notes_height(notes)))
    s = SVG(w, h)
    if title: s.title(title, sub)
    life_end = y - 8
    for i, a in enumerate(actors):
        s.line(xs[i], head_y + 38, xs[i], life_end, "#b3b7bd", 2, "7 6")
    for i, a in enumerate(actors):
        s.pill(xs[i], head_y, a[0], a[2], a[3], size=14, h=30, pad=16)
        if a[1]: s.text(xs[i], head_y + 28, a[1], size=10.5, fill=C["mute"], anchor="middle", mono=True)
    for st, py in zip(steps, pos):
        if st[0] == 'div':
            s.line(40, py, w - 40, py, "#8a8f98", 1.6, "9 7")
            tx = w / 2
            ww = tw(st[1], 14) + 24
            s.rect(tx - ww / 2, py - 11, ww, 22, r=4, fill="#fff")
            s.text(tx, py + 5, st[1], size=14, italic=True, fill="#5b6573", anchor="middle")
        elif st[0] == 'self':
            _, a, label, color = st[:4]
            note = st[4] if len(st) > 4 else None
            x = ix[a]
            cy = py + 22
            s.rect(x - 7, cy - 16, 14, 32, r=4, fill=color, opacity=0.18)
            right = x < w / 2
            d = 1 if right else -1
            s.line(x + d * 7, cy - 8, x + d * 26, cy - 8, color, 2.4); s.line(x + d * 26, cy - 8, x + d * 26, cy + 8, color, 2.4)
            s.arrow(x + d * 26, cy + 8, x + d * 8, cy + 8, color, 2.4, head=9)
            wpill = tw(label, 12.5, True) + 24
            px = x + 38 if right else x - 38 - wpill
            s.pill(0, cy, label, color, x=px)
            if note:
                nw = tw(note, 11.5) + 12
                s.rect(px + wpill / 2 - nw / 2, cy + 13, nw, 17, r=4, fill="#fff")
                s.text(px + wpill / 2, cy + 26, note, size=11.5, italic=True, fill=C["mute"], anchor="middle")
        else:
            _, a, b, label, color = st[:5]
            lane = st[5] if len(st) > 5 else None
            note = st[6] if len(st) > 6 else None
            both = st[7] if len(st) > 7 else False
            x1, x2 = ix[a], ix[b]
            ay = py + 34
            dash = "10 6" if lane == 'async' else None
            s.arrow(x1 + (6 if x2 > x1 else -6), ay, x2 + (-6 if x2 > x1 else 6), ay, color, 3, dash, both=both)
            mid = (x1 + x2) / 2
            wl = s.pill(mid, ay - 20, label, color)
            if lane:
                tag = "SYNC" if lane == 'sync' else "ASYNC"
                tagw = tw(tag, 9.5, True) + 12
                tx = mid + wl / 2 + 6
                if tx + tagw > max(x1, x2) - 2: tx = mid - wl / 2 - 6 - tagw
                tcol = "#2b6cb0" if lane == 'sync' else "#9b3fb5"
                s.rect(tx, ay - 30, tagw, 17, r=8, fill="#fff", stroke=tcol, sw=1.4)
                s.text(tx + tagw / 2, ay - 18, tag, size=9.5, weight="bold", fill=tcol, anchor="middle")
            if note:
                nw = tw(note, 11.5) + 12
                s.rect(mid - nw / 2, ay + 6, nw, 17, r=4, fill="#fff")
                s.text(mid, ay + 19, note, size=11.5, italic=True, fill=C["mute"], anchor="middle")
    if notes:
        for (nx, ny, nw, nh, lines, col) in notes_abs(notes, y):
            s.rect(nx, ny, nw, nh, r=10, fill="#fff8e8" if col == 'amber' else "#eaf7f3", stroke=C["consent"] if col == 'amber' else C["erasure"], sw=1.4)
            s.lines(nx + 12, ny + 20, lines, size=12, lh=1.35)
    if legend:
        ly = h - 52
        s.line(40, ly, 90, ly, C["slate"], 3); s.head(90, ly, 0, C["slate"]); s.text(98, ly + 4, "sync: answer needed now", size=11.5, fill=C["mute"])
        s.line(280, ly, 330, ly, C["slate"], 3, "10 6"); s.head(330, ly, 0, C["slate"]); s.text(338, ly + 4, "async: durable, ordered delivery", size=11.5, fill=C["mute"])
        s.line(560, ly, 610, ly, C["slate"], 3); s.head(610, ly, 0, C["slate"]); s.text(618, ly + 4, "outside DX (UI, person)", size=11.5, fill=C["mute"])
        s.text(40, ly + 26, "Illustrative. Names and values are examples.", size=11, fill=C["mute"])
    s.save(path)

def notes_height(notes):
    if not notes: return 0
    return max(n[2] for n in notes) + 24

def notes_abs(notes, y):
    out = []
    for (x, w, h, lines, col) in notes:
        out.append((x, y + 4, w, h, lines, col))
    return out
