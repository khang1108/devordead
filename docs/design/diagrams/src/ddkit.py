"""Small SVG kit for the DevOrDead design diagrams.

Each diagram is hand-placed on a 4px grid and follows the diagram-design skill
(profile `devordead`, system fonts for offline use). This module only turns
explicit coordinates into markup and reports rule breaches; it does not lay out.
"""

from __future__ import annotations

import html
import math
from dataclasses import dataclass, field

# Profile `devordead` (light) — ~/.diagram-design/profiles/devordead.md
PAPER = "#F6F7F8"
INK = "#111418"
MUTED = "#4B5260"
SOFT = "#57606F"
RULE_SOLID = "#C5CBD4"
ACCENT = "#C42B20"
LINK = "#1B6B94"
WHITE = "#ffffff"


def ink(a: float) -> str:
    return f"rgba(17,20,24,{a})"


ACCENT_TINT = "rgba(196,43,32,0.08)"

# Font source: system (the HTML document must work offline).
SANS = "'Geist', system-ui, 'Segoe UI', Roboto, 'Noto Sans', Arial, sans-serif"
MONO = "'Geist Mono', ui-monospace, SFMono-Regular, Menlo, Consolas, 'DejaVu Sans Mono', monospace"
SERIF = "'Instrument Serif', 'Noto Serif', Georgia, serif"

KINDS = {
    # fill, stroke, dash
    "backend": (WHITE, INK, None),
    "focal": (ACCENT_TINT, ACCENT, None),
    "store": (ink(0.05), MUTED, None),
    "external": (ink(0.03), ink(0.30), None),
    "input": ("rgba(75,82,96,0.10)", SOFT, None),
    "ref": (ink(0.02), ink(0.30), "4,3"),
    "optional": (ink(0.02), ink(0.20), "4,3"),
    "security": ("rgba(196,43,32,0.05)", "rgba(196,43,32,0.50)", "4,4"),
}


def e(s: str) -> str:
    return html.escape(s, quote=True)


def label_w(text: str, size: float = 8, track: float = 0.06, mono: bool = True) -> int:
    per = (0.62 if mono else 0.60) * size + track * size
    w = len(text) * per + 10
    return int(math.ceil(w / 2) * 2)


@dataclass
class Node:
    id: str
    x: int
    y: int
    w: int
    h: int
    name: str
    sub: str | None = None
    kind: str = "backend"
    shape: str = "box"  # box | state | oval | diamond | start | end
    tag: str | None = None

    @property
    def rect(self):
        return (self.x, self.y, self.x + self.w, self.y + self.h)


@dataclass
class Edge:
    a: str
    b: str
    pts: list
    label: str | None = None
    lab: tuple | None = None  # (segment index, side, t)
    cards: tuple | None = None
    arrow: bool = False
    color: str = "muted"  # muted | accent | link
    dashed: bool = False
    card_side: tuple = (1, 1)
    hops: list = field(default_factory=list)
    title: str | None = None  # plain-language relation for the interactive list
    free: bool = False  # sequence messages: endpoints sit on lifelines, not boxes


