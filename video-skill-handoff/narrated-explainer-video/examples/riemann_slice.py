"""Four scenes of "Riemann sums: area the long way" (the test slice): drawn scenes, typeset formulas that
write on, error shading in two colours, a live counter, a still recap scene with a quiz countdown.
python riemann_slice.py <kokoro-folder> [out-folder]"""
import math, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
from board import Board
from lesson import Lesson
from math_pack import axes

f = lambda x: x * x
EXTRA, MISSING = "#ff6b6b80", "#ffb15a80"        # area a rectangle adds / leaves out: two colours, never the bar colour
RX = 790                                          # left edge of the right-hand column


def graph(b, part="graph", x_top=2.12):
    """Axes for y = x^2 on [0, 2] and the curve. Returns the Axes."""
    with b.part(part):
        ax = axes(b, (130, 190, 540, 470), (0, 2.25), (0, 4.6),
                  x_ticks=[(v, f"{v:g}") for v in (0, 0.5, 1, 1.5, 2)], y_ticks=[(v, str(v)) for v in (1, 2, 3, 4)])
        ax.plot(f, 0, x_top, color="blue", width=4.5)
        b.math(ax.to_px(0.35, 3.9)[0], ax.to_px(0.35, 3.9)[1], r"$y = x^2$", 30, "blue")
    return ax


# ---------------------------------------------------------------- scene 3: step one, the width
s3 = Board("dark")
with s3.part("title"): s3.math(70, 40, r"Example: $f(x) = x^2$ on $[0,\,2]$ with $n = 4$", 44, bold=True)
ax3 = graph(s3)
Y0 = ax3.to_px(0, 0)[1]
col = s3.column(RX, 200, gap=44)                 # the right-hand column: stacked by real ink height, never colliding
col.row([("a_v", r"$a = 0,$"), ("b_v", r"$b = 2,$"), ("n_v", r"$n = 4$")], 36, spacing=22)
col.row([("dx1", r"$\Delta x = \dfrac{b-a}{n}$"), ("dx2", r"$= \dfrac{2-0}{4}$"), ("dx3", r"$= \dfrac{1}{2}$")], 38, "accent")
col.math("rule", r"Points: start at $0$, then keep adding $\dfrac{1}{2}$", 30, "muted")
for k in range(5):
    x = ax3.to_px(k / 2, 0)[0]
    with s3.part(f"p{k}"):
        if k:
            x_prev = ax3.to_px((k - 1) / 2, 0)[0]
            s3.curve([(x_prev, Y0 - 4), ((x_prev + x) / 2, Y0 - 46), (x, Y0 - 4)], "accent", 2.5, dash=[6, 6])
        s3.dot(x, Y0, 9, "accent")
        s3.math(x, Y0 + 46, rf"$x_{k}$", 30, "accent", align="center")
with s3.part("strips"):
    for k in range(1, 5):
        x, y = ax3.to_px(k / 2, f(k / 2)); s3.line(x, Y0, x, y, "guide", 2, dash=[7, 7])
with s3.part("halves"):
    for k in range(4):
        xa, xb = ax3.to_px(k / 2, 0)[0] + 6, ax3.to_px((k + 1) / 2, 0)[0] - 6; xm = (xa + xb) / 2
        s3.arrow(xm, Y0 + 112, xa, Y0 + 112, "green", 2.5); s3.arrow(xm, Y0 + 112, xb, Y0 + 112, "green", 2.5)
        s3.math(xm, Y0 + 116, r"$\frac{1}{2}$", 28, "green", align="center")
col.math("strips_text", r"$4$ strips, each $\dfrac{1}{2}$ wide", 34, "green")
col.text("watch", "Watch out: 5 points, but only 4 rectangles", 32, "highlight", bold=True, gap=60)
col.text("question", "Which point in each strip sets the height?", 30, "muted")

