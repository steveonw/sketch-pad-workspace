"""
verify_math.py: check math answers exactly, with SymPy.

This checks the MATH. It can't check that handwriting was read correctly: confirm unclear
handwriting with the person before relying on a result.

Install once:  pip install sympy

Usage (input can be typed the way people write it: π, √, ², −, ×, ÷, ^, "2x", "sin x"):
  python verify_math.py value "sin(7π/6)"                        -> -1/2
  python verify_math.py equal "√3/2" "sin(π/3)"                   -> OK
  python verify_math.py derivative "x^2 sin x" "2x sin x + x^2 cos x"
  python verify_math.py antiderivative "sin x" "-cos x + C"       (F' = f; "+ C" is ignored)
  python verify_math.py integral "2cos(2x)" 0 "π/6" "√3/2"        (answer optional)
  python verify_math.py solve "3x + 5 = 20"
Add --var t to use a variable other than x.  Add --json for machine-readable output.
Exit code: 0 = OK / computed, 1 = DIFFERENT, 2 = could not parse.

From Python:
  from verify_math import equal, value, is_derivative, is_antiderivative, definite_integral
"""
import argparse
import json
import random
import re
import sys

try:
    import sympy as sp
    from sympy.parsing.sympy_parser import (parse_expr, standard_transformations,
                                            implicit_multiplication_application, convert_xor)
except ImportError:  # pragma: no cover
    sys.stderr.write("verify_math.py needs SymPy:  pip install sympy\n")
    raise SystemExit(2)

_T = standard_transformations + (implicit_multiplication_application, convert_xor)
_SUP = str.maketrans("⁰¹²³⁴⁵⁶⁷⁸⁹", "0123456789")


def _clean(s):
    s = str(s).strip()
    s = (s.replace("−", "-").replace("–", "-").replace("×", "*").replace("·", "*").replace("÷", "/")
          .replace("π", "pi").replace("θ", "theta").replace("∞", "oo").replace("ln", "log")
          .replace("^", "**"))                       # sin^2(x) must read like sin²(x)
    s = re.sub(r"([⁰¹²³⁴⁵⁶⁷⁸⁹]+)", lambda m: "**" + m.group(1).translate(_SUP), s)
    s = re.sub(r"√\s*\(", " sqrt(", s)              # the space keeps 2x√x from reading as 2*x*s*q*r*t
    s = re.sub(r"√\s*([A-Za-z0-9_.]+)", r" sqrt(\1)", s)
    s = re.sub(r"\+\s*C\s*$", "", s)                 # constant of integration
    s = re.sub(r"\bd[a-z]\s*$", "", s).strip()       # trailing dx / dt
    return s


def parse(s, var="x"):
    v = sp.Symbol(var)
    return parse_expr(_clean(s), local_dict={var: v, "e": sp.E, "E": sp.E}, transformations=_T)


def _same(a, b, var):
    """True if a == b: symbolic first, then numerically at random points as a fallback."""
    d = sp.simplify(a - b)
    if d == 0:
        return True
    if d.free_symbols - {sp.Symbol(var)}:
        return False
    f = sp.lambdify(sp.Symbol(var), d, "math")
    ok = 0
    for _ in range(12):
        x = random.uniform(-3, 3)
        try:
            val = f(x)
        except (ValueError, ZeroDivisionError, OverflowError):
            continue
        if abs(val) > 1e-9:
            return False
        ok += 1
    return ok >= 6


def value(expr, var="x"):
    return sp.simplify(parse(expr, var))


def equal(a, b, var="x"):
    return _same(parse(a, var), parse(b, var), var)


def is_derivative(f, df, var="x"):
    """Is df the derivative of f?"""
    v = sp.Symbol(var)
    return _same(sp.diff(parse(f, var), v), parse(df, var), var)


def is_antiderivative(f, F, var="x"):
    """Is F an antiderivative of f (F' = f)?"""
    v = sp.Symbol(var)
    return _same(sp.diff(parse(F, var), v), parse(f, var), var)


def definite_integral(f, a, b, var="x"):
    v = sp.Symbol(var)
    return sp.simplify(sp.integrate(parse(f, var), (v, parse(a, var), parse(b, var))))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("command", choices=["value", "equal", "derivative", "antiderivative", "integral", "solve"])
    ap.add_argument("args", nargs="+")
    ap.add_argument("--var", default="x")
    ap.add_argument("--json", action="store_true")
    o = ap.parse_args(argv)
    v, a = o.var, o.args
    out = {"command": o.command, "input": a}
    try:
        if o.command == "value":
            out.update(result=str(value(a[0], v)), ok=True)
        elif o.command == "equal":
            out.update(ok=equal(a[0], a[1], v))
        elif o.command == "derivative":
            out.update(ok=is_derivative(a[0], a[1], v), correct=str(sp.simplify(sp.diff(parse(a[0], v), sp.Symbol(v)))))
        elif o.command == "antiderivative":
            out.update(ok=is_antiderivative(a[0], a[1], v),
                       derivative_of_answer=str(sp.simplify(sp.diff(parse(a[1], v), sp.Symbol(v)))))
        elif o.command == "integral":
            res = definite_integral(a[0], a[1], a[2], v)
            out.update(result=str(res), ok=True)
            if len(a) > 3:
                out["ok"] = _same(res, parse(a[3], v), v)
        elif o.command == "solve":
            s = _clean(a[0])
            lhs, rhs = (s.split("=", 1) + ["0"])[:2]
            eq = sp.Eq(parse(lhs, v), parse(rhs, v))
            out.update(result=[str(r) for r in sp.solve(eq, sp.Symbol(v))], ok=True)
    except (sp.SympifyError, SyntaxError, TypeError, ValueError, IndexError) as e:
        out.update(ok=None, error="could not read the input: %s" % e)
    if o.json:
        print(json.dumps(out, ensure_ascii=False))
    else:
        if out.get("error"):
            print("ERROR:", out["error"])
        else:
            if "result" in out:
                print(out["result"])
            if o.command not in ("value", "solve") and "ok" in out:
                print("OK" if out["ok"] else "DIFFERENT", *(f"({k}: {out[k]})" for k in ("correct", "derivative_of_answer") if k in out and not out["ok"]))
    return 2 if out.get("ok") is None else (0 if out["ok"] else 1)


if __name__ == "__main__":
    sys.exit(main())