class Diagram:
    def __init__(self, slug, title, desc, width, height, eyebrow, legend=None, oy=0):
        self.oy = oy
        self.slug, self.title, self.desc = slug, title, desc
        self.width, self.height, self.eyebrow = width, height, eyebrow
        self.legend = legend or []
        self.zones: list = []
        self.nodes: dict[str, Node] = {}
        self.edges: list[Edge] = []
        self.extra_back: list[str] = []  # drawn after zones, before edges
        self.extra_front: list[str] = []  # drawn after nodes
        self.masks: list = []  # (rect, owner) for checks
        self.problems: list[str] = []

    # ---- declarations -------------------------------------------------
    def zone(self, x, y, w, h, title):
        self.zones.append((x, y, w, h, title))

    def node(self, id, x, y, w, h, name, sub=None, kind="backend", shape="box", tag=None):
        self.nodes[id] = Node(id, x, y, w, h, name, sub, kind, shape, tag)
        return self.nodes[id]

    def edge(self, a, b, pts, label=None, lab=None, cards=None, **kw):
        ed = Edge(a, b, [tuple(p) for p in pts], label, lab, cards, **kw)
        self.edges.append(ed)
        return ed

    # ---- geometry helpers ---------------------------------------------
    @staticmethod
    def segs(pts):
        return list(zip(pts, pts[1:]))

    def _auto_hops(self):
        for i, ei in enumerate(self.edges):
            for ej in self.edges[:i]:
                for (p, q) in self.segs(ei.pts):
                    for (r, s) in self.segs(ej.pts):
                        hit = _cross(p, q, r, s)
                        if not hit:
                            continue
                        # bridge the later edge on its horizontal segment
                        if p[1] == q[1]:
                            ei.hops.append(hit)
                        elif r[1] == s[1]:
                            ej.hops.append(hit)

    def _path(self, ed: Edge) -> str:
        pts = ed.pts
        out = [f"M {pts[0][0]},{pts[0][1]}"]
        cur = pts[0]
        for i in range(1, len(pts)):
            p = pts[i]
            nxt = pts[i + 1] if i + 1 < len(pts) else None
            r = 0
            if nxt:
                l1 = abs(p[0] - cur[0]) + abs(p[1] - cur[1])
                l2 = abs(nxt[0] - p[0]) + abs(nxt[1] - p[1])
                r = min(8, l1 / 2, l2 / 2)
            d_in = _dir(cur, p)
            end = (p[0] - d_in[0] * r, p[1] - d_in[1] * r)
            # hops on this horizontal run
            if cur[1] == p[1]:
                lo, hi = sorted((cur[0], end[0]))
                hs = sorted([h for h in ed.hops if h[1] == p[1] and lo + 6 < h[0] < hi - 6], key=lambda h: h[0] * d_in[0])
                for h in hs:
                    x0 = h[0] - 5 * d_in[0]
                    x1 = h[0] + 5 * d_in[0]
                    sweep = 1 if d_in[0] > 0 else 0
                    out.append(f"L {x0},{p[1]} A 5,5 0 0 {sweep} {x1},{p[1]}")
            out.append(f"L {_f(end[0])},{_f(end[1])}")
            if nxt:
                d_out = _dir(p, nxt)
                out.append(f"Q {p[0]},{p[1]} {_f(p[0] + d_out[0] * r)},{_f(p[1] + d_out[1] * r)}")
            cur = p
        return " ".join(out)

    def _label_rect(self, ed: Edge):
        text = ed.label.upper()
        w, h = label_w(text), 12
        segs = self.segs(ed.pts)
        if ed.lab:
            idx, side, t = (list(ed.lab) + [0.5])[:3]
        else:
            idx = max(range(len(segs)), key=lambda k: abs(segs[k][1][0] - segs[k][0][0]) + abs(segs[k][1][1] - segs[k][0][1]))
            side, t = None, 0.5
        (p, q) = segs[idx]
        horiz = p[1] == q[1]
        if side is None:
            side = "above" if horiz else "right"
        cx = p[0] + (q[0] - p[0]) * t
        cy = p[1] + (q[1] - p[1]) * t
        gap = 8
        if side == "above":
            rx, ry = cx - w / 2, cy - gap - h
        elif side == "below":
            rx, ry = cx - w / 2, cy + gap
        elif side == "right":
            rx, ry = cx + gap, cy - h / 2
        else:
            rx, ry = cx - gap - w, cy - h / 2
        rx, ry = _g(rx), _g(ry)
        return text, (rx, ry, rx + w, ry + h)

    def _card(self, pt, nxt, text, side):
        d = _dir(pt, nxt)
        w = int(len(text) * 6.4 + 4)
        h = 12
        if d[1] == 0:  # horizontal run: card above (side=1) or below (side=-1)
            x = pt[0] + 5 if d[0] > 0 else pt[0] - 5 - w
            y = pt[1] - 3 - h if side > 0 else pt[1] + 3
        else:  # vertical run: card right (side=1) or left (side=-1)
            x = pt[0] + 4 if side > 0 else pt[0] - 4 - w
            y = pt[1] + 4 if d[1] > 0 else pt[1] - 4 - h
        return (x, y, x + w, y + h)

    # ---- rendering ------------------------------------------------------
    def svg(self) -> str:
        self._auto_hops()
        s = self.slug
        W, H = self.width, self.height
        o = [
            f'<svg viewBox="0 {self.oy} {W} {H - self.oy}" xmlns="http://www.w3.org/2000/svg" role="img" '
            f'aria-labelledby="{s}-title {s}-desc" data-diagram="{s}">',
            f'<title id="{s}-title">{e(self.title)}</title>',
            f'<desc id="{s}-desc">{e(self.desc)}</desc>',
            "<defs>",
            f'<marker id="{s}-arrow" markerWidth="8" markerHeight="6" refX="7" refY="3" orient="auto"><polygon points="0 0, 8 3, 0 6" fill="{MUTED}"/></marker>',
            f'<marker id="{s}-arrow-accent" markerWidth="8" markerHeight="6" refX="7" refY="3" orient="auto"><polygon points="0 0, 8 3, 0 6" fill="{ACCENT}"/></marker>',
            f'<marker id="{s}-arrow-link" markerWidth="8" markerHeight="6" refX="7" refY="3" orient="auto"><polygon points="0 0, 8 3, 0 6" fill="{LINK}"/></marker>',
            f'<marker id="{s}-arrow-open" markerWidth="8" markerHeight="6" refX="7" refY="3" orient="auto"><polyline points="0 0, 8 3, 0 6" fill="none" stroke="{MUTED}" stroke-width="1.2"/></marker>',
            "</defs>",
            f'<rect x="0" y="{self.oy}" width="{W}" height="{H - self.oy}" fill="{PAPER}"/>',
        ]
        # zones
        for (x, y, w, h, title) in self.zones:
            t = title.upper()
            lw = label_w(t, 7, 0.14)
            o.append(f'<g class="dd-zone"><rect x="{x}" y="{y}" width="{w}" height="{h}" rx="8" fill="{ink(0.02)}" stroke="{ink(0.10)}" stroke-width="0.8"/>'
                     f'<rect x="{x + 12}" y="{y + 4}" width="{lw}" height="12" rx="2" fill="{PAPER}"/>'
                     f'<text x="{x + 12 + lw / 2}" y="{y + 13}" fill="{SOFT}" font-size="7" font-family="{e(MONO)}" text-anchor="middle" letter-spacing="0.14em">{e(t)}</text></g>')
        o.extend(self.extra_back)
        # edges
        colors = {"muted": MUTED, "accent": ACCENT, "link": LINK}
        for i, ed in enumerate(self.edges):
            c = colors[ed.color]
            marker = ""
            if ed.arrow:
                mid = {"muted": "arrow", "accent": "arrow-accent", "link": "arrow-link", "open": "arrow-open"}[ed.arrow if isinstance(ed.arrow, str) else ed.color]
                marker = f' marker-end="url(#{s}-{mid})"'
            dash = ' stroke-dasharray="4,3"' if ed.dashed else ""
            o.append(f'<g class="dd-edge" data-edge="{i}" data-a="{ed.a}" data-b="{ed.b}"><path d="{self._path(ed)}" fill="none" stroke="{c}" stroke-width="1.2"{dash}{marker}/></g>')
        # labels and cardinalities (after edges, before nodes)
        for i, ed in enumerate(self.edges):
            parts = []
            if ed.label:
                text, (x0, y0, x1, y1) = self._label_rect(ed)
                self.masks.append(((x0, y0, x1, y1), i, "label"))
                parts.append(f'<rect x="{x0}" y="{y0}" width="{x1 - x0}" height="{y1 - y0}" rx="2" fill="{PAPER}"/>'
                             f'<text x="{(x0 + x1) / 2}" y="{y0 + 9}" fill="{SOFT}" font-size="8" font-family="{e(MONO)}" text-anchor="middle" letter-spacing="0.06em">{e(text)}</text>')
            if ed.cards:
                for (pt, nx, text) in ((ed.pts[0], ed.pts[1], ed.cards[0]), (ed.pts[-1], ed.pts[-2], ed.cards[1])):
                    if text:
                        parts.append(crow(pt, _dir(pt, nx), text, colors[ed.color]))
            if parts:
                o.append(f'<g class="dd-label" data-edge="{i}" data-a="{ed.a}" data-b="{ed.b}">' + "".join(parts) + "</g>")
        # nodes
        for n in self.nodes.values():
            o.append(self._node(n))
        o.extend(self.extra_front)
        # legend strip
        if self.legend:
            ly = H - 36
            o.append(f'<line x1="24" y1="{ly - 12}" x2="{W - 24}" y2="{ly - 12}" stroke="{ink(0.10)}" stroke-width="0.8"/>')
            o.append(f'<text x="24" y="{ly + 8}" fill="{MUTED}" font-size="8" font-family="{e(MONO)}" letter-spacing="0.14em">CHÚ GIẢI</text>')
            x = 100
            for item in self.legend:
                o.append(_legend_item(item, x, ly + 4, s))
                x += item.get("w", 180)
        o.append("</svg>")
        return "\n".join(o)

    def _node(self, n: Node) -> str:
        fill, stroke, dash = KINDS[n.kind]
        d = f' stroke-dasharray="{dash}"' if dash else ""
        cx = n.x + n.w / 2
        cy = n.y + n.h / 2
        g = [f'<g class="dd-node" data-node="{n.id}">']
        if n.shape == "start":
            g.append(f'<circle cx="{cx}" cy="{cy}" r="6" fill="{INK}"/>')
        elif n.shape == "end":
            g.append(f'<circle cx="{cx}" cy="{cy}" r="8" fill="{PAPER}" stroke="{INK}" stroke-width="1.2"/><circle cx="{cx}" cy="{cy}" r="5" fill="{INK}"/>')
        elif n.shape == "diamond":
            pts = f"{cx},{n.y} {n.x + n.w},{cy} {cx},{n.y + n.h} {n.x},{cy}"
            g.append(f'<polygon points="{pts}" fill="{PAPER}"/><polygon points="{pts}" fill="{fill}" stroke="{stroke}" stroke-width="1"{d}/>')
        else:
            rx = {"box": 6, "state": 8, "oval": 20}[n.shape]
            g.append(f'<rect x="{n.x}" y="{n.y}" width="{n.w}" height="{n.h}" rx="{rx}" fill="{PAPER}"/>'
                     f'<rect x="{n.x}" y="{n.y}" width="{n.w}" height="{n.h}" rx="{rx}" fill="{fill}" stroke="{stroke}" stroke-width="1"{d}/>')
        if n.shape in ("start", "end"):
            g.append("</g>")
            return "".join(g)
        ty = cy + 4
        if n.tag:
            tw = label_w(n.tag, 7, 0.08)
            g.append(f'<rect x="{n.x + 8}" y="{n.y + 6}" width="{tw}" height="12" rx="2" fill="none" stroke="{_alpha(stroke, 0.4)}" stroke-width="0.8"/>'
                     f'<text x="{n.x + 8 + tw / 2}" y="{n.y + 15}" fill="{SOFT}" font-size="7" font-family="{e(MONO)}" text-anchor="middle" letter-spacing="0.08em">{e(n.tag)}</text>')
        if n.sub:
            ty = cy
            g.append(f'<text x="{cx}" y="{cy + 14}" fill="{MUTED}" font-size="9" font-family="{e(MONO)}" text-anchor="middle">{e(n.sub)}</text>')
        if n.tag and n.sub:
            ty = cy + 2
        g.append(f'<text x="{cx}" y="{ty}" fill="{INK}" font-size="12" font-weight="600" font-family="{e(SANS)}" text-anchor="middle">{e(n.name)}</text>')
        g.append("</g>")
        return "".join(g)

    # ---- checks -------------------------------------------------------------
    def check(self) -> list[str]:
        P = self.problems
        nodes = self.nodes
        for i, ed in enumerate(self.edges):
            tag = f"edge {i} {ed.a}->{ed.b}"
            if ed.cards:
                for (p, q) in (self.segs(ed.pts)[0], self.segs(ed.pts)[-1]):
                    if abs(p[0] - q[0]) + abs(p[1] - q[1]) < (48 if len(ed.pts) == 2 else 30):
                        P.append(f"{tag}: end segment {p}->{q} too short for cardinality glyphs")
            for (p, q) in self.segs(ed.pts):
                if p[0] != q[0] and p[1] != q[1]:
                    P.append(f"{tag}: diagonal {p}->{q}")
            for pt, nid, nxt in (() if ed.free else ((ed.pts[0], ed.a, ed.pts[1]), (ed.pts[-1], ed.b, ed.pts[-2]))):
                n = nodes.get(nid)
                if not n or n.shape in ("start", "end", "lifeline"):
                    continue
                x0, y0, x1, y1 = n.rect
                if n.shape == "diamond":
                    continue
                on_v = pt[0] in (x0, x1) and y0 + 8 <= pt[1] <= y1 - 8
                on_h = pt[1] in (y0, y1) and x0 + 8 <= pt[0] <= x1 - 8
                if not (on_v or on_h):
                    P.append(f"{tag}: port {pt} not on a side of {nid} (>=8 from corner)")
                elif on_v and nxt[1] != pt[1]:
                    P.append(f"{tag}: port {pt} leaves side of {nid} non-perpendicular")
                elif on_h and nxt[0] != pt[0]:
                    P.append(f"{tag}: port {pt} leaves top/bottom of {nid} non-perpendicular")
            # transit behind other boxes
            for (p, q) in self.segs(ed.pts):
                for n in nodes.values():
                    if n.id in (ed.a, ed.b) and not ed.free:
                        continue
                    if _seg_hits_rect(p, q, n.rect, 1):
                        P.append(f"{tag}: passes behind {n.id}")
        # overlaps between edges (collinear within 12px)
        for i, ei in enumerate(self.edges):
            for j in range(i):
                ej = self.edges[j]
                for (p, q) in self.segs(ei.pts):
                    for (r, s) in self.segs(ej.pts):
                        if _parallel_close(p, q, r, s, 10):
                            P.append(f"edges {j} & {i}: parallel segments closer than 10px ({p}->{q} / {r}->{s})")
        # masks vs nodes, masks vs masks, masks vs strokes
        for (m, i, kind) in self.masks:
            for n in nodes.values():
                if _overlap(m, n.rect, 0):
                    P.append(f"{kind} of edge {i}: overlaps node {n.id}")
            for (m2, j, k2) in self.masks:
                if (m2, j, k2) is not (m, i, kind) and (j, k2, m2) != (i, kind, m) and _overlap(m, m2, 1) and id(m) < id(m2):
                    P.append(f"{kind} of edge {i} overlaps {k2} of edge {j}")
            for j, ej in enumerate(self.edges):
                gap = 5 if j == i else 2
                for (p, q) in self.segs(ej.pts):
                    if _seg_hits_rect(p, q, m, -gap + 0.0001) or _seg_hits_rect(p, q, (m[0] - gap, m[1] - gap, m[2] + gap, m[3] + gap), 0):
                        if kind == "card" and j == i:
                            continue
                        P.append(f"{kind} of edge {i}: too close to edge {j} segment {p}->{q}")
                        break
            if m[0] < 0 or m[1] < self.oy or m[2] > self.width or m[3] > self.height:
                P.append(f"{kind} of edge {i}: outside viewBox")
        for n in nodes.values():
            if n.shape in ("box", "state", "oval"):
                need = len(n.name) * 0.60 * 12 + 12
                if need > n.w:
                    P.append(f"node {n.id}: name '{n.name}' needs ~{need:.0f}px > {n.w}")
            if n.sub and len(n.sub) * 0.62 * 9 + 12 > n.w:
                P.append(f"node {n.id}: sub '{n.sub}' too wide")
            for v in (n.x, n.y, n.w, n.h):
                if v % 4:
                    P.append(f"node {n.id}: off 4px grid ({n.x},{n.y},{n.w},{n.h})")
                    break
            if n.rect[2] > self.width or n.rect[3] > self.height:
                P.append(f"node {n.id}: outside viewBox")
        ids = list(nodes)
        for a in range(len(ids)):
            for b in range(a):
                if _overlap(nodes[ids[a]].rect, nodes[ids[b]].rect, 0):
                    P.append(f"nodes {ids[a]} and {ids[b]} overlap")
        return P

    def relations(self):
        out = []
        for ed in self.edges:
            a, b = self.nodes[ed.a].name if ed.a in self.nodes else ed.a, self.nodes[ed.b].name if ed.b in self.nodes else ed.b
            card = f" ({ed.cards[0]} — {ed.cards[1]})" if ed.cards else ""
            out.append({"a": ed.a, "b": ed.b, "text": ed.title or f"{a}{card} {('→ ' if ed.arrow else '— ')}{b}" + (f": {ed.label.lower()}" if ed.label else "")})
        return out


