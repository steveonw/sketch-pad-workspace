"""Builds examples/sample-worksheet.json with tools/sketchpad.py.

Run from the repository folder:   python examples/make_sample.py
"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "tools"))
from sketchpad import Workspace  # noqa: E402

ws = Workspace()
FOOT = "SAMPLE WORKSHEET  •  made with tools/sketchpad.py"

# ---------------- practice pad ----------------
pad = ws.pad("Sample • Practice")

pg = pad.page("L")
pg.header("PRACTICE 1/2  •  Circle and graph", "Label the circle, then read the graph.")
pg.unit_circle(230, 315, 150)
pg.text(24, 94, "1. Label the axis points and the first-quadrant angles.", 17, w=420)
pg.para("2. Where does cos t change sign on [0, π]?", 18, x=470, w=306)
pg.cursor = 150
ax = pg.axes((480, 170, 270, 150), x=(0, math.pi), y=(-1, 1),
             x_ticks=[(math.pi / 2, "π/2"), (math.pi, "π")], y_ticks=[(1, "1"), (-1, "−1")],
             x_label="t", y_label="v(t)")
ax.plot(math.cos)
pg.text(470, 360, "t = ", 18)
pg.answer_line(505, 382, 120)
pg.text(470, 410, "3. Shade where v(t) < 0.", 18, w=300)
pg.footer(FOOT)

pg = pad.page("L")
pg.header("PRACTICE 2/2  •  Integrals and a table", "Exact answers, no calculator.")
end = pg.integral(25, 110, "sin x dx", lower="0", upper="π/3", label="a)")
pg.answer_line(end + 20, 135, 200)
end = pg.integral(25, 180, "cos x dx", lower="0", upper="π/6", label="b)")
pg.answer_line(end + 20, 205, 200)
pg.table(25, 260, [130, 120, 120, 120, 120, 120], [44, 52, 52],
         [["Angle", "0", "π/6", "π/4", "π/3", "π/2"], ["sin θ"], ["cos θ"]])
pg.text(25, 430, "Draw: an arrow from sin to cos, then a curve through three points of your choice.", 17, "muted")
pg.footer(FOOT)

# ---------------- answer key (pinned, minimized, placed to the right) ----------------
key = ws.pad("Sample • Answer key", pinned=True, minimized=True)

pg = key.page("L")
pg.header("KEY 1/2  •  Circle and graph", "Axis points first; the angles follow by symmetry.", color="green")
pg.unit_circle(230, 315, 150, rays=True, labels=True, quadrants=True)
pg.text(470, 110, "cos t changes sign at t = π/2", 18, "green", 300)
ax = pg.axes((480, 170, 270, 150), x=(0, math.pi), y=(-1, 1),
             x_ticks=[(math.pi / 2, "π/2"), (math.pi, "π")], y_ticks=[(1, "1"), (-1, "−1")],
             x_label="t", y_label="v(t)")
ax.plot(math.cos)
ax.point(math.pi / 2, 0, "zero", "red")
pg.text(470, 360, "v(t) < 0 for π/2 < t ≤ π", 18, "green", 300)
pg.footer(FOOT)

pg = key.page("L")
pg.header("KEY 2/2  •  Integrals and a table", "Antiderivative first, then F(b) − F(a).", color="green")
pg.integral(25, 110, "sin x dx", lower="0", upper="π/3", label="a)", color="blue")
pg.text(330, 110, "= −cos(π/3) + cos 0 = 1/2", 20, "green", 440)
pg.integral(25, 180, "cos x dx", lower="0", upper="π/6", label="b)", color="blue")
pg.text(330, 180, "= sin(π/6) − sin 0 = 1/2", 20, "green", 440)
pg.table(25, 260, [130, 120, 120, 120, 120, 120], [44, 52, 52],
         [["Angle", "0", "π/6", "π/4", "π/3", "π/2"],
          ["sin θ", "0", "1/2", "√2/2", "√3/2", "1"],
          ["cos θ", "1", "√3/2", "√2/2", "1/2", "0"]])
pg.arrow(60, 450, 200, 450, "blue")
pg.curve([(260, 470), (340, 420), (420, 470)], "green")
pg.footer(FOOT)

ws.save(os.path.join(HERE, "sample-worksheet.json"))
print("saved examples/sample-worksheet.json")
