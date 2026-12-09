"""verify_math.py reads the ways people write math: superscripts, carets, √, π, implicit products."""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "tools"))
from harness import Checks
from verify_math import equal, value

check = Checks("verify_math")
for a, b in [("sin²(x)", "1-cos(x)**2"), ("sin^2(x)", "1-cos(x)^2"), ("sin^2 x", "sin(x)*sin(x)"),
             ("tan^2 x + 1", "sec²x"), ("cos^2(x)+sin^2(x)", "1"), ("2x√x", "2*x**(3/2)"), ("e^(2x)", "exp(2*x)"),
             ("π/2", "pi/2")]:
    r = equal(a, b)
    check(r.get("ok") if isinstance(r, dict) else bool(r), f"{a} = {b}")
r = equal("sin^2(x)", "cos^2(x)")
check(not (r.get("ok") if isinstance(r, dict) else bool(r)), "sin^2(x) is not cos^2(x)")
sys.exit(check.done())