S3 = """
[draw title 0.8s] [draw graph 1.6s] Let's use four rectangles, so [draw a_v 0.4s] a is zero, [draw b_v 0.4s] b is two, and [draw n_v 0.4s] n is four.
[draw dx1 0.9s] Delta x is [draw dx2 0.8s] two minus zero, divided by four, [draw dx3 0.5s] which is one half.
Start at [draw p0 0.4s] zero and keep adding [draw rule 1.2s] one half.
That gives the points zero, [draw p1 0.5s] one half, [draw p2 0.5s] one, [draw p3 0.5s] one and a half, and [draw p4 0.5s] two.
These points cut the interval [draw strips 1s] into four strips, [draw halves 1s] [draw strips_text 0.9s] each one half wide.
[draw watch 0.9s] Watch out: there are five points, [box watch] but only four rectangles.
Next, we decide [draw question 1s] which point in each strip sets the height.
"""

# ---------------------------------------------------------------- scene 6: the midpoint sum
s6 = Board("dark")
with s6.part("title"): s6.math(70, 40, r"Midpoint sum $M_4$: height from each strip's center", 44, bold=True)
ax6 = graph(s6)
Y0 = ax6.to_px(0, 0)[1]
with s6.part("graph"):
    for k in range(1, 5):
        x, y = ax6.to_px(k / 2, f(k / 2)); s6.line(x, Y0, x, y, "faint", 2, dash=[7, 7])
with s6.part("labels"):
    s6.math(RX, 190, r"$x$", 34, "muted"); s6.math(RX, 285, r"$x^2$", 34, "muted")
COLS = [RX + 120 + 135 * k for k in range(4)]
for k in range(4):
    m = 0.25 + 0.5 * k; num = 1 + 2 * k
    with s6.part(f"m{k + 1}"):
        s6.dot(*ax6.to_px(m, 0), 8, "purple")
        s6.math(COLS[k], 190, rf"$\dfrac{{{num}}}{{4}}$", 34, "purple", align="center")
    with s6.part(f"r{k + 1}"):
        (x0, ytop), (x1, _) = ax6.to_px(m - 0.25, f(m)), ax6.to_px(m + 0.25, 0)
        s6.rect(x0, ytop, x1 - x0, Y0 - ytop, "purple", 2.5, fill="#c792ea38", reveal="up")
        s6.dot(*ax6.to_px(m, f(m)), 7, "purple")
        s6.math(COLS[k], 285, rf"$\dfrac{{{num * num}}}{{16}}$", 34, "purple", align="center")
    a, z = m - 0.25, m + 0.25
    with s6.part("extra"):                       # left half: the rectangle is above the curve
        s6.polygon([ax6.to_px(a, f(m)), ax6.to_px(m, f(m))] + [ax6.to_px(m - (m - a) * i / 12, f(m - (m - a) * i / 12)) for i in range(13)], EXTRA)
    with s6.part("missing"):                     # right half: the curve is above the rectangle
        s6.polygon([ax6.to_px(m, f(m))] + [ax6.to_px(m + (z - m) * i / 12, f(m + (z - m) * i / 12)) for i in range(13)] + [ax6.to_px(z, f(m))], MISSING)
col = s6.column(RX, 380, gap=36)                 # below the table
col.math("F1", r"$M_4 = \dfrac{1}{2}\left(\dfrac{1}{16}+\dfrac{9}{16}+\dfrac{25}{16}+\dfrac{49}{16}\right)$", 34)
col.row([("F2a", r"$= \dfrac{1}{2}\cdot\dfrac{84}{16}$"), ("F2b", r"$= \dfrac{1}{2}\cdot 5.25$")], 34, x=RX + 62)
col.math("F3", r"$= 2.625$", 42, "accent", bold=True, x=RX + 62)
key = col.text("extra", "extra: rectangle above the curve", 26, "red", x=RX + 48, gap=44)
with s6.part("extra"): s6.rect(RX, key.y + 8, 34, 24, EXTRA, 0.01, fill=EXTRA)
key = col.text("missing", "missing: area the rectangle leaves out", 26, "orange", x=RX + 48, gap=14)
with s6.part("missing"): s6.rect(RX, key.y + 8, 34, 24, MISSING, 0.01, fill=MISSING)
with s6.part("takeaway"):
    s6.text(70, 830, "Too high on one side, too low on the other: the errors partly cancel", 30, "highlight", bold=True)

