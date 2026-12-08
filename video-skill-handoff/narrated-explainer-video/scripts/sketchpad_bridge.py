"""Optional bridge to Sketch Pads (github.com/steveonw/sketch-pad-workspace): export a board to fix it by hand,
then import it back. Part names live in item ids ("circle-0003"), which Sketch Pads keeps when you edit."""
import json, re

from board import LH, LW, Board


def to_sketchpad(b, path, name="Video board"):
    """Write the board as a one-page Sketch Pads workspace (1600 x 900). Live (moving) parts, fills and
    pictures are not exported; rounded corners become square."""
    th = b.theme; col = lambda c: th.get(c, c) if c else th["ink"]
    strokes, texts = [], []
    for it in b.items:
        if it.kind == "path":
            t = "pen" if it.t == "polyline" else it.t
            strokes.append({"id": it.id, "t": t, "c": col(it.color)[:7], "w": round(max(0.5, it.width or 1), 1), "p": [round(v, 1) for v in it.p]})
        elif it.kind == "text":
            w = it.w or max(40, it.bounds()[2] - it.bounds()[0] + 8)
            x = it.bounds()[0]
            texts.append({"id": it.id, "x": round(x, 1), "y": round(it.y, 1), "w": round(w, 1), "size": it.size, "c": col(it.color)[:7], "s": it.s})
    ws = {"app": "sketch-pad-workspace", "version": 3, "images": {}, "pads": [{
        "name": name, "x": 8, "y": 8, "min": False, "pinned": False, "cur": 0, "tool": "pen", "shape": "line",
        "color": th["ink"][:7], "width": 2, "textSize": 20,
        "pages": [{"w": LW, "h": LH, "paper": "plain", "strokes": strokes, "texts": texts, "images": []}]}]}
    with open(path, "w", encoding="utf-8") as f: json.dump(ws, f, ensure_ascii=False)
    return path


def from_sketchpad(path, b=None, theme="light", pad=0, page=0):
    """Read a Sketch Pads page into a Board (new or given), scaled to fit 1600 x 900. Items whose id looks
    like "part-0001" go back into that part; everything else goes into part "_board"."""
    b = b or Board(theme)
    pg = json.load(open(path, encoding="utf-8"))["pads"][pad]["pages"][page]
    k = min(LW / pg["w"], LH / pg["h"])
    part = lambda i: (re.match(r"^(.*)-\d+$", str(i)) or [None, "_board"])[1]
    for s in pg.get("strokes", []):
        if s.get("t") == "erase": continue
        with b.part(part(s.get("id"))):
            t = "polyline" if s["t"] == "pen" else s["t"]
            b._shape(t, [v * k for v in s["p"]], s.get("c", "ink"), s.get("w", 2) * k)
    for t in pg.get("texts", []):
        with b.part(part(t.get("id"))):
            b.text(t["x"] * k, t["y"] * k, t["s"], t["size"] * k, t.get("c", "ink"), w=t["w"] * k)
    return b
