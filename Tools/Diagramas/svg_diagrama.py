"""A tiny SVG diagram helper for the defense documents: boxes and straight, right-angled arrows.

No external tools (Graphviz, Mermaid...) are needed: every diagram is placed by hand on a grid, so
the result is always the same and the lines never curve. A box is placed by its CENTER; an arrow goes
from one box side to another and, if the boxes are not aligned, it bends at right angles.
"""

import html

FONT = "'Segoe UI', 'Helvetica Neue', Arial, sans-serif"
FONT_SIZE = 15
LINE = 21          # line height inside a box
CHAR = 8.1         # average width of a character at FONT_SIZE (used to size boxes)

# Box styles: fill, border, text color, bold title, corner radius.
STYLES = {
    "normal": ("#FFFFFF", "#4A4A4A", "#1E1E1E", False, 4),
    "accent": ("#F7E4E1", "#8E1B12", "#3B0A06", True, 4),   # blood red: the game's color
    "dark":   ("#2B1A18", "#2B1A18", "#FFFFFF", True, 4),
    "data":   ("#F4F0E6", "#7A6E55", "#2A251A", False, 4),  # bone: files and data
    "state":  ("#FFFFFF", "#4A4A4A", "#1E1E1E", True, 18),  # rounded: AI states
    "event":  ("#EAF1F8", "#2F5D8A", "#12304F", True, 18),  # blue pill: events
    "note":   ("#FFFDF4", "#B9B19A", "#4A4536", False, 2),
}


