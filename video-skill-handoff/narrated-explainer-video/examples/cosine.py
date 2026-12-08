"""Cosine is a shadow: a math explainer with a moving point, a traced graph and rings on cue.
python cosine.py <kokoro-folder> [out-folder]"""
import math, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
from board import Board, Video, fonts
from lesson import Lesson
from math_pack import unit_circle, axes, on_circle

TAU = 2 * math.pi
b = Board("dark")
CX, CY, R = 430, 540, 250

with b.part("title"):
    b.text(80, 48, "Cosine is a shadow", 58, bold=True)
    b.text(82, 128, "the x-coordinate of a point on the unit circle", 28, "muted")
with b.part("circle"):
    unit_circle(b, CX, CY, R, points=False, color="guide")
with b.part("radius"):
    b.line(CX, CY, CX + R, CY, "accent", 5)
    b.text(CX + R / 2, CY + 14, "1", 30, "accent", align="center")
with b.part("formula"):
    f = b.text(900, 230, "x = cos θ", 46, bold=True)
ax_box = (900, 400, 600, 250)
with b.part("graph"):
    ax = axes(b, ax_box, x=(0, TAU), y=(-1, 1),
              x_ticks=[(math.pi / 2, "π/2"), (math.pi, "π"), (3 * math.pi / 2, "3π/2"), (TAU, "2π")],
              y_ticks=[(1, "1"), (-1, "−1")], x_label="θ", y_label="cos θ")
b.alias("halfpi", ax.ticks["π/2"]); b.alias("threehalfpi", ax.ticks["3π/2"])
with b.part("takeaway"):
    b.text(900, 760, "cos θ is the shadow of the point on the x-axis", 36, "accent", w=620, bold=True)

b.var("theta", 0); b.var("lap", 0); b.var("pulse", 0)
wrap = lambda th: th % TAU if (th % TAU) > 1e-6 or th < 1e-6 else TAU

def wedge(d, v, t):
    d.wedge(CX, CY, R, 0, wrap(v("theta")), "fill")
def point(d, v, t):
    th = v("theta"); px, py = on_circle(CX, CY, R, th); m = wrap(th)
    d.line(CX, CY, px, py, "ink", 3, alpha=0.8)
    d.arc(CX, CY, 62, 0, m, "accent", 3)
    d.text(*on_circle(CX, CY, 92, m / 2), "θ", 34, "accent", align="center", bold=True, middle=True)
    d.dot(px, py, 12, "red")
def shadow(d, v, t):
    th = v("theta"); px, py = on_circle(CX, CY, R, th); c = math.cos(th)
    d.line(px, CY, px, py, "orange", 3, dash=(10, 8))
    d.line(CX, CY, px, CY, "blue", 9 + 5 * v("pulse") * (0.5 + 0.5 * math.sin(t * 8)), glow=True)
    d.text(CX + (px - CX) / 2, CY + 16, "cos θ", 30, "blue", align="center", bold=True, alpha=min(1, abs(c) * 4))
def value(d, v, t):
    c = math.cos(v("theta")); s = "0.00" if abs(c) < 0.005 else f"{c:.2f}".replace("-", "−")
    d.text(900 + fonts().width("x = cos θ ", 46, True), 230, "= " + s, 46, "ink")
def trace(d, v, t):
    lap = v("lap"); ax.trace(d, math.cos, lap)
    if lap > 0.01:
        th = v("theta"); m = min(th, lap) if th <= TAU else wrap(th)
        x0, y0 = ax.to_px(m, 0); x1, y1 = ax.to_px(m, math.cos(m))
        d.line(x0, y0, x1, y1, "blue", 9, alpha=0.45)          # the shadow, standing up on the graph
        d.dot(x1, y1, 9, "red")

with b.part("wedge"): b.live(wedge, layer="under")
with b.part("point"): b.live(point)
with b.part("shadow"): b.live(shadow)
with b.part("value"): b.live(value)
with b.part("trace"): b.live(trace)

SCRIPT = """
# Cosine is a shadow
[draw title 1s] This is the unit circle, [draw circle] with radius one. [draw radius 0.6s]
[hide radius] Pick a point on it, [show point] [show wedge] at angle [go theta pi/3 1.2s] theta.
Its [show shadow] x coordinate is [draw formula 0.6s] [show value] [ring formula] cosine theta.
[go theta 0 0.6s] Now let the point [draw graph 1.6s] [show trace] [go theta 2pi 7s] [go lap 2pi 7s] travel all the way around.
Plotting that x coordinate against theta draws the cosine curve.
It crosses zero at [go theta 5pi/2 0.9s ending] [ring halfpi] pi over two,
and again at [go theta 7pi/2 1.1s ending] [ring threehalfpi] three pi over two.
[go theta 13pi/3 1.2s] So cosine is just the [draw takeaway] [go pulse 1 0.4s] shadow of the point on the x axis.
"""
if __name__ == "__main__":
    out = Path(sys.argv[2] if len(sys.argv) > 2 else "out_cosine"); out.mkdir(exist_ok=True)
    L = Lesson("Cosine is a shadow")
    L.scene("Cosine is a shadow", b, SCRIPT)                 # one scene is a short piece; add more scenes for a longer one
    L.narrate(sys.argv[1], workdir=out)
    if not L.check():
        L.contact_sheets(out / "sheets")
        L.render(out / "cosine.mp4")
