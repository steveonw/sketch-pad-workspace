"""
board.py: draw-on explainer videos from a board of named parts and a narrated script with [cues].

    from board import Board, Video
    b = Board(theme="light")                     # or "dark"; logical canvas is 1600 x 900
    with b.part("title"):  b.text(80, 50, "Cosine is a shadow", 56, weight="bold")
    with b.part("circle"): b.circle(420, 520, 260, color="guide")
    b.var("theta", 0)
    with b.part("point"):  b.live(lambda d, v, t: d.dot(*d.on_circle(420, 520, 260, v("theta")), 9, "red"))
    v = Video(b, "script.txt")                   # sentences with [cues], see below
    v.narrate("path/to/kokoro")                  # Kokoro voice -> narration.wav + labels.txt + word times
    v.check(); v.contact_sheet("contact.png"); v.render("final.mp4")

Script: one sentence per line, as it should be spoken (words, not digits or symbols). A blank line
starts a new scene (longer pause). Lines starting with # are ignored. Cues sit where they happen:
    This is the unit circle, [draw circle] with radius one.
    It crosses zero at [ring halfpi] pi over two. [wait 2]
Cues
    [draw PART 2s]      draw the part on (default: to the end of the sentence, 0.8-3 s)
    [show PART 0.4s]    fade in      [hide PART 0.4s]  fade out
    [ring PART] [box PART] [underline PART]   highlight until the next sentence starts (or for DUR); a later
                        highlight in the same sentence takes over (a spoken list moves along)
    [trace PART]        redraw the part's lines (a curve, an edge) in the highlight colour
    [go VAR VALUE 1s]   animate a variable (VALUE like pi/2, 2pi, 0.5);  add "ending" to arrive AT the cue
    [set VAR VALUE]     jump a variable
    [wait 3]            extra pause after this sentence (quiz think time, a beat after a big moment)
Timing: cues fire at the start of the word that follows them (found by align.py, a small speech
recogniser), a moment early. Without the recogniser model they fall back to an estimate from the cue's
character position in the sentence, which runs up to ~0.4 s late.
Needs: skia-python, numpy, Pillow, ffmpeg; sherpa-onnx + its model for word timing.
"""
import contextlib, json, math, os, re, subprocess, sys, wave
from pathlib import Path

import numpy as np
import skia

LW, LH = 1600, 900                     # logical canvas; everything is placed in these units
LINE_H = 1.3                           # text line height = size * 1.3
HERE = Path(__file__).resolve().parent
WORD_LEAD = 0.08                       # a cue fires this long before its word starts (picture a hair early reads as in sync)

THEMES = {
    "light": dict(bg="#fbfbf7", grid=None, ink="#111827", muted="#475569", guide="#94a3b8", faint="#cbd5e1",
                  blue="#2563eb", red="#dc2626", green="#16a34a", orange="#f59e0b", purple="#9333ea",
                  accent="#2563eb", highlight="#dc2626", fill="#eef2ff", glow=False),
    "dark": dict(bg="#0b1015", grid="#ffffff0a", ink="#f0f0e7", muted="#8a96a8", guide="#6b7686", faint="#2b3542",
                 blue="#5aa9ff", red="#ff6b6b", green="#5fd38d", orange="#ffb15a", purple="#c792ea",
                 accent="#ffd36f", highlight="#ffd36f", fill="#142030", glow=True),
}


def ease(u):
    u = 0.0 if u <= 0 else 1.0 if u >= 1 else u
    return u * u * (3 - 2 * u)


def evalnum(s):
    """'pi/2', '2pi', '3pi/2', '-0.5', 'tau' -> float."""
    s = str(s).strip().replace("π", "pi").replace("−", "-")
    s = re.sub(r"(\d)\s*(pi|tau|e\b|sqrt)", r"\1*\2", s)
    return float(eval(s, {"__builtins__": {}}, {"pi": math.pi, "tau": 2 * math.pi, "e": math.e, "sqrt": math.sqrt}))


# ---------------------------------------------------------------- fonts
class Fonts:
    """Inter (or DejaVu Sans) with per-character fallback, so π θ √ ∫ always render."""
    def __init__(self):
        mgr = skia.FontMgr()
        def find(names, bold=False):
            st = skia.FontStyle.Bold() if bold else skia.FontStyle.Normal()
            for n in names:
                tf = mgr.matchFamilyStyle(n, st)
                if tf: return tf
            return skia.Typeface.MakeDefault()
        self.tf = {False: find(["Inter", "Helvetica Neue", "Arial", "DejaVu Sans"]),
                   True: find(["Inter", "Helvetica Neue", "Arial", "DejaVu Sans"], True)}
        self.fb = {False: find(["DejaVu Sans", "Noto Sans", "Arial Unicode MS"]),
                   True: find(["DejaVu Sans", "Noto Sans", "Arial Unicode MS"], True)}
        self.mono = find(["DejaVu Sans Mono", "Menlo", "Consolas"])
        self._runs, self._fonts = {}, {}

    def font(self, tf, size):
        k = (id(tf), size)
        if k not in self._fonts:
            f = skia.Font(tf, size); f.setEdging(skia.Font.Edging.kAntiAlias); f.setSubpixel(True); self._fonts[k] = f
        return self._fonts[k]

    def runs(self, s, size, bold=False, mono=False):
        """[(text, font)] runs with fallback for characters the main font lacks."""
        k = (s, size, bold, mono)
        if k in self._runs: return self._runs[k]
        main = self.mono if mono else self.tf[bold]
        gl = main.unicharsToGlyphs([ord(c) for c in s]) if s else []
        out, cur, cf = [], "", None
        for ch, g in zip(s, gl):
            f = self.font(main if (g or ch == " ") else self.fb[bold], size)
            if f is not cf and cur: out.append((cur, cf)); cur = ""
            cur += ch; cf = f
        if cur: out.append((cur, cf))
        self._runs[k] = out
        return out

    def width(self, s, size, bold=False, mono=False):
        return sum(f.measureText(t) for t, f in self.runs(s, size, bold, mono))

    def wrap(self, s, size, w, bold=False, mono=False):
        if not w: return s.split("\n")
        lines = []
        for para in s.split("\n"):
            cur = ""
            for word in para.split(" "):
                trial = (cur + " " + word) if cur else word
                if cur and self.width(trial, size, bold, mono) > w: lines.append(cur); cur = word
                else: cur = trial
            lines.append(cur)
        return lines


FONTS = None


def fonts():
    global FONTS
    if FONTS is None: FONTS = Fonts()
    return FONTS


# ---------------------------------------------------------------- geometry
def curve_path(pts, closed=False):
    """Smooth curve through every point (Catmull-Rom as cubic Béziers), like Sketch Pads."""
    p = skia.Path(); n = len(pts)
    if n == 0: return p
    p.moveTo(*pts[0])
    if n == 2: p.lineTo(*pts[1]); return p
    P = lambda i: pts[i % n] if closed else pts[max(0, min(n - 1, i))]
    for i in range(n if closed else n - 1):
        (x0, y0), (x1, y1), (x2, y2), (x3, y3) = P(i - 1), P(i), P(i + 1), P(i + 2)
        p.cubicTo(x1 + (x2 - x0) / 6, y1 + (y2 - y0) / 6, x2 - (x3 - x1) / 6, y2 - (y3 - y1) / 6, x2, y2)
    if closed: p.close()
    return p


