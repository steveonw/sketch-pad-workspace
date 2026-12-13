"""
sketchpad.py: build Sketch Pad Workspace files (.json) without hand-placing coordinates.

Python 3.8+, standard library only. Open the saved file in Sketch Pads with **Open**.
See WORKSPACE_SCHEMA.md for the file format itself.

Quick start
-----------
    from sketchpad import Workspace
    import math

    ws = Workspace()
    pad = ws.pad("Practice")
    pg = pad.page("L")                        # 800 x 560
    pg.header("PRACTICE 1/2 • Unit circle", "Label the special angles.")
    pg.unit_circle(250, 300, 150, rays=True)
    pg.integral(470, 120, "sin x dx", lower="0", upper="π/3", label="a)")
    pg.answer_line(470, 200, 280)
    ax = pg.axes((470, 260, 300, 180), x=(0, math.pi), y=(-1, 1),
                 x_ticks=[(0, "0"), (math.pi / 2, "π/2"), (math.pi, "π")])
    ax.plot(math.cos)
    pg.footer("MY COURSE • Practice")

    key = ws.pad("Answer key", pinned=True, minimized=True)   # placed to the right automatically
    ...
    ws.save("my-worksheet.json")              # prints any layout warnings first

Reviewing finished work
-----------------------
    ws = Workspace.load("finished.json")      # a file saved from the app
    work = ws.pads[0]
    review = ws.pad("Review", pinned=True)
    pg = review.copy_page(work.pages[1], title="REVIEW 2/5")   # their ink, plus room for marks
    pg.circle_mistake(400, 380, 180, 40, "sign: cos(2π/3) = −1/2 (Q II)")
    pg.tick(760, 395)
    ws.save("finished-reviewed.json")

Coordinates are page units: (0, 0) is the top-left corner of the page, x grows right,
y grows down. One unit is one screen pixel at 100% zoom.
"""
import copy
import json
import math
import random

__all__ = ["Workspace", "Pad", "Page", "Axes", "PAGE_SIZES", "COLORS"]

PAGE_SIZES = {"S": (360, 260), "M": (560, 400), "L": (800, 560)}
COLORS = {
    "ink": "#111827", "blue": "#2563eb", "red": "#dc2626", "green": "#16a34a",
    "purple": "#9333ea", "orange": "#f59e0b",
    "muted": "#475569",   # secondary text
    "guide": "#94a3b8",   # diagram lines
    "faint": "#cbd5e1",   # table lines, answer lines
}
LINE_HEIGHT = 1.3        # text line height = size * 1.3 (same as the app)
CHAR_W = 0.52            # average glyph width / font size, used only to estimate wrapping
MAX_PADS, DEFAULT_PAGE_LIMIT = 5, 50


def _r(v):
    return round(float(v), 1)


def _color(c):
    return COLORS.get(c, c)