def _legend_item(item, x, y, slug):
    k = item["kind"]
    t = e(item["text"])
    if k == "edge":
        dash = ' stroke-dasharray="4,3"' if item.get("dashed") else ""
        c = {"muted": MUTED, "accent": ACCENT, "link": LINK}[item.get("color", "muted")]
        mk = f' marker-end="url(#{slug}-arrow{"" if item.get("color", "muted") == "muted" else "-" + item["color"]})"' if item.get("arrow") else ""
        sym = f'<line x1="{x}" y1="{y}" x2="{x + 24}" y2="{y}" stroke="{c}" stroke-width="1.2"{dash}{mk}/>'
        tx = x + 32
    elif k == "card":
        sym = f'<line x1="{x}" y1="{y}" x2="{x + 32}" y2="{y}" stroke="{MUTED}" stroke-width="1.2"/>' + crow((x + 32, y), (-1, 0), item["sym"], MUTED)
        tx = x + 40
    else:
        fill, stroke, dash = KINDS[k]
        d = f' stroke-dasharray="{dash}"' if dash else ""
        sym = f'<rect x="{x}" y="{y - 6}" width="20" height="12" rx="3" fill="{fill}" stroke="{stroke}" stroke-width="1"{d}/>'
        tx = x + 28
    return sym + f'<text x="{tx}" y="{y + 3}" fill="{MUTED}" font-size="9" font-family="{e(SANS)}">{t}</text>'