def shape_path(t, p, radius=0):
    """Item shape (Sketch Pads style: type + flat point list) -> skia.Path."""
    path = skia.Path()
    if t in ("line", "arrow"): path.moveTo(p[0], p[1]); path.lineTo(p[2], p[3])
    elif t == "rect":
        r = skia.Rect.MakeLTRB(min(p[0], p[2]), min(p[1], p[3]), max(p[0], p[2]), max(p[1], p[3]))
        path.addRRect(skia.RRect.MakeRectXY(r, radius, radius)) if radius else path.addRect(r)
    elif t == "ellipse":
        path.addOval(skia.Rect.MakeLTRB(min(p[0], p[2]), min(p[1], p[3]), max(p[0], p[2]), max(p[1], p[3])))
    elif t == "curve": path = curve_path(list(zip(p[0::2], p[1::2])))
    elif t == "closedcurve": path = curve_path(list(zip(p[0::2], p[1::2])), closed=True)
    elif t == "bezier": path.moveTo(p[0], p[1]); path.quadTo(p[2], p[3], p[4], p[5])
    elif t in ("pen", "polyline"):
        path.moveTo(p[0], p[1])
        for i in range(2, len(p), 2): path.lineTo(p[i], p[i + 1])
    return path


def arrow_head(x0, y0, x1, y1, width):
    L, a = max(14, width * 4.5), math.atan2(y1 - y0, x1 - x0)
    h = skia.Path(); h.moveTo(x1 - L * math.cos(a - 0.45), y1 - L * math.sin(a - 0.45)); h.lineTo(x1, y1)
    h.lineTo(x1 - L * math.cos(a + 0.45), y1 - L * math.sin(a + 0.45))
    return h


# ---------------------------------------------------------------- typeset math -> vector outline
_MATH = {}


def math_path(s, size, bold=False):
    """Text with $...$ math -> skia.Path (baseline at y=0, y down), via matplotlib mathtext. Plain text uses
    the board's font (Inter if installed); math uses DejaVu Sans math so Greek and operators always exist."""
    k = (s, size, bold)
    if k not in _MATH:
        import matplotlib
        matplotlib.rcParams["mathtext.fontset"] = "dejavusans"
        from matplotlib.textpath import TextPath
        from matplotlib.font_manager import FontProperties
        from matplotlib.path import Path as MPath
        tp = TextPath((0, 0), s, size=size, prop=FontProperties(family=["Inter", "DejaVu Sans"],
                                                                 weight="bold" if bold else "normal"))
        p = skia.Path()
        for v, code in tp.iter_segments(curves=True, simplify=False):
            if code == MPath.MOVETO: p.moveTo(v[0], -v[1])
            elif code == MPath.LINETO: p.lineTo(v[0], -v[1])
            elif code == MPath.CURVE3: p.quadTo(v[0], -v[1], v[2], -v[3])
            elif code == MPath.CURVE4: p.cubicTo(v[0], -v[1], v[2], -v[3], v[4], -v[5])
            elif code == MPath.CLOSEPOLY: p.close()
        _MATH[k] = p
    return skia.Path(_MATH[k])


# ---------------------------------------------------------------- the board
class Item:
    __slots__ = ("id", "kind", "part", "z", "t", "p", "color", "width", "fill", "dash", "radius", "glow", "reveal",
                 "x", "y", "s", "size", "w", "align", "bold", "mono", "image", "fn", "layer", "_path", "_len", "_lines")

    def __init__(self, **kw):
        for k in self.__slots__: setattr(self, k, kw.get(k))

    def path(self):
        if self._path is None: self._path = shape_path(self.t, self.p, self.radius or 0)
        return self._path

    def length(self):
        if self._len is None:
            m, L = skia.PathMeasure(self.path(), False), 0.0
            while True:
                L += m.getLength()
                if not m.nextContour(): break
            self._len = L
        return self._len

    def bounds(self):
        if self.kind == "path":
            r = self.path().computeTightBounds(); e = (self.width or 0) / 2 + (8 if self.t == "arrow" else 0)
            return (r.left() - e, r.top() - e, r.right() + e, r.bottom() + e)
        if self.kind == "text":
            F = fonts(); lines = self.lines()
            wmax = max([F.width(l, self.size, self.bold, self.mono) for l in lines] + [1])
            x0 = self.x - (wmax if self.align == "right" else wmax / 2 if self.align == "center" else 0)
            return (x0, self.y, x0 + wmax, self.y + len(lines) * self.size * LINE_H)
        if self.kind == "image": return (self.x, self.y, self.x + self.w, self.y + self.size)
        if self.kind == "math":
            r = self._path.computeTightBounds(); return (r.left(), r.top(), r.right(), r.bottom())
        if self.kind == "live" and self.w: return (self.x, self.y, self.x + self.w, self.y + self.size)
        return None

    def lines(self):
        if self._lines is None: self._lines = fonts().wrap(self.s, self.size, self.w, self.bold, self.mono)
        return self._lines


