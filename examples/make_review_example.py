"""Builds examples/dirty-circle-reviewed.json: a worked example of the review workflow.

1. Load a workspace (here: the Dirty Circle worksheet).
2. Pretend a student answered page 2. In real use this is their handwriting; here the
   answers are typed in blue so the example is easy to read.
3. Check each answer with verify_math.py (SymPy).
4. Add a pinned "Review" pad: a copy of the page with ticks, circled mistakes and notes.

Run from the repository folder:   python examples/make_review_example.py   (needs: pip install sympy)
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "tools"))
from sketchpad import Workspace  # noqa: E402
from verify_math import equal, value  # noqa: E402

ws = Workspace.load(os.path.join(HERE, "dirty-circle.json"))
practice, key = ws.pads[0], ws.pads[1]
page = practice.pages[1]                      # PRACTICE 2/5: exact values

# question: (expression, student's answer, where the answer was written (x, y), answer-line box)
work = {
    "a": ("sin(5π/3)", "√3/2", (222, 392)),
    "b": ("cos(2π/3)", "−1/2", (605, 392)),
    "c": ("tan(7π/4)", "−1", (222, 459)),
    "d": ("sin(7π/6)", "1/2", (605, 459)),
}
for q, (expr, ans, (x, y)) in work.items():
    page.text(x, y, ans, 22, "blue", 140)     # stand-in for handwriting

review = ws.pad("Dirty Circle • Review", pinned=True, x=60, y=40)
rp = review.copy_page(page, title="REVIEW  •  page 2 of 5")
right = 0
for q, (expr, ans, (x, y)) in work.items():
    if equal(ans, expr):
        right += 1
        rp.tick(x + 120, y + 26)
    else:
        correct = str(value(expr)).replace("sqrt(3)", "√3").replace("-", "−")
        rp.circle_mistake(x - 4, y - 2, 70, 30, "%s = %s" % (expr, correct), note_w=170)
rp.note(25, 83, "%d of 4 right. Both misses are signs: find the quadrant first, then the reference angle." % right,
        "red", 14, 750)

key.minimized = True
ws.save(os.path.join(HERE, "dirty-circle-reviewed.json"))
print("saved examples/dirty-circle-reviewed.json  (%d of 4 right)" % right)