def crow(p, d, card, color):
    """IE / crow's-foot cardinality glyph at endpoint p; d points from the node along the line."""
    n = (-d[1], d[0])
    at = lambda k, m=0: (p[0] + d[0] * k + n[0] * m, p[1] + d[1] * k + n[1] * m)
    out = []
    def bar(k):
        a, b = at(k, -5), at(k, 5)
        out.append(f'<line x1="{a[0]}" y1="{a[1]}" x2="{b[0]}" y2="{b[1]}" stroke="{color}" stroke-width="1.2"/>')
    def ring(k):
        c = at(k)
        out.append(f'<circle cx="{c[0]}" cy="{c[1]}" r="4" fill="{PAPER}" stroke="{color}" stroke-width="1.2"/>')
    def foot():
        tip = at(12)
        for m in (-6, 6):
            b = at(0, m)
            out.append(f'<line x1="{tip[0]}" y1="{tip[1]}" x2="{b[0]}" y2="{b[1]}" stroke="{color}" stroke-width="1.2"/>')
    if card == "1":
        bar(7); bar(13)
    elif card == "0..1":
        bar(7); ring(18)
    elif card == "1..*":
        foot(); bar(16)
    elif card == "0..*":
        foot(); ring(19)
    return "".join(out)


def _alpha(color, a):
    if color.startswith("#") and len(color) == 7:
        r, g, b = int(color[1:3], 16), int(color[3:5], 16), int(color[5:7], 16)
        return f"rgba({r},{g},{b},{a})"
    return color


