"""Shared helpers for the browser tests: a test copy of the app that exposes its internals, and a check counter."""
import os, pathlib, tempfile

ROOT = pathlib.Path(__file__).resolve().parent.parent
EXPORTS = ("Object.defineProperty(window,'state',{get:()=>state});"
           "Object.defineProperty(window,'settings',{get:()=>settings});"
           "Object.assign(window,{zoomOf,page,views,viewChanged,pageCanvas,serialize,newPage,sanitize,eraseStrokes});\n")


def app_url():
    """index.html with its internals exposed (the app itself keeps everything private), as a file:// URL."""
    s = (ROOT / "index.html").read_text(encoding="utf-8")
    i = s.rindex("})();\n</script>")
    out = pathlib.Path(tempfile.mkdtemp(prefix="sketchpads-test-")) / "index.html"
    out.write_text(s[:i] + EXPORTS + s[i:], encoding="utf-8")
    return out.as_uri()


def launch(p):
    """Chromium from Playwright; set CHROME to use another build."""
    exe = os.environ.get("CHROME")
    return p.chromium.launch(executable_path=exe) if exe else p.chromium.launch()


class Checks:
    def __init__(self, name):
        self.name, self.fails, self.n = name, [], 0

    def __call__(self, cond, msg):
        self.n += 1
        print(("PASS " if cond else "FAIL ") + msg)
        if not cond: self.fails.append(msg)

    def done(self):
        print(f"\n{self.name}: {self.n - len(self.fails)}/{self.n} passed" + (f"; FAILED: {self.fails}" if self.fails else ""))
        return 1 if self.fails else 0
