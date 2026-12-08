"""Numbers as they are spoken, for checking that the narration says what the board shows.

    from spoken import say, say_frac, says
    say(2.625)                 -> "two point six two five"
    say(Fraction(1, 2))        -> "one half"
    say(Fraction(21, 4))       -> "twenty one quarters"        say(Fraction(21, 4), mixed=True) -> "five and a quarter"
    say_frac(84, 16)           -> "eighty four sixteenths"     (not reduced)
    say(1000)                  -> "one thousand"               say(-3) -> "negative three"
    says(narration, 2.625)     -> True if "two point six two five" is in the narration (case and punctuation ignored)

In validate.py: compute the value in code, then assert says(script, value) instead of typing phrases by hand.
"""
import re
from fractions import Fraction

ONES = "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen " \
       "seventeen eighteen nineteen".split()
TENS = "_ _ twenty thirty forty fifty sixty seventy eighty ninety".split()
ORD = {"one": "first", "two": "second", "three": "third", "five": "fifth", "eight": "eighth", "nine": "ninth", "twelve": "twelfth"}


def cardinal(n):
    """Whole number in words (no 'and', no hyphens: 'one hundred eighty', 'twenty five')."""
    n = int(n)
    if n < 0: return "negative " + cardinal(-n)
    if n < 20: return ONES[n]
    if n < 100: return TENS[n // 10] + ("" if n % 10 == 0 else " " + ONES[n % 10])
    for size, name in ((10 ** 9, "billion"), (10 ** 6, "million"), (1000, "thousand"), (100, "hundred")):
        if n >= size:
            head, rest = divmod(n, size)
            return cardinal(head) + " " + name + ("" if rest == 0 else " " + cardinal(rest))


def ordinal(n):
    words = cardinal(n).split(); last = words[-1]
    last = ORD.get(last, last[:-1] + "ieth" if last.endswith("y") else last + "th")
    return " ".join(words[:-1] + [last])


def _denominator(d, plural):
    if d == 2: return "halves" if plural else "half"
    if d == 4: return "quarters" if plural else "quarter"
    return ordinal(d) + ("s" if plural else "")


def say_frac(num, den, mixed=False):
    """num/den exactly as written (84/16 stays 'eighty four sixteenths'). mixed=True: 'five and a quarter'."""
    num, den = int(num), int(den)
    if num < 0: return "negative " + say_frac(-num, den, mixed)
    if den == 1: return cardinal(num)
    if mixed and num > den:
        whole, rest = divmod(num, den)
        if rest == 0: return cardinal(whole)
        part = ("a " + _denominator(den, False)) if rest == 1 else say_frac(rest, den)
        return cardinal(whole) + " and " + part
    return cardinal(num) + " " + _denominator(den, num != 1)


def say(x, mixed=False, places=None):
    """A number as spoken. Fractions in words; decimals digit by digit after 'point'. places= rounds first."""
    if isinstance(x, Fraction): return say_frac(x.numerator, x.denominator, mixed)
    if isinstance(x, int): return cardinal(x)
    v = round(float(x), places) if places is not None else float(x)
    if v == int(v) and places in (None, 0): return cardinal(int(v))
    s = f"{v:.{places}f}" if places is not None else repr(v)
    sign = "negative " if s.startswith("-") else ""
    whole, _, frac = s.lstrip("-").partition(".")
    return sign + cardinal(int(whole)) + (" point " + " ".join(ONES[int(c)] for c in frac) if frac else "")


def _norm(s):
    return " " + re.sub(r"[^a-z]+", " ", s.lower()).strip() + " "


def says(narration, x, **kw):
    """True if the narration (text, or a list of sentences) contains x as spoken."""
    text = " ".join(narration) if isinstance(narration, (list, tuple)) else narration
    phrase = x if isinstance(x, str) else say(x, **kw)
    return _norm(phrase) in _norm(text)


if __name__ == "__main__":
    tests = [(say(2.625), "two point six two five"), (say(Fraction(1, 2)), "one half"),
             (say(Fraction(21, 4), mixed=True), "five and a quarter"), (say_frac(84, 16), "eighty four sixteenths"),
             (say(Fraction(8, 3)), "eight thirds"), (say(Fraction(49, 16)), "forty nine sixteenths"),
             (say(Fraction(3, 2), mixed=True), "one and a half"), (say(1000), "one thousand"), (say(180), "one hundred eighty"),
             (say(2.6667, places=3), "two point six six seven"), (say(Fraction(3, 4)), "three quarters"),
             (say(Fraction(7, 2), mixed=True), "three and a half"), (say(Fraction(1, 16)), "one sixteenth"),
             (say(Fraction(5, 3), mixed=True), "one and two thirds"), (say(12.0), "twelve"), (say(-0.5), "negative zero point five")]
    bad = [(a, b) for a, b in tests if a != b]
    print("all", len(tests), "pass" if not bad else f"FAIL: {bad}")
    assert says(["Half of five and a quarter is two point six two five."], 2.625)