S6 = """
[draw title 0.8s] [draw graph 1.4s] For a midpoint sum, measure the height [draw labels 0.6s] at the center of each strip.
The midpoints are [draw m1 0.4s] one quarter, [draw m2 0.4s] three quarters, [draw m3 0.4s] five quarters, and [draw m4 0.4s] seven quarters.
Squaring them gives [draw r1 0.7s] one sixteenth, [draw r2 0.7s] nine sixteenths, [draw r3 0.7s] twenty five sixteenths, and [draw r4 0.7s] forty nine sixteenths.
[draw F1 1.6s] Multiply their sum by one half.
The sixteenths add up to [draw F2a 0.9s] eighty four sixteenths, which is [draw F2b 0.7s] five and a quarter.
Half of five and a quarter is [draw F3 0.5s] [box F3] two point six two five.
Each rectangle is a little [show extra 0.5s] too high on one side, and [show missing 0.5s] too low on the other, so the errors [draw takeaway 1s] partly cancel.
"""

# ---------------------------------------------------------------- scene 9: taking the limit
s9 = Board("dark")
s9.var("u", 0)                                   # 0..1: n = 4 * 250**u, so it runs from 4 up to 1,000
with s9.part("title"): s9.math(70, 40, r"Simplify, then let $n \to \infty$", 44, bold=True)
col = s9.column(70, 150, gap=44)
col.math("f1", r"Known formula:   $\sum_{i=1}^{n} i^2 = \dfrac{n(n+1)(2n+1)}{6}$", 34)
col.row([("f2a", r"$R_n = \dfrac{8}{n^3}\cdot\dfrac{n(n+1)(2n+1)}{6}$"), ("f2b", r"$= \dfrac{4(n+1)(2n+1)}{3n^2}$")], 34)
col.row([("f3a", r"Check $n = 4$:   $\dfrac{4\cdot 5\cdot 9}{3\cdot 16}$"), ("f3b", r"$= \dfrac{180}{48}$"), ("f3c", r"$= 3.75$  ✓")], 34, "muted")
col.row([("f4a", r"$\lim_{n\to\infty}\dfrac{4(n+1)(2n+1)}{3n^2}$"), ("f4b", r"$= \lim_{n\to\infty}\dfrac{8n^2+12n+4}{3n^2}$"),
         ("f4c", r"$= \dfrac{8}{3}$")], 34, "accent")
it = col.math("f5", r"$\int_0^2 x^2\,dx = \dfrac{8}{3} \approx 2.667$", 38, "accent")
with s9.part("f5"): s9.text(it.bounds()[2] + 40, it.y + 3, "= the exact area under the curve", 28, "muted")
with s9.part("takeaway"): s9.text(70, 830, "The definite integral is the limit of Riemann sums", 30, "highlight", bold=True)
n_of = lambda u: max(4, int(round(4 * 250 ** u)))
R = lambda n: 4 * (n + 1) * (2 * n + 1) / (3 * n * n)
with s9.part("counter"):
    s9.text(1130, 165, "Right sum as n grows:", 26, "muted")
    def counter(d, v, t):
        n = n_of(v("u"))
        d.text(1130, 210, f"n = {n:,}", 34, "ink", bold=True)
        d.text(1130, 262, f"Rₙ = {R(n):.4f}", 34, "red", bold=True)
        d.text(1130, 314, "8/3 = 2.6667", 26, "accent")
        L, T, W, H = 1130, 400, 400, 250                     # little graph of the right rectangles
        d.line(L, T + H, L + W + 10, T + H, "guide", 2); d.line(L, T + H + 6, L, T - 6, "guide", 2)
        to = lambda x, y: (L + x / 2 * W, T + H - y / 4.2 * H)
        if n <= 200:
            for i in range(1, n + 1):
                (x0, y), (x1, _) = to((i - 1) * 2 / n, f(i * 2 / n)), to(i * 2 / n, 0)
                d.c.drawRect(skia.Rect.MakeLTRB(x0, y, x1, T + H), d.paint("#ff6b6b55", fill=True))
        else:
            p = skia.Path(); p.moveTo(*to(0, 0))
            for i in range(81): p.lineTo(*to(2 * i / 80, f(2 * i / 80)))
            p.lineTo(*to(2, 0)); p.close(); d.c.drawPath(p, d.paint("#ff6b6b55", fill=True))
        d.curve([to(2 * i / 40, f(2 * i / 40)) for i in range(41)], "blue", 3)
    s9.live(counter)