class Board:
    """Everything on screen, in named parts. Coordinates: 1600 x 900, (0, 0) top-left, y down."""

    def __init__(self, theme="light"):
        self.theme = dict(THEMES[theme]) if isinstance(theme, str) else dict(theme)
        self.items, self.parts, self.vars, self.aliases = [], {}, {}, {}
        self._part, self._n = None, 0

    # --- parts and colors
    @contextlib.contextmanager
    def part(self, name):
        """Everything created inside `with b.part("name"):` belongs to that part (cues refer to it)."""
        prev, self._part = self._part, name
        self.parts.setdefault(name, [])
        try: yield
        finally: self._part = prev

    def color(self, c):
        return self.theme.get(c, c) if c else None

    def _add(self, **kw):
        self._n += 1
        part = kw.pop("part", None) or self._part or "_board"
        it = Item(id="%s-%04d" % (part, self._n), part=part, z=self._n, **kw)
        self.items.append(it); self.parts.setdefault(part, []).append(it)
        return it

    def _shape(self, t, p, color, width, fill=None, dash=None, radius=0, glow=None, reveal=None):
        return self._add(kind="path", t=t, p=[float(v) for v in p], color=color, width=width, fill=fill, dash=dash,
                         radius=radius, glow=glow, reveal=reveal)

    # --- drawing (all return the item)
    def line(self, x1, y1, x2, y2, color="guide", width=3, dash=None, glow=None):
        return self._shape("line", [x1, y1, x2, y2], color, width, dash=dash, glow=glow)

    def arrow(self, x1, y1, x2, y2, color="ink", width=3.5, dash=None, glow=None):
        """Straight arrow, head at (x2, y2)."""
        return self._shape("arrow", [x1, y1, x2, y2], color, width, dash=dash, glow=glow)

    def rect(self, x, y, w, h, color="guide", width=3, fill=None, radius=0, reveal=None, glow=None):
        """reveal="up"|"right" grows a filled rectangle (bars); default draws its outline on."""
        return self._shape("rect", [x, y, x + w, y + h], color, width, fill=fill, radius=radius, reveal=reveal, glow=glow)

    def ellipse(self, x, y, w, h, color="guide", width=3, fill=None, glow=None):
        return self._shape("ellipse", [x, y, x + w, y + h], color, width, fill=fill, glow=glow)

    def circle(self, cx, cy, r, color="guide", width=3, fill=None, glow=None):
        return self.ellipse(cx - r, cy - r, 2 * r, 2 * r, color, width, fill, glow)

    def dot(self, x, y, r=7, color="ink"):
        return self.ellipse(x - r, y - r, 2 * r, 2 * r, color, 0.01, fill=color)

    def curve(self, points, color="ink", width=3.5, dash=None, glow=None, closed=False, fill=None):
        """Smooth curve through every point [(x, y), ...]. closed=True joins the end back to the start smoothly
        (a blob, an island, a cell); add fill= to fill it."""
        return self._shape("closedcurve" if closed else "curve", [v for pt in points for v in pt], color, width,
                           dash=dash, glow=glow, fill=fill)

    def arc_between(self, x1, y1, x2, y2, bend=0.25, color="ink", width=3.5, dash=None, glow=None):
        """A smooth arc from one point to another (a route, a jump, a bridge): bend is how far it bows, as a
        fraction of the distance (negative bows the other way). Draws on from the first point."""
        mx, my, dx, dy = (x1 + x2) / 2, (y1 + y2) / 2, x2 - x1, y2 - y1
        cx, cy = mx + dy * bend * 2, my - dx * bend * 2           # control point off the middle, perpendicular
        return self._shape("bezier", [x1, y1, cx, cy, x2, y2], color, width, dash=dash, glow=glow)

    def polyline(self, points, color="ink", width=3, dash=None, glow=None):
        return self._shape("polyline", [v for pt in points for v in pt], color, width, dash=dash, glow=glow)

    def polygon(self, points, fill="fill", color=None, width=0.01):
        """Filled shape through the points (shading an area: between a curve and a line, an error region...).
        It fades in when its part is drawn or shown."""
        pts = list(points) + [points[0]]
        return self._shape("polyline", [v for pt in pts for v in pt], color or fill, width, fill=fill)

    def arc(self, cx, cy, r, a0, a1, color="ink", width=3, arrow=False, glow=None):
        """Circular arc; angles in radians, counterclockwise from +x like in math (screen y is down)."""
        n = max(4, int(abs(a1 - a0) / (math.pi / 16)) + 1)
        pts = [(cx + r * math.cos(a0 + (a1 - a0) * i / n), cy - r * math.sin(a0 + (a1 - a0) * i / n)) for i in range(n + 1)]
        it = self.curve(pts, color, width, glow=glow)
        if arrow:
            (x0, y0), (x1, y1) = pts[-2], pts[-1]
            L, a = max(14, width * 4.5), math.atan2(y1 - y0, x1 - x0)
            self.polyline([(x1 - L * math.cos(a - 0.45), y1 - L * math.sin(a - 0.45)), (x1, y1),
                           (x1 - L * math.cos(a + 0.45), y1 - L * math.sin(a + 0.45))], color, width, glow=glow)
        return it

    def text(self, x, y, s, size=34, color="ink", w=None, align="left", bold=False, mono=False):
        """Text whose TOP edge is at y. Wraps at width w. align: left | center | right (x is that edge/center)."""
        return self._add(kind="text", x=float(x), y=float(y), s=str(s), size=size, color=color, w=w, align=align,
                         bold=bold, mono=mono)

    def math(self, x, y, s, size=34, color="ink", align="left", bold=False):
        """Typeset text with $...$ math in it (matplotlib mathtext: fractions, sums, sub/superscripts, Greek).
        y is the TOP of a normal text line of this size, like b.text, so math and text rows line up;
        tall pieces (fractions) reach above and below it. It writes on left to right when its part is drawn."""
        p = math_path(s, size, bold)
        r = p.computeTightBounds(); w = r.right()
        x0 = x - (w if align == "right" else w / 2 if align == "center" else 0)
        F = fonts(); m = F.font(F.tf[bold], size).getMetrics()
        base = y + (size * LINE_H - (m.fDescent - m.fAscent)) / 2 - m.fAscent
        p.offset(x0, base)
        return self._add(kind="math", x=float(x0), y=float(y), s=str(s), size=size, color=color, align=align,
                         bold=bold, _path=p)

    def image(self, path, x, y, w=None, h=None):
        """A picture (photo, screenshot, transparent PNG cut-out). Skia premultiplies alpha when it decodes, so a
        colour hidden under transparent pixels (white, green screen) doesn't bleed into the edges when scaled."""
        img = skia.Image.open(str(path))
        if w is None and h is None: w, h = img.width(), img.height()
        elif h is None: h = w * img.height() / img.width()
        elif w is None: w = h * img.width() / img.height()
        return self._add(kind="image", x=float(x), y=float(y), w=float(w), size=float(h), image=img)

    def live(self, fn, layer="over", box=None):
        """fn(d, v, t) is called every frame: draw moving things with d (a Draw), read variables with v("name").
        layer="under" draws below the board's items (shading, wedges). box=(x, y, w, h): where the moving drawing
        sits, so [box PART] / [ring PART] and the overlap checks include it (they can't see inside fn)."""
        if box: x, y, w, h = box; return self._add(kind="live", fn=fn, layer=layer, x=float(x), y=float(y), w=float(w), size=float(h))
        return self._add(kind="live", fn=fn, layer=layer)

    def var(self, name, value=0.0):
        """A number that cues can animate: [go NAME VALUE 1s], [set NAME VALUE]."""
        self.vars[name] = float(evalnum(value))

    def alias(self, name, *items):
        """Give one or more items a name that highlight cues can use: b.alias("halfpi", ax.ticks["π/2"])."""
        self.aliases[name] = list(items)

    def column(self, x, y, gap=26):
        r"""A column that stacks text and formulas downward by their real ink, so tall formulas never collide:
            col = b.column(790, 190)
            col.row([("a_v", r"$a = 0,$"), ("b_v", r"$b = 2$")], 36)    # side by side, one baseline
            col.math("dx", r"$\Delta x = \dfrac{b-a}{n}$", 38, "accent")
            col.text("note", "Points: start at 0", 30, "muted", gap=40)   # gap= overrides the space above
        Each call makes its own part(s); y is where the first item's ink starts."""
        return Column(self, x, y, gap)

    def label(self, part, s, side="auto", gap=14, size=26, color="muted", bold=False, into=None):
        """Text beside a part (or alias) without picking coordinates: tries right, below, above, then left (or
        just `side`), and keeps the first spot that stays on the board and clear of other ink. Shapes the part sits
        inside (a map card, a panel) don't count as in the way. The label joins the part, so it draws with it;
        into="name" puts it in its own part instead. Returns the text item."""
        box = self.box_of(part)
        if not box: raise ValueError(f'nothing named "{part}" to label')
        F = fonts(); w, h = F.width(s, size, bold), size * LINE_H
        x0, y0, x1, y1 = box; cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        spots = {"right": (x1 + gap, cy - h / 2, "left", (x1 + gap, cy - h / 2, x1 + gap + w, cy + h / 2)),
                 "below": (cx, y1 + gap, "center", (cx - w / 2, y1 + gap, cx + w / 2, y1 + gap + h)),
                 "above": (cx, y0 - gap - h, "center", (cx - w / 2, y0 - gap - h, cx + w / 2, y0 - gap)),
                 "left": (x0 - gap, cy - h / 2, "right", (x0 - gap - w, cy - h / 2, x0 - gap, cy + h / 2))}
        others = []
        for it in self.items:
            b = it.bounds()
            if not b or it.part == part: continue
            if b[0] <= x0 and b[1] <= y0 and b[2] >= x1 and b[3] >= y1: continue     # a container behind the part
            others.append(ink_box(it) if it.kind in ("text", "math") else b)
        def clear(r):
            on_board = r[0] >= 10 and r[1] >= 10 and r[2] <= LW - 10 and r[3] <= LH - 10
            return on_board and not any(min(r[2], o[2]) - max(r[0], o[0]) > 2 and min(r[3], o[3]) - max(r[1], o[1]) > 2 for o in others)
        order = [side] if side != "auto" else ["right", "below", "above", "left"]
        pick = next((k for k in order if clear(spots[k][3])), order[0])
        x, y, align, _ = spots[pick]
        target = into or (part if part in self.parts else part + "_label")
        with self.part(target): return self.text(x, y, s, size, color, align=align, bold=bold)

    def box_of(self, part):
        its = self.parts.get(part) or self.aliases.get(part, [])
        bs = [i.bounds() for i in its if i.bounds()]
        if not bs: return None
        return (min(b[0] for b in bs), min(b[1] for b in bs), max(b[2] for b in bs), max(b[3] for b in bs))