def _f(v):
    return int(v) if float(v).is_integer() else round(v, 2)


def _g(v):
    return int(round(v / 2) * 2)


def _dir(p, q):
    dx, dy = q[0] - p[0], q[1] - p[1]
    return ((dx > 0) - (dx < 0), (dy > 0) - (dy < 0))


def _cross(p, q, r, s):
    """Strict interior crossing of one horizontal and one vertical segment."""
    if p[1] == q[1] and r[0] == s[0]:
        h, v = (p, q), (r, s)
    elif p[0] == q[0] and r[1] == s[1]:
        h, v = (r, s), (p, q)
    else:
        return None
    hx0, hx1 = sorted((h[0][0], h[1][0]))
    vy0, vy1 = sorted((v[0][1], v[1][1]))
    x, y = v[0][0], h[0][1]
    if hx0 + 6 < x < hx1 - 6 and vy0 + 6 < y < vy1 - 6:
        return (x, y)
    return None


def _seg_hits_rect(p, q, r, pad):
    x0, y0, x1, y1 = r[0] + pad, r[1] + pad, r[2] - pad, r[3] - pad
    sx0, sx1 = sorted((p[0], q[0]))
    sy0, sy1 = sorted((p[1], q[1]))
    return sx1 > x0 and sx0 < x1 and sy1 > y0 and sy0 < y1


