"""The pixel eraser cuts strokes into real pieces: nothing invisible is saved, moved ink never grows back,
shapes keep their look, undo is one step, and old files with eraser strokes are converted when opened."""
import sys, json, math, pathlib, tempfile
from playwright.sync_api import sync_playwright
from harness import app_url, launch, Checks

check = Checks("eraser")

with sync_playwright() as p:
    br = launch(p)
    pg = br.new_page(viewport={"width": 1200, "height": 820})
    errs = []; pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(app_url()); pg.wait_for_timeout(400)
    if pg.evaluate("state.pads.length") == 0: pg.click("#newPad")
    pad = pg.locator(".pad").first
    r = pad.locator("canvas.ov").bounding_box(); X, Y = r["x"], r["y"]
    PW = pg.evaluate("page(state.pads[0]).w"); k = r["width"] / PW          # screen px per page unit
    S = lambda x, y: (X + x * k, Y + y * k)                                   # page -> screen

    def drag(a, b, steps=12):
        pg.mouse.move(*S(*a)); pg.mouse.down(); pg.mouse.move(*S(*b), steps=steps); pg.mouse.up(); pg.wait_for_timeout(80)

    def ink(x, y):                                                            # inked pixels around a page point
        sx, sy = S(x, y)
        return pg.evaluate(f"""(()=>{{const c=views.get(state.pads[0].id).inkCv,r=c.getBoundingClientRect(),q=c.width/r.width;
          const d=c.getContext('2d').getImageData(Math.round(({sx}-r.left)*q)-3,Math.round(({sy}-r.top)*q)-3,7,7).data;
          let n=0;for(let i=3;i<d.length;i+=4)if(d[i]>0)n++;return n}})()""")

    strokes = lambda: pg.evaluate("page(state.pads[0]).strokes.map(s=>({t:s.t,p:s.p,id:s.id}))")
    tool = lambda t: pad.locator(f"[data-tool={t}]").click()
    clear = lambda: pg.evaluate("(()=>{const p=page(state.pads[0]);p.strokes=[];p.texts=[];views.get(state.pads[0].id).sel=new Set();viewChanged(state.pads[0])})()")

    # 1. erase the middle of a pen line
    tool("pen"); drag((60, 100), (300, 100))
    n_undo = pg.evaluate("page(state.pads[0]).strokes.length")
    tool("erase"); drag((180, 70), (180, 130))
    st = strokes()
    check(all(s["t"] != "erase" for s in st), f"no eraser stroke is saved ({[s['t'] for s in st]})")
    check(len(st) == 2 and all(s["t"] == "pen" for s in st), "the line is cut into two pen strokes")
    check(ink(180, 100) == 0 and ink(80, 100) > 0 and ink(280, 100) > 0, "a gap where the eraser went, ink kept on both sides")
    xs = sorted([max(s["p"][0::2]) for s in st] + [min(s["p"][0::2]) for s in st])
    check(xs[0] <= 61 and xs[3] >= 299 and 150 < xs[1] < 180 < xs[2] < 210, f"the cut ends sit at the eraser's edge ({xs})")

    # 2. the bug the reviews found: move one piece, the erased part must not come back
    tool("select"); pg.mouse.click(*S(90, 100)); pg.wait_for_timeout(80)
    check(pg.evaluate("views.get(state.pads[0].id).sel.size") == 1, "tap selects one piece")
    drag((90, 100), (90, 200)); pg.keyboard.press("Escape")
    check(ink(180, 200) == 0 and ink(180, 100) == 0 and ink(90, 200) > 0, "moving a piece moves only its ink: the gap stays a gap")

    # 3. undo and redo, one step each
    pg.keyboard.press("Control+z"); pg.wait_for_timeout(50)            # undo the move
    pg.keyboard.press("Control+z"); pg.wait_for_timeout(80)            # undo the erase
    st = strokes()
    check(len(st) == 1 and ink(180, 100) > 0, "one undo brings the whole line back")
    pg.keyboard.press("Control+y"); pg.wait_for_timeout(80)
    check(len(strokes()) == 2 and ink(180, 100) == 0, "redo cuts it again")

    # 4. an eraser pass over empty paper changes nothing (no undo step)
    before = pg.evaluate("page(state.pads[0]).strokes")
    tool("erase"); drag((100, 300), (300, 300))
    check(pg.evaluate("page(state.pads[0]).strokes") == before, "erasing blank paper leaves the strokes alone")

    # 5. erase a whole small stroke
    clear(); tool("pen"); drag((100, 200), (110, 200), 3)
    tool("erase"); drag((80, 200), (130, 200))
    check(strokes() == [], "rubbing over a whole stroke removes it")

    # 6. rectangle: one side cut, corners stay sharp (the sides become lines)
    clear()
    pad.locator("[data-a=shapemenu]").click(); pg.locator("#shapeMenu [data-shape=rect]").click()
    drag((100, 80), (300, 220))
    tool("erase"); drag((200, 60), (200, 100))
    st = strokes(); ts = sorted(s["t"] for s in st)
    check(ts == ["line"] * 5, f"a box with its top cut becomes 5 straight lines ({ts})")
    check(ink(100, 80) > 0 and ink(300, 220) > 0 and ink(200, 80) == 0 and ink(200, 220) > 0, "the corners stay, the top has a gap")

    # 7. arrow: cutting the shaft keeps the head on the tip piece
    clear()
    pad.locator("[data-a=shapemenu]").click(); pg.locator("#shapeMenu [data-shape=arrow]").click()
    drag((80, 150), (320, 150))
    tool("erase"); drag((200, 120), (200, 180))
    st = strokes(); ts = sorted(s["t"] for s in st)
    tip = [s for s in st if s["t"] == "arrow"]
    check(ts == ["arrow", "line"] and tip and abs(tip[0]["p"][2] - 320) < 1, f"the arrow splits into a line and a shorter arrow that keeps its head ({ts})")

    # 8. circle: cut into a pen stroke that follows the circle
    clear()
    pad.locator("[data-a=shapemenu]").click(); pg.locator("#shapeMenu [data-shape=ellipse]").click()
    drag((120, 80), (280, 240))
    tool("erase"); drag((200, 60), (200, 100))
    st = strokes()
    check(len(st) == 1 and st[0]["t"] == "pen" and ink(200, 240) > 0 and ink(120, 160) > 0 and ink(200, 80) == 0,
          f"a circle with a gap becomes one open curve ({[s['t'] for s in st]})")
    off = max(abs(math.hypot(st[0]["p"][i] - 200, st[0]["p"][i + 1] - 160) - 80) for i in range(0, len(st[0]["p"]), 2))
    check(off < 1.5, f"its points stay on the circle (worst {off:.2f})")

    # 9. text is never erased
    clear(); tool("text"); pg.mouse.click(*S(100, 300)); pg.keyboard.type("keep me"); pg.mouse.click(*S(400, 50)); pg.wait_for_timeout(100)
    tool("erase"); drag((90, 310), (250, 310))
    check(pg.evaluate("page(state.pads[0]).texts.length") == 1, "the eraser leaves text boxes alone")

    # 10. erasing while zoomed
    clear(); tool("pen"); drag((60, 120), (300, 120))
    pg.evaluate("(()=>{const z=zoomOf(page(state.pads[0]));z.z=2;z.ox=100;z.oy=60;viewChanged(state.pads[0])})()")
    Z = lambda x, y: (X + (x - 100) * 2 * k, Y + (y - 60) * 2 * k)
    tool("erase"); pg.mouse.move(*Z(150, 100)); pg.mouse.down(); pg.mouse.move(*Z(150, 140), steps=8); pg.mouse.up(); pg.wait_for_timeout(80)
    st = strokes(); xs = sorted([max(s["p"][0::2]) for s in st] + [min(s["p"][0::2]) for s in st])
    check(len(st) == 2 and xs[1] < 150 < xs[2], f"erasing while zoomed cuts at the right place ({xs})")
    pg.evaluate("(()=>{const z=zoomOf(page(state.pads[0]));z.z=1;z.ox=0;z.oy=0;viewChanged(state.pads[0])})()")

    # 11. old files: eraser strokes are applied in order when the file is read
    old = {"pens": [], "pages": [{"w": 560, "h": 400, "paper": "plain", "texts": [], "images": [], "strokes": [
        {"id": "a", "t": "pen", "c": "#111827", "w": 3, "p": [50, 100, 300, 100]},
        {"id": "e", "t": "erase", "c": "#000", "w": 20, "p": [150, 80, 150, 120]},
        {"id": "b", "t": "pen", "c": "#dc2626", "w": 3, "p": [50, 110, 300, 110]}]}]}
    got = pg.evaluate("(o)=>{const s=sanitize({version:3,pads:[{name:'Old',pages:o.pages}]});return s.pads[0].pages[0].strokes.map(x=>[x.t,x.c,x.p.length])}", old)
    check(all(t != "erase" for t, _, _ in got), f"no eraser strokes survive opening an old file ({got})")
    check(sum(1 for t, c, _ in got if c == "#111827") == 2, "ink drawn before the eraser is cut in two")
    check(sum(1 for t, c, _ in got if c == "#dc2626") == 1, "ink drawn after the eraser stays whole")

    # and through the real Open button
    f = pathlib.Path(tempfile.mkdtemp()) / "old.json"
    f.write_text(json.dumps({"version": 3, "pads": [{"name": "Old pad", "pages": old["pages"]}]}))
    pg.set_input_files("#fileIn", str(f)); pg.wait_for_timeout(300)
    if pg.locator("#ocReplace").is_visible(): pg.click("#ocReplace"); pg.wait_for_timeout(300)
    got = pg.evaluate("state.pads.map(p=>p.pages.flatMap(g=>g.strokes.map(s=>s.t)))")
    check(any(len(x) == 3 for x in got) and all("erase" not in x for x in got), f"opening the old file converts it ({got})")

    check(not errs, f"no page errors {errs}")
    br.close()

sys.exit(check.done())