def ink_box(it):
    """An item's visible extent: formulas by their real outline, text by its glyph band (not the full line box)."""
    x0, y0, x1, y1 = it.bounds()
    return (x0, y0 + it.size * 0.15, x1, y1 - it.size * 0.15) if it.kind == "text" else (x0, y0, x1, y1)


def shift_item(it, dy):
    it.y += dy
    if it.kind == "math": it._path.offset(0, dy)
    elif it.kind == "path": it.p = [v + dy if i % 2 else v for i, v in enumerate(it.p)]; it._path = None


class Column:
    """See Board.column: stacks items so each one's ink starts `gap` below the ink above it."""
    def __init__(self, b, x, y, gap):
        self.b, self.x, self.y, self.gap, self.first = b, x, y, gap, True

    def _place(self, items, gap):
        boxes = [ink_box(it) for it in items]
        target = self.y + (0 if self.first else (self.gap if gap is None else gap))
        dy = target - min(bx[1] for bx in boxes)
        for it in items: shift_item(it, dy)
        self.y = max(bx[3] for bx in boxes) + dy; self.first = False
        return items

    def text(self, part, s, size=34, color="ink", gap=None, x=None, **kw):
        with self.b.part(part): it = self.b.text(self.x if x is None else x, 0, s, size, color, **kw)
        return self._place([it], gap)[0]

    def math(self, part, s, size=34, color="ink", gap=None, x=None, **kw):
        with self.b.part(part): it = self.b.math(self.x if x is None else x, 0, s, size, color, **kw)
        return self._place([it], gap)[0]

    def row(self, pieces, size=34, color="ink", spacing=14, gap=None, x=None, bold=False):
        """Formulas side by side on one baseline, each its own part: [(part, tex), ...]. Returns the items."""
        cx, its = self.x if x is None else x, []
        for part, tex in pieces:
            with self.b.part(part): it = self.b.math(cx, 0, tex, size, color, bold=bold)
            cx = it.bounds()[2] + spacing; its.append(it)
        return self._place(its, gap)

    def space(self, h):
        """Extra empty space before the next item."""
        self.y += h


# ---------------------------------------------------------------- immediate drawing (live parts, rendering)
def ring_axes(box, pad=10):
    """Ellipse (cx, cy, rx, ry) that holds the whole box, corners included, with about the same margin on every
    side. A plain 'box + margin' ellipse cuts the ends of a long line of text."""
    x0, y0, x1, y1 = box
    hw, hh = (x1 - x0) / 2 + pad, (y1 - y0) / 2 + pad * 0.6
    lo, hi = 0.0, hw + hh
    for _ in range(40):
        m = (lo + hi) / 2
        if (hw / (hw + m)) ** 2 + (hh / (hh + m)) ** 2 > 1: lo = m
        else: hi = m
    return (x0 + x1) / 2, (y0 + y1) / 2, hw + hi, hh + hi


def mark_outline(kind, box):
    """Points along a highlight's outline (for the 'cuts through text' check)."""
    if kind == "ring":
        cx, cy, rx, ry = ring_axes(box)
        return [(cx + rx * math.cos(a), cy + ry * math.sin(a)) for a in [k * math.pi / 48 for k in range(96)]]
    if kind == "box":
        x0, y0, x1, y1 = box[0] - 12, box[1] - 9, box[2] + 12, box[3] + 9
        return ([(x0 + (x1 - x0) * k / 40, y0) for k in range(41)] + [(x0 + (x1 - x0) * k / 40, y1) for k in range(41)]
                + [(x0, y0 + (y1 - y0) * k / 10) for k in range(11)] + [(x1, y0 + (y1 - y0) * k / 10) for k in range(11)])
    return [(box[0] + (box[2] - box[0]) * k / 40, box[3] + 7) for k in range(41)]


class Draw:
    """Immediate drawing on the current frame, in logical units. Colors are theme names or hex."""

    def __init__(self, canvas, theme, alpha=1.0):
        self.c, self.theme, self.alpha = canvas, theme, alpha

    def paint(self, color, width=3, fill=False, alpha=1.0, dash=None, glow=0):
        p = skia.Paint(AntiAlias=True)
        col = self.theme.get(color, color) or "#000000"
        p.setColor(hex_color(col, alpha * self.alpha))
        if fill: p.setStyle(skia.Paint.kFill_Style)
        else:
            p.setStyle(skia.Paint.kStroke_Style); p.setStrokeWidth(width)
            p.setStrokeCap(skia.Paint.kRound_Cap); p.setStrokeJoin(skia.Paint.kRound_Join)
        if dash: p.setPathEffect(skia.DashPathEffect.Make(list(dash), 0))
        if glow: p.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, glow))
        return p

    def _stroke(self, path, color, width, dash=None, glow=False, alpha=1.0):
        if glow and self.theme.get("glow"):
            self.c.drawPath(path, self.paint(color, width * 2.2, alpha=0.55 * alpha, dash=dash, glow=width * 1.6))
        self.c.drawPath(path, self.paint(color, width, alpha=alpha, dash=dash))

    def line(self, x1, y1, x2, y2, color="ink", width=3, dash=None, glow=False, alpha=1.0):
        p = skia.Path(); p.moveTo(x1, y1); p.lineTo(x2, y2); self._stroke(p, color, width, dash, glow, alpha)

    def arrow(self, x1, y1, x2, y2, color="ink", width=3.5, glow=False, alpha=1.0):
        self.line(x1, y1, x2, y2, color, width, None, glow, alpha); self._stroke(arrow_head(x1, y1, x2, y2, width), color, width, None, glow, alpha)

    def circle(self, cx, cy, r, color="ink", width=3, fill=None, alpha=1.0, glow=False):
        if fill: self.c.drawCircle(cx, cy, r, self.paint(fill, fill=True, alpha=alpha))
        if width: p = skia.Path(); p.addCircle(cx, cy, r); self._stroke(p, color, width, None, glow, alpha)

    def dot(self, x, y, r=7, color="red", alpha=1.0, glow=True):
        if glow and self.theme.get("glow"): self.c.drawCircle(x, y, r * 1.8, self.paint(color, fill=True, alpha=0.35 * alpha, glow=r))
        self.c.drawCircle(x, y, r, self.paint(color, fill=True, alpha=alpha))

    def curve(self, points, color="ink", width=3.5, dash=None, glow=False, alpha=1.0):
        if len(points) >= 2: self._stroke(curve_path(points), color, width, dash, glow, alpha)

    def polyline(self, points, color="ink", width=3, dash=None, glow=False, alpha=1.0):
        if len(points) < 2: return
        p = skia.Path(); p.moveTo(*points[0])
        for q in points[1:]: p.lineTo(*q)
        self._stroke(p, color, width, dash, glow, alpha)

    def polygon(self, points, fill="fill", color=None, width=2, alpha=1.0, glow=False):
        """A filled shape through the points (a moving sail, a bullet, a block); color= adds an outline."""
        p = skia.Path(); p.moveTo(*points[0])
        for pt in points[1:]: p.lineTo(*pt)
        p.close(); self.c.drawPath(p, self.paint(fill, fill=True, alpha=alpha))
        if color: self._stroke(p, color, width, None, glow, alpha)

    def rect(self, x, y, w, h, fill="fill", color=None, width=2, radius=0, alpha=1.0, glow=False):
        """A filled rectangle (optionally rounded and outlined) at a position that can change every frame."""
        r = skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(x, y, w, h), radius, radius)
        self.c.drawRRect(r, self.paint(fill, fill=True, alpha=alpha))
        if color: p = skia.Path(); p.addRRect(r); self._stroke(p, color, width, None, glow, alpha)

    def wedge(self, cx, cy, r, a0, a1, fill="fill", alpha=1.0):
        """Filled pie slice between math angles a0..a1 (counterclockwise)."""
        if abs(a1 - a0) < 1e-6: return
        p = skia.Path(); p.moveTo(cx, cy)
        p.arcTo(skia.Rect.MakeLTRB(cx - r, cy - r, cx + r, cy + r), -math.degrees(a0), -math.degrees(a1 - a0), False)
        p.close(); self.c.drawPath(p, self.paint(fill, fill=True, alpha=alpha))

    def arc(self, cx, cy, r, a0, a1, color="ink", width=3, glow=False, alpha=1.0):
        if abs(a1 - a0) < 1e-6: return
        p = skia.Path(); p.addArc(skia.Rect.MakeLTRB(cx - r, cy - r, cx + r, cy + r), -math.degrees(a0), -math.degrees(a1 - a0))
        self._stroke(p, color, width, None, glow, alpha)

    def text(self, x, y, s, size=34, color="ink", align="left", bold=False, alpha=1.0, mono=False, middle=False):
        """Text with its top at y (or its middle, with middle=True)."""
        F = fonts(); w = F.width(s, size, bold, mono)
        x0 = x - (w if align == "right" else w / 2 if align == "center" else 0)
        draw_text_line(self.c, s, x0, y - (size * LINE_H / 2 if middle else 0), size, self.paint(color, fill=True, alpha=alpha), bold, mono)

    @staticmethod
    def on_circle(cx, cy, r, a):
        return cx + r * math.cos(a), cy - r * math.sin(a)


