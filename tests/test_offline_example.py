"""The website version: the worked-example button opens the reviewed example without touching your pads,
and after one online visit the app and the example open with no network (service worker)."""
import sys, mimetypes
from playwright.sync_api import sync_playwright
from harness import ROOT, launch, Checks

check = Checks("offline and example")
SITE = "https://sketchpads.test/"          # a pretend website: every request is answered from this folder
state = {"online": True, "hits": 0}


def serve(route):
    if not state["online"]: return route.abort("internetdisconnected")
    path = route.request.url[len(SITE):].split("?")[0] or "index.html"
    f = (ROOT / path).resolve()
    if ROOT not in f.parents or not f.is_file(): return route.fulfill(status=404, body="not found")
    state["hits"] += 1
    route.fulfill(status=200, body=f.read_bytes(), content_type=mimetypes.guess_type(f.name)[0] or "application/octet-stream")


with sync_playwright() as p:
    br = launch(p)
    ctx = br.new_context(viewport={"width": 1200, "height": 800}, ignore_https_errors=True)
    ctx.route(SITE + "**", serve)
    ctx.route("https://raw.githubusercontent.com/**", lambda r: r.abort())   # only the local copy may be used
    pg = ctx.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(SITE); pg.wait_for_timeout(600)
    if not pg.evaluate("document.querySelectorAll('.pad').length"): pg.click("#newPad")
    ok = pg.evaluate("navigator.serviceWorker.ready.then(r => !!r.active)")
    check(ok, "the service worker installs on the website version")
    check(pg.evaluate("document.querySelector('link[rel=manifest]') !== null"), "the page links its manifest and icons")

    # draw something so the example must ask before replacing
    pad = pg.locator(".pad").first; r = pad.locator("canvas.ov").bounding_box()
    pg.mouse.move(r["x"] + 50, r["y"] + 50); pg.mouse.down(); pg.mouse.move(r["x"] + 200, r["y"] + 90, steps=6); pg.mouse.up()
    pg.click("#helpBtn"); pg.click("#tryExample"); pg.wait_for_timeout(500)
    check(pg.locator("#openChoice").is_visible(), "with work on the page, the example asks Add or Replace first")
    pg.click("#ocAdd"); pg.wait_for_timeout(300)
    names = pg.evaluate("[...document.querySelectorAll('.pad input')].map(i => i.value)")
    check(len(names) == 4 and any("Review" in n for n in names), f"Add puts the 3 example pads next to yours ({names})")

    # offline: reload with the network gone
    pg.wait_for_timeout(500)
    state["online"] = False
    pg.reload(); pg.wait_for_timeout(800)
    check(pg.locator("#newPad").is_visible(), "the app opens with no network after one visit")
    pg.click("#helpBtn"); pg.click("#tryExample"); pg.wait_for_timeout(500)
    check(pg.locator("#openChoice").is_visible(), "the example opens offline too")
    pg.click("#ocCancel")
    check(not errs, f"no page errors {errs}")

    # a downloaded index.html (file://) can't read the folder, so it fetches the example from GitHub
    from harness import app_url
    ctx2 = br.new_context(viewport={"width": 1200, "height": 800})
    ctx2.route("https://raw.githubusercontent.com/**", lambda r: r.fulfill(status=200, content_type="application/json",
               headers={"Access-Control-Allow-Origin": "*"}, body=(ROOT / "examples/dirty-circle-reviewed.json").read_bytes()))
    q = ctx2.new_page(); q.goto(app_url()); q.wait_for_timeout(400)
    q.click("#helpBtn"); q.click("#tryExample"); q.wait_for_timeout(700)
    names = q.evaluate("[...document.querySelectorAll('.pad input')].map(i => i.value)")
    check(any("Review" in n for n in names), f"a downloaded copy loads the example from GitHub ({names})")
    ctx2.unroute("https://raw.githubusercontent.com/**"); ctx2.route("https://raw.githubusercontent.com/**", lambda r: r.abort())
    q2 = ctx2.new_page(); q2.goto(app_url()); q2.wait_for_timeout(400)
    q2.click("#helpBtn"); q2.click("#tryExample"); q2.wait_for_timeout(700)
    check("download it" in (q2.locator(".toast, #toast").first.inner_text() if q2.locator(".toast, #toast").count() else ""), "with no internet it explains where to find the example")
    br.close()

sys.exit(check.done())