def _overlap(a, b, pad):
    return a[0] < b[2] + pad and a[2] + pad > b[0] and a[1] < b[3] + pad and a[3] + pad > b[1]


def _parallel_close(p, q, r, s, d):
    if p[1] == q[1] and r[1] == s[1] and p[0] != q[0] and r[0] != s[0]:
        if abs(p[1] - r[1]) < d:
            a0, a1 = sorted((p[0], q[0]))
            b0, b1 = sorted((r[0], s[0]))
            return min(a1, b1) - max(a0, b0) > 0
    if p[0] == q[0] and r[0] == s[0] and p[1] != q[1] and r[1] != s[1]:
        if abs(p[0] - r[0]) < d:
            a0, a1 = sorted((p[1], q[1]))
            b0, b1 = sorted((r[1], s[1]))
            return min(a1, b1) - max(a0, b0) > 0
    return False


PAGE = """<!DOCTYPE html>
<html lang="vi">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>{title}</title>
<style>
*, *::before, *::after {{ box-sizing: border-box; margin: 0; padding: 0; }}
:root {{ --color-paper: {paper}; --color-ink: {ink}; --color-muted: {muted}; --font-sans: {sans}; --font-serif: {serif}; --font-mono: {mono}; }}
body {{ font-family: var(--font-sans); background: var(--color-paper); color: var(--color-ink); padding: 3rem 2rem; }}
.frame {{ max-width: {width}px; margin: 0 auto; }}
.diagram-container {{ width: 100%; overflow-x: auto; }}
.eyebrow {{ font-family: var(--font-mono); font-size: 0.66rem; font-weight: 500; letter-spacing: 0.18em; text-transform: uppercase; color: var(--color-muted); margin-bottom: 0.5rem; }}
h1 {{ font-family: var(--font-serif); font-size: 2rem; font-weight: 400; letter-spacing: -0.02em; line-height: 1.15; margin-bottom: 1.5rem; }}
svg {{ width: 100%; min-width: {width}px; display: block; }}
@media print {{ .diagram-container {{ overflow-x: visible; }} svg {{ min-width: 0; }} }}
</style>
</head>
<body>
<div class="frame">
<p class="eyebrow">{eyebrow}</p>
<h1>{title}</h1>
<div class="diagram-container">
{svg}
</div>
</div>
</body>
</html>
"""


def page(d: Diagram) -> str:
    return PAGE.format(title=e(d.title), eyebrow=e(d.eyebrow), svg=d.svg(), width=d.width,
                       paper=PAPER, ink=INK, muted=MUTED, sans=SANS, serif=SERIF, mono=MONO)