def hex_color(c, alpha=1.0):
    c = c.lstrip("#")
    if len(c) == 3: c = "".join(ch * 2 for ch in c)
    r, g, b = int(c[0:2], 16), int(c[2:4], 16), int(c[4:6], 16)
    a = int(c[6:8], 16) / 255 if len(c) == 8 else 1.0
    return skia.Color(r, g, b, max(0, min(255, int(round(255 * a * alpha)))))


def draw_text_line(canvas, s, x, y, size, paint, bold=False, mono=False):
    """One line with its top at y (line box size * 1.3, text centred in it like Sketch Pads)."""
    F = fonts(); runs = F.runs(s, size, bold, mono)
    if not runs: return
    m = runs[0][1].getMetrics()
    base = y + (size * LINE_H - (m.fDescent - m.fAscent)) / 2 - m.fAscent
    for t, f in runs:
        canvas.drawString(t, x, base, f, paint); x += f.measureText(t)


# ---------------------------------------------------------------- script + cues
CUE = re.compile(r"\[([^\]]+)\]")


class Line:
    def __init__(self, text, cues, scene, pause):
        self.text, self.cues, self.scene, self.pause = text, cues, scene, pause
        self.start = self.end = None
        self.wstarts = None                # start time of every word (word timing), or None


def parse_script(src):
    """Script text (or path) -> [Line]. Each cue: dict(op, args, pos) with pos = character offset in the spoken text."""
    if isinstance(src, (str, Path)) and "\n" not in str(src) and Path(src).exists(): src = Path(src).read_text(encoding="utf-8")
    lines, scene, fresh = [], 0, False
    for raw in src.splitlines():
        s = raw.strip()
        if s.startswith("#"): continue
        if not s:
            if lines: fresh = True
            continue
        if fresh: scene += 1; fresh = False
        clean, cues, last = "", [], 0
        for m in CUE.finditer(s):
            clean += s[last:m.start()]; last = m.end()
            parts = m.group(1).split()
            cues.append(dict(op=parts[0].lower(), args=parts[1:], pos=len(re.sub(r"\s+", " ", clean).strip())))
        clean = re.sub(r"\s+", " ", clean + s[last:]).strip()
        clean = re.sub(r"\s+([,.;:!?])", r"\1", clean)
        for c in cues: c["pos"] = min(c["pos"], len(clean))
        pause = next((evalnum(c["args"][0]) for c in cues if c["op"] == "wait" and c["args"]), None)
        lines.append(Line(clean, [c for c in cues if c["op"] != "wait"], scene, pause))
    return lines


def _dur(args, default):
    for a in args:
        if re.fullmatch(r"[\d.]+s", a): return float(a[:-1])
    return default