import skia  # noqa: E402  (used by the counter above)

S9 = """
[draw title 0.8s] There's a known formula [draw f1 1.6s] for the sum of the first n squares: n, times n plus one, times two n plus one, all over six.
[draw f2a 1.2s] Substitute it in, cancel one n, and the right sum becomes [draw f2b 1s] four times n plus one, times two n plus one, over three n squared.
Let's check it [draw f3a 1.2s] with n equals four.
We get [draw f3b 0.8s] one hundred eighty over forty eight, which is [draw f3c 0.6s] three point seven five, matching our right sum.
Now let [show counter 0.5s] [go u 1 4.5s] n go to infinity.
[draw f4a 1.2s] Multiplied out, the top is [draw f4b 1.4s] eight n squared plus twelve n plus four, and the bottom is three n squared.
For huge n, only the n squared terms matter, so the limit is [draw f4c 0.6s] [box f4c] eight thirds.
That limit is exactly what [draw f5 1.4s] the definite integral of x squared from zero to two means.
So the area is [box f5] eight thirds, [draw takeaway 1s] about two point six six seven.
"""

# ---------------------------------------------------------------- scene 10: recap and your turn (still)
s10 = Board("dark")
s10.var("timer", 0)
with s10.part("title"): s10.text(70, 40, "Recap, then your turn", 44, "ink", bold=True)
with s10.part("steps"):
    for i, t in enumerate([r"1.  $\Delta x = (b-a)/n$", r"2.  choose $n$ sample points", r"3.  heights $f(x_i)$",
                           r"4.  multiply each by $\Delta x$", r"5.  add them up"]):
        s10.math(90, 160 + 64 * i, t, 32)
with s10.part("mistakes"):
    s10.text(90, 520, "Classic mistakes:", 30, "red", bold=True)
    s10.math(90, 575, r"•  using $n+1$ points instead of $n$", 30)
    s10.math(90, 630, r"•  forgetting to multiply by $\Delta x$", 30)
with s10.part("card"):
    s10.rect(860, 150, 660, 600, "guide", 2.5, fill="#142030", radius=18)
    s10.text(910, 190, "Your turn", 42, "accent", bold=True)
with s10.part("problem"):
    s10.math(910, 290, r"$f(x) = x + 1$   on   $[0,\,4]$", 36)
    s10.math(910, 360, r"$n = 4$ rectangles", 36)
    s10.math(910, 440, r"Find the left sum $L_4$", 36, bold=True)
with s10.part("pause_text"): s10.text(910, 560, "Pause and work it out the long way.", 28, "muted")
with s10.part("timer"):
    s10.live(lambda d, v, t: v("timer") < 1 and d.line(910, 660, 910 + 560 * (1 - v("timer")), 660, "accent", 8, glow=True))

S10 = """
Quick recap.
[box steps] Find delta x, choose your n sample points, find the heights, multiply by delta x, and add.
[box mistakes] Two classic mistakes: using n plus one points instead of n, and forgetting to multiply by delta x.
Now it's your turn.
[box problem] Find the left Riemann sum for f of x equals x plus one, on the interval from zero to four, with four rectangles.
[underline pause_text] Pause the video and work it out the long way.
What do you get? [show timer 0.3s] [go timer 1 6s] [wait 6]
"""

L = Lesson("Riemann sums: area the long way (test slice)")
L.scene("Step one: the width", s3, S3)
L.scene("The midpoint sum", s6, S6)
L.scene("Taking the limit", s9, S9)
L.scene("Recap and your turn", s10, S10, still=True)

if __name__ == "__main__":
    out = Path(sys.argv[2] if len(sys.argv) > 2 else "out_riemann"); out.mkdir(exist_ok=True)
    if len(sys.argv) > 1 and sys.argv[1] != "--preview":
        L.narrate(sys.argv[1], workdir=out)
    problems = L.check()
    L.contact_sheets(out / "sheets")
    if L.audio and not problems: L.render(out / "riemann_slice.mp4")