class Workspace:
    """A whole file: up to 5 pads."""

    def __init__(self, *, page_limit=DEFAULT_PAGE_LIMIT):
        if type(page_limit) is not int or page_limit < 1:
            raise ValueError("page_limit must be a positive integer")
        self.page_limit = page_limit
        self.pads = []
        self.images = {}
        self._n = 0
        self._prefix = "".join(random.choice("abcdefghjkmnpqrstuvwxyz") for _ in range(3))

    def _id(self):
        self._n += 1
        return "%s%05d" % (self._prefix, self._n)

    @classmethod
    def load(cls, path, *, page_limit=DEFAULT_PAGE_LIMIT):
        """Read a workspace file saved by the app (or by this module) so you can add to it."""
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        if not isinstance(data, dict) or not isinstance(data.get("pads"), list):
            raise ValueError("not a Sketch Pads workspace file")
        ws = cls(page_limit=page_limit)
        ws.images = dict(data.get("images") or {})
        for pd in data["pads"][:MAX_PADS]:
            pad = Pad(ws, pd.get("name", "Pad"), bool(pd.get("pinned")), bool(pd.get("min")),
                      pd.get("x", 8), pd.get("y", 8), pd.get("color", COLORS["ink"]),
                      pd.get("width", 2), pd.get("textSize", 20))
            pad.extra = {k: pd[k] for k in ("cur", "tool", "shape") if k in pd}
            for pg in pd.get("pages", []):
                page = Page(ws, pg.get("w", 800), pg.get("h", 560), pg.get("paper", "plain"))
                page.strokes = list(pg.get("strokes", []))
                page.texts = list(pg.get("texts", []))
                page.images = list(pg.get("images", []))
                pad.pages.append(page)
            ws.pads.append(pad)
        return ws

    def pad(self, name, pinned=False, minimized=False, x=None, y=8, color="ink", width=2, text_size=20):
        """Add a pad. Without x, each new pad is placed to the right of the previous one,
        so a practice pad and its answer key can sit side by side on a wide screen."""
        if len(self.pads) >= MAX_PADS:
            raise ValueError("a workspace holds at most 5 pads")
        if x is None:
            x = 8 if not self.pads else self.pads[-1].x + self.pads[-1]._width() + 16
        p = Pad(self, name, pinned, minimized, x, y, _color(color), width, text_size)
        self.pads.append(p)
        return p

    def to_dict(self):
        used = {i["img"] for p in self.pads for pg in p.pages for i in pg.images}
        return {"app": "sketch-pad-workspace", "version": 4,
                "pads": [p.to_dict() for p in self.pads],
                "images": {k: v for k, v in self.images.items() if k in used}}

    def check(self):
        """Return a list of layout warnings (text running off the page, overlapping text, ...)."""
        out = []
        for p in self.pads:
            for i, pg in enumerate(p.pages):
                out += ["%s, page %d: %s" % (p.name, i + 1, w) for w in pg.check()]
        return out

    def save(self, path, check=True):
        if check:
            for w in self.check():
                print("warning:", w)
        with open(path, "w", encoding="utf-8") as f:
            json.dump(self.to_dict(), f, ensure_ascii=False, indent=1)
        return path


class Pad:
    def __init__(self, ws, name, pinned, minimized, x, y, color, width, text_size):
        self.ws, self.name, self.pinned, self.minimized = ws, name, pinned, minimized
        self.x, self.y, self.color, self.width, self.text_size = x, y, color, width, text_size
        self.pages = []
        self.extra = {}

    def _width(self):
        return max([pg.w for pg in self.pages] or [PAGE_SIZES["L"][0]]) + 14

    def page(self, size="L", paper="plain", w=None, h=None):
        """Add a page: size "S", "M" or "L", or explicit w and h (160-4000).
        paper: "plain", "graph", "lined" or "dots"."""
        if len(self.pages) >= self.ws.page_limit:
            raise ValueError(f"this pad has reached its {self.ws.page_limit}-page limit")
        if w is None or h is None:
            w, h = PAGE_SIZES[size]
        pg = Page(self.ws, w, h, paper)
        self.pages.append(pg)
        return pg

    def copy_page(self, src, title=None, title_color="red"):
        """Add a copy of another page (paper, ink, shapes, text and pictures, with new ids).
        Useful for a review pad: copy the student's page, then add marks on top.
        title, if given, is written small in the top-right corner."""
        if len(self.pages) >= self.ws.page_limit:
            raise ValueError(f"this pad has reached its {self.ws.page_limit}-page limit")
        pg = Page(self.ws, src.w, src.h, src.paper)
        for attr in ("strokes", "texts", "images"):
            items = copy.deepcopy(getattr(src, attr))
            for it in items:
                it["id"] = self.ws._id()
            setattr(pg, attr, items)
        if title:
            pg.text(src.w - 220, 12, title, 14, title_color, 200)
        self.pages.append(pg)
        return pg

    def to_dict(self):
        d = {"name": self.name, "x": self.x, "y": self.y, "min": self.minimized, "pinned": self.pinned,
             "cur": 0, "tool": "pen", "shape": "line", "color": self.color, "width": self.width,
             "textSize": self.text_size, "pages": [pg.to_dict() for pg in self.pages]}
        d.update(self.extra)
        d["cur"] = min(d.get("cur", 0), max(0, len(self.pages) - 1))
        return d


