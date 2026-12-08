"""General explainer pieces for board.py: labelled boxes and flows, arrows between boxes, bullet lists,
timelines, bar charts and picture callouts. Each piece creates named parts so cues can draw them in turn."""
import math

from board import LINE_H, fonts


def label_box(b, x, y, w, h, text, color="ink", fill="fill", size=30, radius=18, bold=False, text_color=None):
    """A rounded box with wrapped, centered text. Returns (x, y, w, h)."""
    b.rect(x, y, w, h, color, 3, fill=fill, radius=radius)
    lines = fonts().wrap(text, size, w - 36, bold)
    b.text(x + w / 2, y + (h - len(lines) * size * LINE_H) / 2, text, size, text_color or color, w=w - 36, align="center", bold=bold)
    return (x, y, w, h)


def connect(b, A, B, color="ink", gap=14, width=3.5):
    """Arrow from box A to box B (boxes as (x, y, w, h)), leaving and entering through the facing sides."""
    (ax, ay, aw, ah), (bx, by, bw, bh) = A, B
    acx, acy, bcx, bcy = ax + aw / 2, ay + ah / 2, bx + bw / 2, by + bh / 2
    if abs(bcx - acx) * ah >= abs(bcy - acy) * aw:          # mostly sideways
        s = 1 if bcx > acx else -1
        return b.arrow(acx + s * (aw / 2 + gap), acy, bcx - s * (bw / 2 + gap), bcy, color, width)
    s = 1 if bcy > acy else -1
    return b.arrow(acx, acy + s * (ah / 2 + gap), bcx, bcy - s * (bh / 2 + gap), color, width)


def flow(b, steps, x, y, w=300, h=130, gap=100, direction="right", prefix="step", arrow_prefix="arrow", **box):
    """Boxes in a row (or column, direction="down") joined by arrows.
    Parts: step1, step2, ... and arrow2, arrow3, ... (arrowN points INTO stepN). Returns the boxes."""
    boxes = []
    for i, s in enumerate(steps):
        bx, by = (x + i * (w + gap), y) if direction == "right" else (x, y + i * (h + gap))
        with b.part(f"{prefix}{i + 1}"): boxes.append(label_box(b, bx, by, w, h, s, **box))
        if i:
            with b.part(f"{arrow_prefix}{i + 1}"): connect(b, boxes[i - 1], boxes[i])
    return boxes


def bullets(b, x, y, items, size=34, gap=20, w=700, prefix="bullet", color="ink", marker_color="accent"):
    """A list; each item is its own part (bullet1, bullet2, ...). Returns the y below the list."""
    F = fonts()
    for i, s in enumerate(items):
        with b.part(f"{prefix}{i + 1}"):
            b.dot(x + 8, y + size * LINE_H / 2, size * 0.16, marker_color)
            b.text(x + 34, y, s, size, color, w=w - 34)
        y += len(F.wrap(s, size, w - 34)) * size * LINE_H + gap
    return y


def timeline(b, x, y, w, events, prefix="event", line_part="timeline", color="guide", size=26, sub_size=22):
    """A horizontal timeline: part "timeline" is the line; each event (label, sub) is part event1, event2, ...
    Labels alternate above and below the line."""
    with b.part(line_part): b.arrow(x, y, x + w, y, color, 3)
    n = len(events)
    for i, ev in enumerate(events):
        label, sub = (ev, None) if isinstance(ev, str) else ev
        px = x + 40 + (w - 120) * (i / max(1, n - 1))
        with b.part(f"{prefix}{i + 1}"):
            b.dot(px, y, 9, "accent")
            up = i % 2 == 0
            b.line(px, y - 12 if up else y + 12, px, y - 50 if up else y + 50, color, 2)
            ty = y - 60 - size * LINE_H - (sub_size * LINE_H if sub else 0) if up else y + 60
            b.text(px, ty, label, size, "ink", align="center", bold=True)
            if sub: b.text(px, ty + size * LINE_H, sub, sub_size, "muted", align="center")


def bar_chart(b, box, data, prefix="bar", axis_part="chart", color="blue", vmax=None, value_fmt="{:g}", size=24):
    """Bars that grow upward when drawn. data = [(label, value), ...]; parts chart, bar1, bar2, ..."""
    L, T, W, H = box
    vmax = vmax or max(v for _, v in data) * 1.1
    with b.part(axis_part): b.line(L, T + H, L + W, T + H, "guide", 3)
    n, slot = len(data), W / len(data)
    for i, (lab, v) in enumerate(data):
        bw, bh = slot * 0.6, H * v / vmax; bx = L + slot * i + slot * 0.2
        with b.part(f"{prefix}{i + 1}"):
            b.rect(bx, T + H - bh, bw, bh, color, 0.01, fill=color, radius=6, reveal="up")
            b.text(bx + bw / 2, T + H + 10, lab, size, "muted", align="center")
            b.text(bx + bw / 2, T + H - bh - size * LINE_H - 6, value_fmt.format(v), size, "ink", align="center", bold=True)


def callouts(b, image_path, box, points, prefix="callout", picture_part="picture", color="highlight", size=28):
    """A picture with labelled pointers. points = [(fx, fy, label, side), ...] where fx, fy are 0..1 positions
    on the picture and side is "left" or "right" (where the label goes). Parts: picture, callout1, ..."""
    L, T, W, H = box
    with b.part(picture_part): b.image(image_path, L, T, W, H)
    for i, (fx, fy, label, side) in enumerate(points):
        px, py = L + fx * W, T + fy * H
        lx = L - 40 if side == "left" else L + W + 40
        with b.part(f"{prefix}{i + 1}"):
            b.dot(px, py, 8, color)
            b.line(px, py, lx, py, color, 2.5)
            b.text(lx + (-12 if side == "left" else 12), py - size * LINE_H / 2, label, size, "ink",
                   align="right" if side == "left" else "left", bold=True)
