"""Math pieces for board.py: unit circle, axes with plots, and helpers for moving points."""
import math

from board import LINE_H, fonts


def unit_circle(b, cx, cy, r, points=True, angles=False, rays=False, color="guide", label_color="muted", size=26):
    """Axes and a circle. points=True labels (1, 0), (0, 1), ...; angles=True labels 0, π/2, π, 3π/2.
    rays=True adds the 30°/45°/60° rays in every quadrant. Returns {"right": item, "top": ..., ...} labels."""
    b.line(cx - r - 40, cy, cx + r + 40, cy, color, 2.5)
    b.line(cx, cy + r + 40, cx, cy - r - 40, color, 2.5)
    b.circle(cx, cy, r, color, 3)
    if rays:
        for q in range(4):
            for d in (30, 45, 60):
                a = math.radians(d + 90 * q); b.line(cx, cy, cx + r * math.cos(a), cy - r * math.sin(a), color, 1.6)
    out, lh = {}, size * LINE_H
    if points or angles:
        def lab(key, s, x, y, align):
            out[key] = b.text(x, y, s, size, label_color, align=align)
        P = lambda pt, ang: " ".join(x for x in ((ang if angles else ""), (pt if points else "")) if x)
        lab("right", P("(1, 0)", "0"), cx + r + 12, cy + 8, "left")
        lab("top", P("(0, 1)", "π/2"), cx + 14, cy - r - lh - 8, "left")
        lab("left", P("(−1, 0)", "π"), cx - r - 12, cy + 8, "right")
        lab("bottom", P("(0, −1)", "3π/2"), cx + 14, cy + r + 8, "left")
    return out


def on_circle(cx, cy, r, a):
    """Screen point at math angle a (radians, counterclockwise from +x)."""
    return cx + r * math.cos(a), cy - r * math.sin(a)


class Axes:
    """Maps math coordinates into a box on the board (y up)."""
    def __init__(self, b, box, x, y):
        self.b, self.box, self.x, self.y, self.ticks = b, box, x, y, {}

    def to_px(self, xv, yv):
        L, T, W, H = self.box
        return L + (xv - self.x[0]) / (self.x[1] - self.x[0]) * W, T + (self.y[1] - yv) / (self.y[1] - self.y[0]) * H

    def plot(self, f, x0=None, x1=None, samples=48, color="blue", width=4):
        """The graph of f as a board item (draws on with [draw ...])."""
        a = self.x[0] if x0 is None else x0; z = self.x[1] if x1 is None else x1
        return self.b.curve([self.to_px(a + (z - a) * i / samples, f(a + (z - a) * i / samples)) for i in range(samples + 1)], color, width)

    def trace(self, d, f, upto, x0=None, color="blue", width=4, samples=120, glow=True):
        """In a live part: draw f from x0 up to x = upto (a graph being traced)."""
        a = self.x[0] if x0 is None else x0
        if upto <= a: return
        d.curve([self.to_px(a + (upto - a) * i / samples, f(a + (upto - a) * i / samples)) for i in range(samples + 1)], color, width, glow=glow)

    def dot(self, d, xv, yv, color="red", r=8):
        d.dot(*self.to_px(xv, yv), r, color)


def axes(b, box, x, y, x_ticks=(), y_ticks=(), x_label=None, y_label=None, color="guide", label_color="muted", tick_size=24):
    """Axes in box (left, top, width, height) for ranges x=(min, max), y=(min, max).
    Ticks are [(value, "label"), ...]. Returns an Axes; ax.ticks["π/2"] is that tick's label item (for b.alias)."""
    ax = Axes(b, box, x, y)
    X0, Y0 = ax.to_px(min(max(0, x[0]), x[1]), min(max(0, y[0]), y[1]))
    L, T, W, H = box
    b.line(L, Y0, L + W + 20, Y0, color, 2.5)
    b.line(X0, T + H + 10, X0, T - 10, color, 2.5)
    for v, s in x_ticks:
        px, _ = ax.to_px(v, 0); b.line(px, Y0 - 7, px, Y0 + 7, color, 2.5)
        ax.ticks[s] = b.text(px, Y0 + 12, s, tick_size, label_color, align="center")
    for v, s in y_ticks:
        _, py = ax.to_px(0, v); b.line(X0 - 7, py, X0 + 7, py, color, 2.5)
        ax.ticks[s] = b.text(X0 - 14, py - tick_size * LINE_H / 2, s, tick_size, label_color, align="right")
    if x_label: ax.ticks["_x"] = b.text(L + W + 30, Y0 - tick_size * LINE_H / 2, x_label, tick_size + 4, label_color)
    if y_label: ax.ticks["_y"] = b.text(X0, T - 22 - (tick_size + 4) * LINE_H, y_label, tick_size + 4, label_color, align="center")
    return ax