class Page:
    """One page. Every drawing method returns the item it added (a dict you can still change)."""

    def __init__(self, ws, w, h, paper):
        self.ws, self.w, self.h, self.paper = ws, w, h, paper
        self.strokes, self.texts, self.images = [], [], []
        self.cursor = 94          # used by para(): where the next paragraph goes

    # ---------- text ----------
    def text(self, x, y, s, size=20, color="ink", w=None):
        """A text box. Its top-left corner is (x, y); lines wrap at width w
        (default: to the right margin). Use \\n for a line break."""
        if w is None:
            w = self.w - x - 24
        t = {"id": self.ws._id(), "x": _r(x), "y": _r(y), "w": _r(max(20, w)), "size": size,
             "c": _color(color), "s": s}
        self.texts.append(t)
        return t

    @staticmethod
    def text_height(s, size=20, w=750):
        """Estimated height of a text box (the app measures exactly; this errs a little high)."""
        lines = 0
        per_line = max(1, int(w / (size * CHAR_W)))
        for para in s.split("\n"):
            words, cur = para.split(" "), 0
            n = 1
            for word in words:
                add = len(word) + (1 if cur else 0)
                if cur and cur + add > per_line:
                    n += 1
                    cur = len(word)
                else:
                    cur += add
            lines += n
        return lines * size * LINE_HEIGHT

    def para(self, s, size=18, color="ink", x=25, w=None, gap=10):
        """Add text at the cursor and move the cursor below it. Handy for stacking questions."""
        t = self.text(x, self.cursor, s, size, color, w)
        self.cursor = t["y"] + self.text_height(s, size, t["w"]) + gap
        return t

    def header(self, title, subtitle=None, color="blue"):
        """Title at the top, optional subtitle, and a rule under them. Sets the cursor below."""
        self.text(24, 10, title, 26, color, self.w - 48)
        if subtitle:
            self.text(25, 48, subtitle, 16, "muted", self.w - 48)
        self.line(24, 79, self.w - 24, 79)
        self.cursor = 94

    def footer(self, s):
        """A rule and small text along the bottom of the page."""
        self.line(24, self.h - 35, self.w - 24, self.h - 35)
        self.text(25, self.h - 28, s, 13, "muted", self.w - 50)

    # ---------- shapes (native, resizable in the app) ----------
    def _stroke(self, t, p, color, width):
        s = {"id": self.ws._id(), "t": t, "c": _color(color), "w": width, "p": [_r(v) for v in p]}
        self.strokes.append(s)
        return s

    def line(self, x1, y1, x2, y2, color="guide", width=1.5):
        return self._stroke("line", [x1, y1, x2, y2], color, width)

    def arrow(self, x1, y1, x2, y2, color="ink", width=2):
        """A straight arrow; the head is at (x2, y2)."""
        return self._stroke("arrow", [x1, y1, x2, y2], color, width)

    def rect(self, x, y, w, h, color="guide", width=1.5):
        return self._stroke("rect", [x, y, x + w, y + h], color, width)

    def ellipse(self, x, y, w, h, color="guide", width=1.5):
        """An ellipse inside the box (x, y, w, h)."""
        return self._stroke("ellipse", [x, y, x + w, y + h], color, width)

    def circle(self, cx, cy, r, color="guide", width=1.5):
        return self.ellipse(cx - r, cy - r, 2 * r, 2 * r, color, width)

    def curve(self, points, color="ink", width=2):
        """A smooth curve that passes through every point [(x, y), ...] (at least 2).
        3 points give a simple arc. For graphs, use Axes.plot or more points."""
        flat = [v for pt in points for v in pt]
        if len(flat) < 4:
            raise ValueError("a curve needs at least 2 points")
        return self._stroke("curve", flat, color, width)

    def arc(self, cx, cy, r, start, end, color="ink", width=2, arrow=False, steps=None):
        """A circular arc. Angles are in radians, measured counterclockwise from the
        positive x-axis, as in math. arrow=True adds an arrowhead at the end."""
        steps = steps or max(3, int(abs(end - start) / (math.pi / 12)) + 1)
        pts = [(cx + r * math.cos(start + (end - start) * i / steps),
                cy - r * math.sin(start + (end - start) * i / steps)) for i in range(steps + 1)]
        c = self.curve(pts, color, width)
        if arrow:
            (x1, y1), (x2, y2) = pts[-2], pts[-1]
            L = max(9, width * 4)
            a = math.atan2(y2 - y1, x2 - x1)
            for da in (0.45, -0.45):
                self.line(x2, y2, x2 - L * math.cos(a - da), y2 - L * math.sin(a - da), color, width)
        return c

    def freehand(self, points, color="ink", width=2):
        """A pen stroke through the points (drawn like handwriting)."""
        return self._stroke("pen", [v for pt in points for v in pt], color, width)

    # ---------- recipes ----------
    def answer_line(self, x, y, w, color="faint"):
        return self.line(x, y, x + w, y, color, 1.5)

    def table(self, x, y, col_widths, row_heights, cells=None, size=18, header_color="blue",
              color="ink", line_color="faint", pad=12):
        """A grid. cells is a list of rows (lists of strings, None or "" for blank).
        Row 0 is drawn in header_color. Returns a dict with the cell boxes."""
        X = [x]
        for cw in col_widths:
            X.append(X[-1] + cw)
        Y = [y]
        for rh in row_heights:
            Y.append(Y[-1] + rh)
        for yy in Y:
            self.line(X[0], yy, X[-1], yy, line_color)
        for xx in X:
            self.line(xx, Y[0], xx, Y[-1], line_color)
        boxes = [[(X[c], Y[r], col_widths[c], row_heights[r]) for c in range(len(col_widths))]
                 for r in range(len(row_heights))]
        for r, row in enumerate(cells or []):
            for c, s in enumerate(row):
                if s:
                    bx, by, bw, bh = boxes[r][c]
                    self.text(bx + pad, by + (bh - size * LINE_HEIGHT) / 2, s, size,
                              header_color if r == 0 else color, bw - 2 * pad)
        return {"x": X, "y": Y, "boxes": boxes}

    def integral(self, x, y, expr, lower="", upper="", size=22, color="ink", label=None):
        """A definite integral laid out like  a)  ∫ with bounds  expr.
        (x, y) is the top-left of the line of text. Returns the x where the expression ends."""
        if label:
            self.text(x, y, label, size, color, size * 1.9)
            x += size * 1.95
        big, small = size * 1.5, size * 0.68
        self.text(x, y - size * 0.45, "∫", big, color, big * 1.1)
        bx = x + big * 0.8
        if upper:
            self.text(bx, y - size * 0.36, upper, small, color, small * 6)
        if lower:
            self.text(bx, y + size * 0.86, lower, small, color, small * 6)
        ex = bx + small * max(1.6, CHAR_W * max(len(upper), len(lower)) + 0.6)
        self.text(ex, y, expr, size, color, max(60, self.w - ex - 24))
        return ex + self.text_width(expr, size)

    @staticmethod
    def text_width(s, size):
        return len(s) * size * CHAR_W

    def unit_circle(self, cx, cy, r, rays=False, labels=False, quadrants=False, color="guide", label_color="blue"):
        """Axes plus a circle. rays=True draws the 30°/45°/60° rays in every quadrant.
        labels=True writes the axis angles and points, and the first-quadrant angles.
        quadrants=True writes I-IV outside the circle."""
        self.line(cx - r - 20, cy, cx + r + 20, cy, color, 1.6)
        self.line(cx, cy - r - 20, cx, cy + r + 20, color, 1.6)
        self.circle(cx, cy, r, color, 1.8)
        if rays:
            for q in range(4):
                for d in (30, 45, 60):
                    a = math.radians(d + 90 * q)
                    self.line(cx, cy, cx + r * math.cos(a), cy - r * math.sin(a), color, 1.1)
        if labels:
            fs = 15
            self.text(cx - 50, cy - r - 46, "π/2   (0, 1)", fs, "ink", 120)
            self.text(cx + r + 8, cy - fs * LINE_HEIGHT - 4, "0, 2π", fs, "ink", 60)
            self.text(cx + r + 8, cy + 6, "(1, 0)", fs, "ink", 60)
            self.text(cx - r - 70, cy - fs * LINE_HEIGHT - 4, "π", fs, "ink", 60)
            self.text(cx - r - 70, cy + 6, "(−1, 0)", fs, "ink", 64)
            self.text(cx - 50, cy + r + 24, "3π/2  (0, −1)", fs, "ink", 130)
            for d, s in ((30, "π/6"), (45, "π/4"), (60, "π/3")):
                a = math.radians(d)
                self.text(cx + (r + 8) * math.cos(a), cy - (r + 8) * math.sin(a) - fs, s, fs, label_color, 50)
        if quadrants:
            fs, o = 15, r * 0.95
            for s, sx, sy in (("I", 1, -1), ("II", -1, -1), ("III", -1, 1), ("IV", 1, 1)):
                self.text(cx + sx * o - (24 if sx < 0 else 0), cy + sy * o - (fs if sy < 0 else 0), s, fs, label_color, 30)

    def axes(self, box, x, y, x_ticks=(), y_ticks=(), x_label=None, y_label=None, color="guide", tick_size=13):
        """Axes in the box (left, top, width, height) for the ranges x=(min, max), y=(min, max).
        Ticks are [(value, "label"), ...]. Returns an Axes object whose .plot(f) draws a graph
        and whose .to_page(x, y) converts math coordinates to page units."""
        ax = Axes(self, box, x, y)
        X0, Y0 = ax.to_page(min(max(0, x[0]), x[1]), min(max(0, y[0]), y[1]))
        L, T, W, H = box
        self.line(L, Y0, L + W, Y0, color, 1.5)
        self.line(X0, T, X0, T + H, color, 1.5)
        for v, s in x_ticks:
            px, _ = ax.to_page(v, 0)
            self.line(px, Y0 - 4, px, Y0 + 4, color, 1.5)
            tw = self.text_width(s, tick_size) + 6
            self.text(px - tw / 2, Y0 + 7, s, tick_size, "muted", tw)
        for v, s in y_ticks:
            _, py = ax.to_page(0, v)
            self.line(X0 - 4, py, X0 + 4, py, color, 1.5)
            tw = self.text_width(s, tick_size) + 6
            self.text(X0 - 8 - tw, py - tick_size * 0.65, s, tick_size, "muted", tw)
        if x_label:
            self.text(L + W + 4, Y0 - tick_size - 6, x_label, tick_size + 2, "muted", self.text_width(x_label, tick_size + 2) + 6)
        if y_label:
            self.text(X0 - 10, T - (tick_size + 2) * LINE_HEIGHT - 2, y_label, tick_size + 2, "muted", 60)
        return ax

    # ---------- reading finished work ----------
    def handwriting(self, x=0, y=0, w=None, h=None):
        """Pen strokes (the person's ink) whose middle lies in the box; default: the whole page.
        Handy for finding the work that belongs to a question: pass the area under it."""
        w = self.w if w is None else w
        h = self.h if h is None else h
        out = []
        for s in self.strokes:
            if s.get("t") != "pen":
                continue
            xs, ys = s["p"][0::2], s["p"][1::2]
            cx, cy = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2
            if x <= cx <= x + w and y <= cy <= y + h:
                out.append(s)
        return out

    @staticmethod
    def bbox(items):
        """(x, y, w, h) around strokes and/or text boxes, or None."""
        xs, ys = [], []
        for it in items:
            if "p" in it:
                xs += it["p"][0::2]
                ys += it["p"][1::2]
            else:
                xs += [it["x"], it["x"] + it["w"]]
                ys += [it["y"], it["y"] + Page.text_height(it["s"], it["size"], it["w"])]
        if not xs:
            return None
        return (min(xs), min(ys), max(xs) - min(xs), max(ys) - min(ys))

    def questions(self):
        """Typed text on the page, top to bottom: [(y, x, text), ...]."""
        return sorted((t["y"], t["x"], t["s"]) for t in self.texts)

    # ---------- review marks ----------
    def circle_mistake(self, x, y, w, h, note=None, color="red", note_w=260, where="below"):
        """Red ellipse around (x, y, w, h), with an optional note "below" it (default) or to its "right"."""
        self.ellipse(x - 6, y - 6, w + 12, h + 12, color, 2.5)
        if note:
            if where == "right" and x + w + 14 + 80 <= self.w - 10:
                nx, ny = x + w + 14, y
            else:
                nx, ny = max(10, x - 6), y + h + 8
            self.text(nx, ny, note, 15, color, min(note_w, self.w - nx - 10))

    def note(self, x, y, s, color="red", size=15, w=260):
        return self.text(x, y, s, size, color, min(w, self.w - x - 10))

    def tick(self, x, y, size=22, color="green"):
        """A tick mark whose bottom point is near (x, y)."""
        return self.freehand([(x - size * 0.45, y - size * 0.45), (x, y), (x + size * 0.8, y - size * 0.9)], color, 3)

    def cross(self, x, y, size=18, color="red"):
        """An X centered on (x, y)."""
        h = size / 2
        self.line(x - h, y - h, x + h, y + h, color, 3)
        return self.line(x - h, y + h, x + h, y - h, color, 3)

    # ---------- checks ----------
    def check(self):
        warns = []
        boxes = []
        for t in self.texts:
            h = self.text_height(t["s"], t["size"], t["w"])
            x1, y1 = t["x"] + min(t["w"], self.text_width(max(t["s"].split("\n"), key=len), t["size"])), t["y"] + h
            boxes.append((t, (t["x"], t["y"], x1, y1)))
            if t["x"] < 0 or t["y"] < 0 or t["x"] + t["w"] > self.w + 1 or y1 > self.h + 1:
                warns.append('text "%s" runs off the page' % t["s"][:30])
            longest = max((w for w in t["s"].split()), key=len, default="")
            if self.text_width(longest, t["size"]) > t["w"]:
                warns.append('text "%s": the word "%s" is wider than its box' % (t["s"][:30], longest))
        for i in range(len(boxes)):
            for j in range(i + 1, len(boxes)):
                (a, A), (b, B) = boxes[i], boxes[j]
                ox = min(A[2], B[2]) - max(A[0], B[0])
                oy = min(A[3], B[3]) - max(A[1], B[1])
                if ox > 4 and oy > 4:
                    warns.append('text "%s" overlaps "%s"' % (a["s"][:24], b["s"][:24]))
        for s in self.strokes:
            xs, ys = s["p"][0::2], s["p"][1::2]
            if min(xs) < -1 or min(ys) < -1 or max(xs) > self.w + 1 or max(ys) > self.h + 1:
                warns.append("a %s runs off the page" % s["t"])
        return warns

    def to_dict(self):
        return {"w": self.w, "h": self.h, "paper": self.paper, "strokes": self.strokes,
                "images": self.images, "texts": self.texts}


class Axes:
    """Maps math coordinates into a box on the page (y up)."""

    def __init__(self, page, box, x, y):
        self.page, self.box, self.x, self.y = page, box, x, y

    def to_page(self, xv, yv):
        L, T, W, H = self.box
        return (L + (xv - self.x[0]) / (self.x[1] - self.x[0]) * W,
                T + (self.y[1] - yv) / (self.y[1] - self.y[0]) * H)

    def plot(self, f, x_min=None, x_max=None, samples=24, color="blue", width=2.5):
        """Graph y = f(x) as one smooth curve. Use more samples for wiggly functions.
        For functions with breaks (like tan x), plot each continuous piece separately."""
        a = self.x[0] if x_min is None else x_min
        b = self.x[1] if x_max is None else x_max
        pts = [self.to_page(a + (b - a) * i / samples, f(a + (b - a) * i / samples)) for i in range(samples + 1)]
        return self.page.curve(pts, color, width)

    def point(self, xv, yv, label=None, color="ink", r=3):
        px, py = self.to_page(xv, yv)
        self.page.circle(px, py, r, color, 2)
        if label:
            self.page.text(px + 6, py - 20, label, 13, color, 80)