class Diagram:
    def __init__(self, width, height):
        self.width, self.height = width, height
        self.nodes = {}
        self.parts_back, self.parts_lines, self.parts_front = [], [], []

    # ---- boxes -------------------------------------------------------------------------------
    def box(self, key, x, y, text, kind="normal", w=None, h=None):
        lines = text.split("\n")
        fill, stroke, color, bold, radius = STYLES[kind]
        if w is None:
            w = max(len(l) for l in lines) * CHAR + 30
        if h is None:
            h = len(lines) * LINE + 18
        self.nodes[key] = (x, y, w, h)
        self.parts_front.append(
            f'<rect x="{x - w / 2:.1f}" y="{y - h / 2:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{radius}" '
            f'fill="{fill}" stroke="{stroke}" stroke-width="1.6"/>')
        top = y - (len(lines) - 1) * LINE / 2
        for i, line in enumerate(lines):
            weight = "600" if (bold and i == 0) else "400"
            self.parts_front.append(
                f'<text x="{x:.1f}" y="{top + i * LINE:.1f}" font-weight="{weight}" fill="{color}" '
                f'text-anchor="middle" dominant-baseline="central">{html.escape(line)}</text>')
        return key

    def group(self, key, x0, y0, x1, y1, title, kind="group"):
        """A titled frame around other boxes (drawn behind them). It also works as an arrow end."""
        self.nodes[key] = ((x0 + x1) / 2, (y0 + y1) / 2, x1 - x0, y1 - y0)
        self.parts_back.append(
            f'<rect x="{x0}" y="{y0}" width="{x1 - x0}" height="{y1 - y0}" rx="6" fill="#FAFAF8" '
            f'stroke="#9A9A9A" stroke-width="1.3" stroke-dasharray="6 4"/>')
        self.parts_back.append(
            f'<text x="{x0 + 12}" y="{y0 + 18}" font-weight="600" fill="#5A5A5A" font-size="13" '
            f'letter-spacing="0.6">{html.escape(title.upper())}</text>')
        return key

    def text(self, x, y, text, size=13, color="#555555", anchor="middle", weight="400"):
        self.parts_front.append(
            f'<text x="{x}" y="{y}" font-size="{size}" fill="{color}" text-anchor="{anchor}" '
            f'font-weight="{weight}" dominant-baseline="central">{html.escape(text)}</text>')

    # ---- arrows ------------------------------------------------------------------------------
    def port(self, key, side, offset=0.0):
        x, y, w, h = self.nodes[key]
        return {"n": (x + offset, y - h / 2), "s": (x + offset, y + h / 2),
                "e": (x + w / 2, y + offset), "w": (x - w / 2, y + offset)}[side]

    def arrow(self, a, b, label=None, sa=None, sb=None, oa=0.0, ob=0.0, via=None, dashed=False,
              mid=None, label_at=None, head=True):
        """From box a to box b. sa/sb: sides ('n','s','e','w'), chosen automatically if missing.
        oa/ob: shift along the side (to run two parallel arrows). via: extra corner points.
        mid: where a two-bend arrow turns (x for horizontal starts, y for vertical starts)."""
        ax, ay, aw, ah = self.nodes[a]
        bx, by, bw, bh = self.nodes[b]
        if sa is None or sb is None:
            dx, dy = bx - ax, by - ay
            horizontal = abs(dx) - (aw + bw) / 2 > abs(dy) - (ah + bh) / 2
            if sa is None:
                sa = ("e" if dx > 0 else "w") if horizontal else ("s" if dy > 0 else "n")
            if sb is None:
                sb = ("w" if dx > 0 else "e") if horizontal else ("n" if dy > 0 else "s")
        p0, p1 = self.port(a, sa, oa), self.port(b, sb, ob)
        pts = [p0]
        if via:
            pts += via
        else:
            h0, h1 = sa in "ew", sb in "ew"
            if h0 and h1 and abs(p0[1] - p1[1]) > 0.5:
                m = (p0[0] + p1[0]) / 2 if mid is None else mid
                pts += [(m, p0[1]), (m, p1[1])]
            elif not h0 and not h1 and abs(p0[0] - p1[0]) > 0.5:
                m = (p0[1] + p1[1]) / 2 if mid is None else mid
                pts += [(p0[0], m), (p1[0], m)]
            elif h0 and not h1:
                pts += [(p1[0], p0[1])]
            elif not h0 and h1:
                pts += [(p0[0], p1[1])]
        pts.append(p1)
        d = "M " + " L ".join(f"{x:.1f} {y:.1f}" for x, y in pts)
        dash = ' stroke-dasharray="7 5"' if dashed else ""
        marker = ' marker-end="url(#head)"' if head else ""
        self.parts_lines.append(f'<path d="{d}" fill="none" stroke="#333333" stroke-width="1.6"{dash}{marker}/>')
        if label:
            if label_at is None:
                # Middle of the longest segment.
                segs = list(zip(pts, pts[1:]))
                (x0, y0), (x1, y1) = max(segs, key=lambda s: abs(s[0][0] - s[1][0]) + abs(s[0][1] - s[1][1]))
                label_at = ((x0 + x1) / 2, (y0 + y1) / 2)
            self.label(label_at[0], label_at[1], label)

    def label(self, x, y, text):
        lines = text.split("\n")
        w = max(len(l) for l in lines) * 6.9 + 12
        h = len(lines) * 17 + 6
        self.parts_front.append(f'<rect x="{x - w / 2:.1f}" y="{y - h / 2:.1f}" width="{w:.1f}" height="{h:.1f}" '
                                f'fill="#FFFFFF" stroke="none"/>')
        top = y - (len(lines) - 1) * 17 / 2
        for i, line in enumerate(lines):
            self.parts_front.append(
                f'<text x="{x:.1f}" y="{top + i * 17:.1f}" font-size="13" fill="#444444" font-style="italic" '
                f'text-anchor="middle" dominant-baseline="central">{html.escape(line)}</text>')

    # ---- output ------------------------------------------------------------------------------
    def save(self, path):
        svg = [
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{self.width}" height="{self.height}" '
            f'viewBox="0 0 {self.width} {self.height}" font-family="{FONT}" font-size="{FONT_SIZE}">',
            '<defs><marker id="head" viewBox="0 0 10 10" refX="9.5" refY="5" markerWidth="8" markerHeight="8" '
            'orient="auto-start-reverse"><path d="M 0 0 L 10 5 L 0 10 z" fill="#333333"/></marker></defs>',
            f'<rect width="{self.width}" height="{self.height}" fill="#FFFFFF"/>',
        ]
        svg += self.parts_back + self.parts_lines + self.parts_front
        svg.append("</svg>")
        with open(path, "w", encoding="utf-8") as f:
            f.write("\n".join(svg))
