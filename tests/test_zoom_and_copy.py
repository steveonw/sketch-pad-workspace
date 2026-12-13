"""Sketch Pads tests: zoom (Ctrl+wheel, pinch, pan, wheel pan, reset), every tool while zoomed, copy page."""
import sys, math
from playwright.sync_api import sync_playwright
from harness import app_url, launch, Checks

APP = app_url()
check = Checks("zoom and copy page")

with sync_playwright() as p:
    br = launch(p)
    ctx = br.new_context(viewport={"width": 1400, "height": 900}, has_touch=True)
    pg = ctx.new_page()
    errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(APP); pg.wait_for_timeout(400)
    if pg.evaluate("state.pads.length") == 0: pg.click("#newPad")
    pg.wait_for_timeout(200)
    cdp = ctx.new_cdp_session(pg)

    Z = lambda: pg.evaluate("(()=>{const p=state.pads[0],z=zoomOf(page(p));return [z.z,z.ox,z.oy]})()")
    R = lambda: pg.evaluate("(()=>{const r=document.querySelector('.pad canvas.ov').getBoundingClientRect();return [r.left,r.top,r.width,r.height]})()")
    PW = pg.evaluate("[page(state.pads[0]).w, page(state.pads[0]).h]")
    left, top, w, h = R()
    to_page = lambda sx, sy: (lambda z: ((sx - left) / w * PW[0] / z[0] + z[1], (sy - top) / h * PW[1] / z[0] + z[2]))(Z())
    print("page", PW, "canvas", [round(v) for v in (left, top, w, h)])

    # 1. Ctrl + wheel zooms at the cursor, keeping the page point under it
    cx, cy = left + w * .3, top + h * .4
    before = to_page(cx, cy)
    pg.mouse.move(cx, cy); pg.keyboard.down("Control")
    for _ in range(4): pg.mouse.wheel(0, -100); pg.wait_for_timeout(30)
    pg.keyboard.up("Control"); pg.wait_for_timeout(100)
    z = Z(); after = to_page(cx, cy)
    check(z[0] > 1.5, f"ctrl+wheel zooms in (z={z[0]:.2f})")
    check(math.dist(before, after) < 1.5, f"point under cursor stays put ({before[0]:.1f},{before[1]:.1f}) -> ({after[0]:.1f},{after[1]:.1f})")
    btn = pg.locator(".pad [data-a=zoom]")
    check(btn.is_visible() and "%" in btn.inner_text(), f"zoom button shows: {btn.inner_text()!r}")

    # 2. draw with the mouse while zoomed: the stroke lands at the right page coordinates
    pg.click(".pad [data-tool=pen]")
    a, b = (left + w * .2, top + h * .3), (left + w * .6, top + h * .5)
    pa, pb = to_page(*a), to_page(*b)
    pg.mouse.move(*a); pg.mouse.down()
    for i in range(1, 11): pg.mouse.move(a[0] + (b[0] - a[0]) * i / 10, a[1] + (b[1] - a[1]) * i / 10)
    pg.mouse.up(); pg.wait_for_timeout(100)
    st = pg.evaluate("(()=>{const s=page(state.pads[0]).strokes.at(-1);return s?s.p:null})()")
    check(st is not None, "stroke drawn while zoomed")
    if st:
        first, last = (st[0], st[1]), (st[-2], st[-1])
        check(math.dist(first, pa) < 2 and math.dist(last, pb) < 2, f"stroke ends at page {first}->{last}, expected ({pa[0]:.1f},{pa[1]:.1f})->({pb[0]:.1f},{pb[1]:.1f})")
    # the ink is drawn where it was drawn: sample the ink canvas at the stroke midpoint
    mid = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
    ink = pg.evaluate(f"""(()=>{{const c=document.querySelector('.pad canvas.ink')||document.querySelectorAll('.pad canvas')[2];
      const r=c.getBoundingClientRect(),k=c.width/r.width,g=c.getContext('2d');let n=0;
      const d=g.getImageData(Math.round(({mid[0]}-r.left)*k)-4,Math.round(({mid[1]}-r.top)*k)-4,9,9).data;
      for(let i=3;i<d.length;i+=4) if(d[i]>0) n++; return n}})()""")
    check(ink > 0, f"ink appears on screen under the drawn line ({ink} px)")

    # 3. plain wheel pans when zoomed
    z0 = Z(); pg.mouse.move(cx, cy); pg.mouse.wheel(0, 120); pg.wait_for_timeout(100); z1 = Z()
    check(z1[2] > z0[2] and abs(z1[0] - z0[0]) < 1e-9, f"wheel pans down when zoomed (oy {z0[2]:.1f} -> {z1[2]:.1f})")

    # 4. reset button
    btn.click(); pg.wait_for_timeout(100)
    check(Z() == [1, 0, 0] and not btn.is_visible(), "zoom button resets to the whole page and hides")
    pg.mouse.wheel(0, 120); pg.wait_for_timeout(50)
    check(Z() == [1, 0, 0], "plain wheel does nothing at 100%")

    # 5. pinch with two real touch points
    def touch(kind, pts):
        cdp.send("Input.dispatchTouchEvent", {"type": kind, "touchPoints": [{"x": x, "y": y, "id": i} for i, (x, y) in enumerate(pts)]})
    mx, my = left + w * .55, top + h * .45
    anchor = to_page(mx, my); nstrokes = pg.evaluate("page(state.pads[0]).strokes.length")
    touch("touchStart", [(mx - 40, my)]); touch("touchStart", [(mx - 40, my), (mx + 40, my)])
    for i in range(1, 11): touch("touchMove", [(mx - 40 - 8 * i, my), (mx + 40 + 8 * i, my)])
    zp = Z(); here = to_page(mx, my)
    for i in range(1, 6): touch("touchMove", [(mx - 120 + 10 * i, my + 12 * i), (mx + 120 + 10 * i, my + 12 * i)])   # two-finger pan
    zq = Z()
    touch("touchEnd", [(mx - 70, my + 60)]); touch("touchEnd", []); pg.wait_for_timeout(100)
    check(2.6 < zp[0] < 3.2, f"pinch from 80px to 240px apart zooms about 3x (z={zp[0]:.2f})")
    check(math.dist(anchor, here) < 2, f"pinch keeps the page point between the fingers ({anchor[0]:.1f},{anchor[1]:.1f}) -> ({here[0]:.1f},{here[1]:.1f})")
    check(zq[1] < zp[1] and zq[2] < zp[2], f"two fingers moving together pan (ox {zp[1]:.1f}->{zq[1]:.1f}, oy {zp[2]:.1f}->{zq[2]:.1f})")
    check(pg.evaluate("page(state.pads[0]).strokes.length") == nstrokes, "pinch draws nothing")
    check(pg.evaluate("views.get(state.pads[0].id).mode") is None, "pinch ends cleanly")

    # 6. one finger still draws (pen-only off by default) while zoomed
    f0 = (left + w * .4, top + h * .6); pf0 = to_page(*f0)
    touch("touchStart", [f0])
    for i in range(1, 6): touch("touchMove", [(f0[0] + 12 * i, f0[1])])
    touch("touchEnd", []); pg.wait_for_timeout(100)
    s2 = pg.evaluate("page(state.pads[0]).strokes.at(-1).p")
    p0 = tuple(s2[0][:2]) if isinstance(s2[0], list) else (s2[0], s2[1])
    check(pg.evaluate("page(state.pads[0]).strokes.length") == nstrokes + 1 and math.dist(p0, pf0) < 2,
          f"one finger draws at the right spot while zoomed ({p0} vs {pf0[0]:.1f},{pf0[1]:.1f})")

    # 7. pen-only: one finger pans when zoomed
    pg.evaluate("settings.penOnly='on'")
    zb = Z(); touch("touchStart", [f0]); touch("touchMove", [(f0[0] + 60, f0[1] + 40)]); touch("touchEnd", []); pg.wait_for_timeout(50)
    za = Z()
    check(za[1] < zb[1] and pg.evaluate("page(state.pads[0]).strokes.length") == nstrokes + 1, f"pen-only: a finger pans instead of drawing (ox {zb[1]:.1f}->{za[1]:.1f})")
    pg.evaluate("settings.penOnly='auto'")

    # 8. select by tapping the stroke while zoomed; the selection bar sits by it on screen
    pg.evaluate("(()=>{const z=zoomOf(page(state.pads[0]));z.z=2;z.ox=0;z.oy=0;viewChanged(state.pads[0])})()")
    pg.click(".pad [data-tool=select]")
    s = pg.evaluate("page(state.pads[0]).strokes[0].p")
    q = (s[0], s[1]) if not isinstance(s[0], list) else tuple(s[0][:2])
    q2 = (s[4], s[5]) if not isinstance(s[0], list) else tuple(s[2][:2])
    zz = Z(); sx = left + (q2[0] - zz[1]) * zz[0] * w / PW[0]; sy = top + (q2[1] - zz[2]) * zz[0] * h / PW[1]
    pg.mouse.click(sx, sy); pg.wait_for_timeout(150)
    nsel = pg.evaluate("views.get(state.pads[0].id).sel.size")
    check(nsel == 1, f"tap on the stroke selects it while zoomed (selected {nsel})")
    bar = pg.evaluate("(()=>{const b=document.querySelector('.pad .selbar');if(!b||!b.offsetParent)return null;const r=b.getBoundingClientRect();return [r.left,r.top,r.width,r.height]})()")
    check(bar is not None and abs(bar[1] + bar[3] / 2 - sy) < 260, f"selection bar is shown near the stroke on screen ({bar})")
    # drag it: the move is in page units = screen distance / (s*z)
    before_x = q[0]
    pg.mouse.move(sx, sy); pg.mouse.down(); pg.mouse.move(sx + 50, sy, steps=5); pg.mouse.up(); pg.wait_for_timeout(100)
    s = pg.evaluate("page(state.pads[0]).strokes[0].p"); nx = s[0] if not isinstance(s[0], list) else s[0][0]
    expect = 50 / (zz[0] * w / PW[0])
    check(abs((nx - before_x) - expect) < 1.5, f"dragging a selection moves it by screen/zoom ({nx - before_x:.1f} vs {expect:.1f})")
    pg.keyboard.press("Escape")

    # 9. text box editor opens where the tap was, at zoomed size
    pg.click(".pad [data-tool=text]")
    tx, ty = left + w * .3, top + h * .7
    pg.mouse.click(tx, ty); pg.wait_for_timeout(200)
    ta = pg.evaluate("(()=>{const t=document.querySelector('textarea');if(!t||!t.offsetParent)return null;const r=t.getBoundingClientRect();return [r.left,r.top,parseFloat(getComputedStyle(t).fontSize)]})()")
    check(ta is not None and abs(ta[0] - tx) < 40 and abs(ta[1] - ty) < 60, f"text box opens at the tap while zoomed ({ta}, tap {tx:.0f},{ty:.0f})")
    pg.keyboard.type("zoom")
    pg.mouse.click(left + w * .8, top + h * .15); pg.wait_for_timeout(150)
    t = pg.evaluate("page(state.pads[0]).texts.at(-1)")
    pt = to_page(tx, ty)
    check(t is not None and t["s"] == "zoom" and abs(t["x"] - pt[0]) < 15 and abs(t["y"] - pt[1]) < 25, f"text saved at page ({t and round(t['x'])},{t and round(t['y'])}) near {pt[0]:.0f},{pt[1]:.0f}")

    # 10. stroke eraser on the stroke while zoomed
    pg.keyboard.press("Escape")
    pg.click(".pad [data-tool=serase]")
    n0 = pg.evaluate("page(state.pads[0]).strokes.length")
    s = pg.evaluate("page(state.pads[0]).strokes[0].p"); q2 = tuple(s[2][:2]) if isinstance(s[0], list) else (s[4], s[5])
    zz = Z(); sx = left + (q2[0] - zz[1]) * zz[0] * w / PW[0]; sy = top + (q2[1] - zz[2]) * zz[0] * h / PW[1]
    pg.mouse.move(sx - 3, sy - 3); pg.mouse.down(); pg.mouse.move(sx + 3, sy + 3, steps=3); pg.mouse.up(); pg.wait_for_timeout(100)
    check(pg.evaluate("page(state.pads[0]).strokes.length") == n0 - 1, "stroke eraser removes the stroke it touches while zoomed")

    # 11. exports ignore zoom: PNG of the page is full page size
    sz = pg.evaluate("(()=>{const c=pageCanvas(page(state.pads[0]));return [c.width,c.height]})()")
    check(abs(sz[0] / sz[1] - PW[0] / PW[1]) < .01, f"page export is the whole page while zoomed ({sz})")
    js = pg.evaluate("JSON.stringify(serialize())")
    check('"ox"' not in js and '"oy"' not in js and '"z":' not in js, "zoom is not saved in the file")

    # 12. copy a page: to another pad, to the same pad, full and pinned pads disabled
    pg.click("#newPad"); pg.wait_for_timeout(200)
    check(pg.evaluate("state.pads.length") == 2, "second pad made")
    pad0 = pg.locator(".pad").nth(0)
    src = pg.evaluate("JSON.stringify(page(state.pads[0]).strokes.map(s=>s.p))")
    pad0.locator("[data-a=copypg]").click(); pg.wait_for_timeout(100)
    items = pg.locator("#padMenu button[data-to]")
    check(pg.locator("#padMenu").is_visible() and items.count() == 2, f"pad menu lists both pads ({items.count()})")
    items.nth(1).click(); pg.wait_for_timeout(150)
    d = pg.evaluate("(()=>{const p=state.pads[1];return [p.pages.length,p.cur,JSON.stringify(page(p).strokes.map(s=>s.p))]})()")
    check(d[0] == 2 and d[1] == 1 and d[2] == src, f"copied to the end of the other pad and shown ({d[0]} pages, on page {d[1] + 1})")
    ids = pg.evaluate("(()=>{const a=page(state.pads[0]),b=page(state.pads[1]);return [a.strokes.map(s=>s.id),b.strokes.map(s=>s.id),a.strokes[0]===b.strokes[0]]})()")
    check(not set(ids[0]) & set(ids[1]) and not ids[2], "the copy has its own ids and objects")
    pg.evaluate("page(state.pads[1]).strokes[0].p[0] += 50")
    check(pg.evaluate("JSON.stringify(page(state.pads[0]).strokes.map(s=>s.p))") == src, "editing the copy leaves the original alone")
    pad0.locator("[data-a=copypg]").click(); pg.locator("#padMenu button[data-to]").nth(0).click(); pg.wait_for_timeout(150)
    d = pg.evaluate("[state.pads[0].pages.length, state.pads[0].cur]")
    check(d == [2, 1], f"copy to the same pad goes right after this page ({d})")
    pg.evaluate("while(state.pads[1].pages.length < settings.pageLimit) state.pads[1].pages.push(newPage())")
    pg.evaluate("state.pads[1].pinned=false")
    pad0.locator("[data-a=copypg]").click(); pg.wait_for_timeout(80)
    check(pg.locator("#padMenu button[data-to]").nth(1).is_disabled(), "a pad at the page limit is greyed out")
    pg.keyboard.press("Escape"); pg.wait_for_timeout(50)
    check(not pg.locator("#padMenu").is_visible(), "Escape closes the pad menu")
    pg.evaluate("state.pads[1].pages.splice(2); state.pads[1].pinned=true")
    pad0.locator("[data-a=copypg]").click(); pg.wait_for_timeout(80)
    check(pg.locator("#padMenu button[data-to]").nth(1).is_disabled(), "a pinned pad is greyed out")
    pg.mouse.click(5, 880); pg.wait_for_timeout(50)
    check(not pg.locator("#padMenu").is_visible(), "tapping elsewhere closes the pad menu")
    pg.evaluate("state.pads[1].pinned=false")
    # minimised target comes back
    pg.locator(".pad").nth(1).locator("[data-a=min]").click(); pg.wait_for_timeout(100)
    pad0.locator("[data-a=copypg]").click(); pg.locator("#padMenu button[data-to]").nth(1).click(); pg.wait_for_timeout(150)
    check(pg.evaluate("!state.pads[1].min") and pg.locator(".pad").nth(1).is_visible(), "copying to a minimised pad brings it back")

    check(not errs, f"no page errors {errs}")
    br.close()

sys.exit(check.done())