# ---------------------------------------------------------------- the video
class Video:
    def __init__(self, board, script, fps=30, width=1920, tail=0.8, still=False):
        """still=True: the whole board is there from the start (no draw cues needed); cues only point at things."""
        self.b, self.lines, self.fps, self.tail, self.is_still = board, parse_script(script), fps, tail, still
        self.begin = 0.0
        self.W = width - width % 2; self.H = self.W * 9 // 16; self.H -= self.H % 2
        self.scale = self.W / LW
        self.audio, self.timing = None, "estimate"
        self.estimate()

    # --- timing
    def estimate(self, wpm=150, gap=0.45):
        """Timing without narration (previews): 150 words per minute plus pauses."""
        t, self.timing = 0.3, "estimate (no narration)"
        for i, ln in enumerate(self.lines):
            ln.wstarts = None; ln.start = t; ln.end = t + max(0.8, len(ln.text.split()) * 60 / wpm)
            nxt = self.lines[i + 1] if i + 1 < len(self.lines) else None
            t = ln.end + (ln.pause if ln.pause is not None else gap + (0.4 if nxt and nxt.scene != ln.scene else 0))
        self.total = self.lines[-1].end + (self.lines[-1].pause or 0) + self.tail
        self._build()

    def use_labels(self, labels_path, audio_path, words=True, asr=None, model_dir=None):
        """Timing from a narration and its sentence times (Audacity labels). words=True also finds when each
        word starts (align.py) so cues land on their word; asr = the speech model folder if not found by itself."""
        rows = [l.rstrip("\n").split("\t") for l in open(labels_path, encoding="utf-8") if l.strip()]
        if len(rows) != len(self.lines): sys.exit(f"labels have {len(rows)} sentences, script has {len(self.lines)}")
        for ln, (a, b, txt) in zip(self.lines, rows):
            if re.sub(r"\W+", "", txt.lower()) != re.sub(r"\W+", "", ln.text.lower()):
                sys.exit(f'narration is out of date for: "{ln.text[:60]}" (re-run narrate)')
            ln.start, ln.end = float(a), float(b)
        with wave.open(str(audio_path)) as w: dur = w.getnframes() / w.getframerate()
        self.audio, self.total = str(audio_path), dur + self.tail
        self.timing = "sentence estimate"
        for ln in self.lines: ln.wstarts = None
        if words: self._word_times(labels_path, audio_path, asr, model_dir)
        self._build()

    def _word_times(self, labels_path, audio_path, asr, model_dir):
        try:
            sys.path.insert(0, str(HERE)); import align
        except ImportError as e:
            print(f"WARNING word timing off ({e}); cues use the sentence estimate (up to ~0.4 s late)"); return
        m = align.find_model(asr, near=[model_dir, Path(labels_path).parent])
        if not m:
            print(f"WARNING word timing off: speech model {align.MODEL} not found (pass asr=..., or set "
                  "BOARD_VIDEO_ASR); cues use the sentence estimate (up to ~0.4 s late)"); return
        try:
            import sherpa_onnx  # noqa: F401
        except ImportError:
            print("WARNING word timing off: pip install sherpa-onnx; cues use the sentence estimate"); return
        res = align.align_cached(audio_path, align.read_labels(labels_path), m, Path(labels_path).parent / "words.json")
        heard = total = 0
        for ln, r in zip(self.lines, res):
            if len(r["starts"]) == len(ln.text.split()): ln.wstarts = r["starts"]
            heard += r["matched"]; total += len(r["words"])
        self.timing = "word timing"
        print(f"word timing: {heard}/{total} words heard clearly" + (", the rest placed between their neighbours" if heard < total else ""))

    def narrate(self, model_dir, voice="af_heart", speed=1.0, workdir=".", gap=0.45, words=True, asr=None):
        """Voice the script with Kokoro (scripts/narrate.py) and take timing from it, word by word if possible."""
        wd = Path(workdir); wd.mkdir(parents=True, exist_ok=True)
        scenes = []
        for ln in self.lines:
            if not scenes or scenes[-1]["_s"] != ln.scene: scenes.append({"_s": ln.scene, "lines": []})
            d = {"text": ln.text}
            if ln.pause is not None: d["pause_after"] = ln.pause
            scenes[-1]["lines"].append(d)
        for s in scenes: s.pop("_s")
        (wd / "plan.json").write_text(json.dumps({"scenes": scenes}, ensure_ascii=False, indent=1), encoding="utf-8")
        cmd = [sys.executable, str(HERE / "narrate.py"), str(wd / "plan.json"), "--model-dir", str(model_dir),
               "--voice", voice, "--speed", str(speed), "--gap", str(gap)]
        r = subprocess.run(cmd, capture_output=True, text=True)
        print(r.stdout.strip().splitlines()[0] if r.stdout.strip() else r.stderr[-800:])
        if r.returncode: sys.exit("narration failed:\n" + r.stderr[-1500:])
        self.use_labels(wd / "labels.txt", wd / "narration.wav", words=words, asr=asr, model_dir=model_dir)

    def set_times(self, rows, begin, end, timing="word timing"):
        """Timing from outside (a Lesson): rows = [(start, end, word_starts or None)] per line, in global seconds;
        the scene is on screen from begin to end."""
        for ln, (a, z, w) in zip(self.lines, rows):
            ln.start, ln.end = a, z
            ln.wstarts = w if w and len(w) == len(ln.text.split()) else None
        self.begin, self.total, self.timing = begin, end, timing
        self._build()

    def cue_time(self, ln, c):
        if ln.wstarts:                    # the start of the next word, a moment early; at the end of a sentence: its end
            nxt = [t for m, t in zip(re.finditer(r"\S+", ln.text), ln.wstarts) if m.start() >= c["pos"]]
            return max(ln.start, nxt[0] - WORD_LEAD) if nxt else ln.end
        return ln.start + (ln.end - ln.start) * (c["pos"] / max(1, len(ln.text)))

    # --- turn cues into per-part and per-variable timelines
    def _build(self):
        b = self.b
        self.part_ev = {p: [] for p in b.parts}           # part -> [(t, kind, dur)]
        self.var_ev = {k: [] for k in b.vars}             # var -> [(t0, t1, value)]
        self.marks, self.problems = [], []
        self.live_only = {p for p, its in b.parts.items() if its and all(i.kind == "live" for i in its)}
        for i, ln in enumerate(self.lines):
            nxt = self.lines[i + 1].start if i + 1 < len(self.lines) else self.total
            for c in ln.cues:
                t, op, a = self.cue_time(ln, c), c["op"], c["args"]
                where = f'"{ln.text[:40]}…" [{op} {" ".join(a)}]'
                if op in ("draw", "show", "hide", "ring", "box", "underline", "trace"):
                    ok = a and (a[0] in b.parts or (op in ("ring", "box", "underline", "trace") and a[0] in b.aliases))
                    if not ok: self.problems.append(f"unknown part in {where}"); continue
                if op == "draw":
                    self.part_ev[a[0]].append((t, "draw", _dur(a[1:], max(0.8, min(3.0, ln.end - t)))))
                elif op in ("show", "hide"):
                    self.part_ev[a[0]].append((t, op, _dur(a[1:], 0.4)))
                elif op in ("ring", "box", "underline", "trace"):
                    later = [self.cue_time(ln, c2) for c2 in ln.cues
                             if c2["op"] in ("ring", "box", "underline", "trace") and self.cue_time(ln, c2) > t + 0.05]
                    if later and _dur(a[1:], None) is None:            # a spoken list: each hands over to the next
                        self.marks.append((op, a[0], t, t + max(0.3, min(later) - t)))
                    else:
                        self.marks.append((op, a[0], t, t + _dur(a[1:], max(0.6, nxt - t))))
                elif op in ("go", "set"):
                    if len(a) < 2 or a[0] not in b.vars: self.problems.append(f"unknown variable in {where}"); continue
                    d = 0.0 if op == "set" else _dur(a[2:], 0.8)
                    t0 = t - d if "ending" in a or "end" in a[2:] else t
                    self.var_ev[a[0]].append((t0, t0 + d, evalnum(a[1])))
                elif op == "voice":
                    pass                                        # speaker for this sentence (a Lesson with a cast)
                else:
                    self.problems.append(f"unknown cue {where}")
        for p in getattr(self, "early", ()):          # a scene's title writes on while the scene fades in
            ev = self.part_ev.get(p)
            if ev and self.lines and min(ev)[1] in ("draw", "show") and min(ev)[0] <= self.lines[0].end:
                ev.sort(); t0, k, d = ev[0]; ev[0] = (self.begin + 0.05, k, d)
        for p, ev in self.part_ev.items():
            ev.sort()
            if not ev and p != "_board" and not self.is_still:
                self.problems.append(f'part "{p}" is never drawn or shown, so it is visible from the start')
        for ev in self.var_ev.values(): ev.sort()
        # schedule items inside each drawn part: guide strokes, then other strokes, then text, in creation order
        self.sched = {}
        tier = lambda it: (2 if it.kind in ("text", "math", "image") else 0 if (it.kind == "path" and it.color in ("guide", "faint")) else 1)
        for p, ev in self.part_ev.items():
            first = next((e for e in ev if e[1] in ("draw", "show")), None)
            items = sorted([it for it in b.parts.get(p, []) if it.kind != "live"], key=lambda it: (tier(it), it.z))
            if not first:
                for it in items: self.sched[it.id] = (-1, 0.001)
                continue
            t0, kind, d = first
            if kind == "show" or not items:
                for it in items: self.sched[it.id] = (t0, 0.001)
                continue
            est = [min(1.4, max(0.2, len(it.s) / 26)) if it.kind == "text" else 0.6 if it.kind == "image"
                   else min(1.4, max(0.3, (it.bounds()[2] - it.bounds()[0]) / 400)) if it.kind == "math"
                   else min(1.2, max(0.15, it.length() / 700)) for it in items]
            f, t = d / (sum(est) + 0.04 * len(est)), t0
            for it, e in zip(items, est): self.sched[it.id] = (t, e * f); t += (e + 0.04) * f

    # --- state at time t
    def part_alpha(self, p, t):
        ev = self.part_ev.get(p, [])
        if not ev: return 1.0
        a = 0.0
        for t0, k, d in ev:
            if t < t0: break
            if k == "draw" and p in self.live_only: k, d = "show", 0.4       # a moving part fades in
            u = ease((t - t0) / d) if d > 0 else 1.0
            a = 1.0 if k == "draw" else a + (1 - a) * u if k == "show" else a * (1 - u)
        return a

    def var_value(self, name, t):
        v = self.b.vars[name]
        for t0, t1, val in self.var_ev.get(name, []):
            if t < t0: break
            v = val if t >= t1 or t1 <= t0 else v + (val - v) * ease((t - t0) / (t1 - t0))
        return v

    def V(self, t):
        f = lambda name: self.var_value(name, t)
        f.peak = lambda name, since=0.0: max(self.var_value(name, since + (t - since) * k / 60) for k in range(61)) if t > since else self.var_value(name, t)
        f.t = t
        return f

    # --- drawing one frame
    def draw_item(self, c, it, u, alpha):
        th = self.b.theme; d = Draw(c, th, alpha)
        if it.kind == "text":
            n = len(it.s) if u >= 1 else int(math.ceil(u * len(it.s)))
            left, y = n, it.y
            paint = d.paint(it.color, fill=True)
            for ln in it.lines():
                if left <= 0: break
                shown = ln[:left]; left -= len(ln) + 1
                F = fonts(); w = F.width(ln, it.size, it.bold, it.mono)
                x0 = it.x - (w if it.align == "right" else w / 2 if it.align == "center" else 0)
                draw_text_line(c, shown, x0, y, it.size, paint, it.bold, it.mono); y += it.size * LINE_H
            return
        if it.kind == "math":
            paint = d.paint(it.color, fill=True)
            if u >= 1: c.drawPath(it._path, paint); return
            r = it._path.computeTightBounds(); edge = r.left() + (r.width() + 30) * ease(u)
            c.save(); c.clipRect(skia.Rect.MakeLTRB(r.left() - 2, r.top() - 2, edge, r.bottom() + 2)); c.drawPath(it._path, paint); c.restore()
            return
        if it.kind == "image":
            c.save(); r = skia.Rect.MakeXYWH(it.x, it.y, it.w, it.size)
            c.drawImageRect(it.image, r, skia.SamplingOptions(skia.FilterMode.kLinear), skia.Paint(Alphaf=alpha * ease(u)))
            c.restore(); return
        path = it.path()
        glow = it.glow if it.glow is not None else (th.get("glow") and it.color not in ("guide", "faint", "muted", "ink"))
        if it.fill:
            if it.reveal in ("up", "right") and u < 1:
                r = path.computeTightBounds(); c.save()
                clip = (skia.Rect.MakeLTRB(r.left(), r.bottom() - r.height() * ease(u), r.right(), r.bottom()) if it.reveal == "up"
                        else skia.Rect.MakeLTRB(r.left(), r.top(), r.left() + r.width() * ease(u), r.bottom()))
                c.clipRect(clip); c.drawPath(path, d.paint(it.fill, fill=True)); c.restore()
                if it.width and it.width > 0.5: c.save(); c.clipRect(clip); d._stroke(path, it.color, it.width, it.dash, glow); c.restore()
                return
            c.drawPath(path, d.paint(it.fill, fill=True, alpha=ease(u)))          # fills fade in as the outline draws
            if it.width < 0.5: return
        if u < 1:
            m, seg, left = skia.PathMeasure(path, False), skia.Path(), it.length() * u
            while True:
                L = m.getLength()
                if left <= 0: break
                m.getSegment(0, min(L, left), seg, True); left -= L
                if not m.nextContour(): break
            path = seg
        d._stroke(path, it.color, it.width, it.dash, glow)
        if it.t == "arrow" and u >= 0.97:
            p = it.p; d._stroke(arrow_head(p[0], p[1], p[2], p[3], it.width), it.color, it.width, None, glow)

    def draw_mark(self, c, kind, part, t0, t1, t):
        box = self.b.box_of(part)
        if not box: return
        a = min(ease((t - t0) / 0.25), ease((t1 - t) / 0.2))
        if a <= 0: return
        d = Draw(c, self.b.theme, a); x0, y0, x1, y1 = box
        col, w = "highlight", 4
        if kind == "ring":
            cx, cy, rx, ry = ring_axes(box)
            p = skia.Path(); p.addOval(skia.Rect.MakeLTRB(cx - rx, cy - ry, cx + rx, cy + ry))
            m = skia.PathMeasure(p, False); seg = skia.Path(); m.getSegment(0, m.getLength() * min(1, ease((t - t0) / 0.35) * 1.04), seg, True)
            d._stroke(seg, col, w, None, True)
        elif kind == "trace":
            u = ease((t - t0) / 0.7)
            for it in self.b.parts.get(part) or self.b.aliases.get(part, []):
                if it.kind != "path": continue
                p = it.path()
                if u < 1:
                    m, seg, left = skia.PathMeasure(p, False), skia.Path(), it.length() * u
                    while True:
                        L = m.getLength()
                        if left <= 0: break
                        m.getSegment(0, min(L, left), seg, True); left -= L
                        if not m.nextContour(): break
                    p = seg
                d._stroke(p, col, max(5, (it.width or 3) + 3), None, True)
        elif kind == "box":
            r = skia.Rect.MakeLTRB(x0 - 12, y0 - 9, x1 + 12, y1 + 9)
            c.drawRRect(skia.RRect.MakeRectXY(r, 12, 12), d.paint(col, fill=True, alpha=0.12))
            p = skia.Path(); p.addRRect(skia.RRect.MakeRectXY(r, 12, 12)); d._stroke(p, col, w, None, True)
        else:
            u = ease((t - t0) / 0.3); d.line(x0, y1 + 7, x0 + (x1 - x0) * u, y1 + 7, col, w + 1, None, True)

    def frame(self, t, canvas, cache):
        b, th = self.b, self.b.theme
        c = canvas; c.save(); c.scale(self.scale, self.scale)
        c.clear(hex_color(th["bg"]))
        if th.get("grid"):
            gp = Draw(c, th).paint(th["grid"], 1)
            for x in range(0, LW + 1, 50): c.drawLine(x, 0, x, LH, gp)
            for y in range(0, LH + 1, 50): c.drawLine(0, y, LW, y, gp)
        V = self.V(t)
        for it in b.items:                                           # live parts drawn under the board
            if it.kind == "live" and it.layer == "under":
                a = self.part_alpha(it.part, t)
                if a > 0: it.fn(Draw(c, th, a), V, t)
        # settled items come from a cached transparent layer; items still drawing or fading are drawn live
        settled, active = [], []
        for it in b.items:
            if it.kind == "live": continue
            s0, sd = self.sched.get(it.id, (-1, 0.001))
            u = 1.0 if t >= s0 + sd else max(0.0, (t - s0) / sd)
            if u <= 0: continue
            a = self.part_alpha(it.part, t)
            if a <= 0: continue
            (settled if (u >= 1 and a >= 0.999) else active).append((it, u, a))
        key = tuple(it.id for it, _, _ in settled)
        if cache.get("key") != key:
            surf = skia.Surface(self.W, self.H); cc = surf.getCanvas(); cc.clear(skia.ColorTRANSPARENT); cc.scale(self.scale, self.scale)
            for it, u, a in settled: self.draw_item(cc, it, 1.0, 1.0)
            cache["key"], cache["img"] = key, surf.makeImageSnapshot()
        c.restore(); c.drawImage(cache["img"], 0, 0); c.save(); c.scale(self.scale, self.scale)
        for it, u, a in active: self.draw_item(c, it, u, a)
        for it in b.items:                                           # live parts on top
            if it.kind == "live" and it.layer != "under":
                a = self.part_alpha(it.part, t)
                if a > 0: it.fn(Draw(c, th, a), V, t)
        for kind, part, t0, t1 in self.marks:
            if t0 <= t <= t1: self.draw_mark(c, kind, part, t0, t1, t)
        c.restore()

    # --- outputs
    def check(self, quiet=False):
        """Print problems (unknown parts/variables, parts never shown, things off the board, digits in speech)."""
        out = list(self.problems)
        for it in self.b.items:
            bx = it.bounds()
            if bx and (bx[0] < -2 or bx[1] < -2 or bx[2] > LW + 2 or bx[3] > LH + 2):
                out.append(f"{it.id} runs off the board: {tuple(round(v) for v in bx)}")
        texts = [(it, ink_box(it)) for it in self.b.items if it.kind in ("text", "math") or (it.kind == "live" and it.w)]
        for i in range(len(texts)):
            for j in range(i + 1, len(texts)):
                (a, A), (c, C) = texts[i], texts[j]
                if min(A[2], C[2]) - max(A[0], C[0]) > 3 and min(A[3], C[3]) - max(A[1], C[1]) > 3:
                    na = (a.s or "moving part")[:24]; nc = (c.s or "moving part")[:24]
                    kinds = {a.kind, c.kind}
                    hint = ("the moving part's box= covers that area; move one or tighten box=" if "live" in kinds else
                            "tall formulas (fractions, sums, integrals with limits) reach above and below their line"
                            if "math" in kinds else "move one of them, or stack them with b.column()")
                    out.append(f'"{na}" (part {a.part}) overlaps "{nc}" (part {c.part}): {hint}')
        for ln in self.lines:
            if re.search(r"[0-9%=^/\\$<>*_{}|#@&+]", ln.text): out.append(f'digits or symbols in spoken text: "{ln.text[:50]}"')
        out += self.mark_problems()
        if quiet: return out
        for p in out: print("PROBLEM:", p)
        print(f"check: {len(self.lines)} sentences, {sum(len(l.cues) for l in self.lines)} cues, "
              f"{len(self.b.parts)} parts, timing: {self.timing}, {len(out)} problems")
        return out

    def mark_problems(self):
        """A ring, box or underline whose outline runs through text or a formula that is on screen at that moment."""
        out, seen = [], set()
        for op, part, t0, t1 in self.marks:
            if op == "trace" or (op, part) in seen: continue
            box = self.b.box_of(part)
            if not box: continue
            seen.add((op, part)); tm = t0 + 0.4; pts = mark_outline(op, box)
            for it in self.b.items:
                if it.kind not in ("text", "math"): continue
                s0, _ = self.sched.get(it.id, (-1, 0))
                if s0 > tm or self.part_alpha(it.part, tm) < 0.5: continue
                x0, y0, x1, y1 = it.bounds()
                if it.kind == "text": y0 += it.size * 0.15; y1 -= it.size * 0.15
                x0, y0, x1, y1 = x0 + 2, y0 + 2, x1 - 2, y1 - 2
                if any(x0 < x < x1 and y0 < y < y1 for x, y in pts):
                    hint = "; a [box] hugs a short wide label more tightly than a [ring]" if op == "ring" else ""
                    out.append(f'[{op} {part}] at {t0:.1f}s cuts through "{it.s[:30]}" (part {it.part}): move it or point at something else{hint}')
                    break
        return out

    def still(self, t, path=None):
        surf = skia.Surface(self.W, self.H); self.frame(t, surf.getCanvas(), {})
        img = surf.makeImageSnapshot()
        if path: img.save(str(path), skia.kPNG)
        return img

    def contact_sheet(self, path, cols=4, tw=480):
        """One thumbnail a moment after every cue, captioned with the sentence and cue: check marks land."""
        from PIL import Image, ImageDraw, ImageFont
        shots = []
        for i, ln in enumerate(self.lines):
            ts = sorted({round(self.cue_time(ln, c) + 0.6, 2) for c in ln.cues}) or [round((ln.start + ln.end) / 2, 2)]
            for t in ts: shots.append((t, f"{i + 1}. {ln.text[:44]}"))
        th = tw * 9 // 16; rows = math.ceil(len(shots) / cols)
        sheet = Image.new("RGB", (cols * tw, rows * (th + 40)), (24, 24, 24)); dr = ImageDraw.Draw(sheet)
        try: f = ImageFont.truetype("DejaVuSans.ttf", 14)
        except OSError: f = ImageFont.load_default()
        for k, (t, cap) in enumerate(shots):
            arr = self.still(t).toarray(colorType=skia.kRGBA_8888_ColorType)
            im = Image.fromarray(arr[:, :, :3]).resize((tw, th), Image.LANCZOS)
            x, y = (k % cols) * tw, (k // cols) * (th + 40)
            sheet.paste(im, (x, y)); dr.text((x + 6, y + th + 4), f"{t:5.1f}s  {cap}", fill="white", font=f)
        sheet.save(path); print("wrote", path, f"({len(shots)} moments)")

    def render(self, out="final.mp4", crf=18):
        """Draw every frame straight into ffmpeg (no image files), with the narration if there is one."""
        out = str(out); tmp = out[:-4] + ".part.mp4"
        n = int(math.ceil(self.total * self.fps))
        cmd = ["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgba", "-s", f"{self.W}x{self.H}", "-r", str(self.fps), "-i", "-"]
        if self.audio: cmd += ["-i", self.audio, "-filter_complex", "[1:a]apad[a]", "-map", "0:v", "-map", "[a]", "-c:a", "aac", "-b:a", "160k"]
        cmd += ["-c:v", "libx264", "-preset", "veryfast", "-crf", str(crf), "-pix_fmt", "yuv420p", "-t", f"{n / self.fps:.3f}", "-movflags", "+faststart", tmp]
        ff = subprocess.Popen(cmd, stdin=subprocess.PIPE)
        surf, cache = skia.Surface(self.W, self.H), {}
        import time; t0 = time.time()
        for i in range(n):
            self.frame(i / self.fps, surf.getCanvas(), cache)
            ff.stdin.write(surf.makeImageSnapshot().toarray(colorType=skia.kRGBA_8888_ColorType).tobytes())
        ff.stdin.close()
        if ff.wait(): sys.exit("ffmpeg failed")
        os.replace(tmp, out)
        print(f"wrote {out}: {n / self.fps:.1f}s, {self.W}x{self.H}, {'with narration' if self.audio else 'silent'}, rendered in {time.time() - t0:.1f}s")
        return out
