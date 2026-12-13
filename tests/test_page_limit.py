"""Exercise the page limit through Settings, page controls, and saved files."""
import json
import struct
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

from harness import ROOT, Checks, app_url, launch

sys.path.insert(0, str(ROOT / "tools"))
from sketchpad import Workspace

check = Checks("configurable page limit")

with sync_playwright() as p:
    browser = launch(p)
    tab = browser.new_page(viewport={"width": 1200, "height": 900})
    errors = []
    tab.on("pageerror", lambda e: errors.append(str(e)))
    tab.goto(app_url())
    add = tab.locator('[data-a=addpg]')
    add.wait_for()
    setting = tab.get_by_role("spinbutton", name="Pages per pad")
    gear = tab.get_by_title("Settings", exact=True)

    def set_limit(value):
        gear.click()
        setting.fill(value)
        setting.press("Tab")
        result = setting.input_value()
        gear.click()
        return result

    gear.click()
    check(setting.input_value() == "50", "new browsers default to 50 pages per pad")
    gear.click()
    add.evaluate("button => { for (let i = 0; i < 49; i++) button.click(); }")
    check(add.is_disabled() and tab.locator(".pno").inner_text() == "50/50", "can add 50 pages")
    check(set_limit("51") == "51" and add.is_enabled(), "raising the limit re-enables Add a page")
    tab.locator('[data-a=copypg]').click()
    tab.locator("#padMenu button[data-to]").click()
    check(add.is_disabled() and tab.locator(".pno").inner_text() == "51/51", "copying respects the new limit")

    check(set_limit("2") == "2" and add.is_disabled(), "lowering the limit blocks new pages")
    check(set_limit("0") == "2" and set_limit("2.5") == "2", "invalid entries keep the previous limit")
    tab.locator('[data-a=copypg]').click()
    check(tab.locator("#padMenu button[data-to]").is_disabled(), "an over-limit pad cannot receive a copy")
    tab.keyboard.press("Escape")
    tab.locator('[data-a=prev]').click()
    check(tab.locator(".pno").inner_text() == "50/51", "existing pages remain navigable")

    with tab.expect_download() as png:
        tab.get_by_role("button", name="All pages", exact=True).click()
    with png.value.path().open("rb") as file:
        header = file.read(24)
    width, height = struct.unpack(">II", header[16:24])
    check(header.startswith(b"\x89PNG\r\n\x1a\n") and width > 0 and 0 < height <= 16384,
          "a 51-page PNG fits within the browser's canvas limits")

    with tab.expect_download() as save:
        tab.locator("#saveWs").click()
    saved = Path(save.value.path())
    data = json.loads(saved.read_text(encoding="utf-8"))
    data["pads"][0]["pages"][-1]["texts"] = [{"s": "Final page"}]
    tab.locator("#fileIn").set_input_files({"name": "many-pages.json", "mimeType": "application/json",
                                          "buffer": json.dumps(data).encode("utf-8")})
    tab.wait_for_function("document.querySelector('#toast').textContent === 'Opened many-pages.json'")
    tab.reload()
    tab.wait_for_function("document.querySelector('.pno')?.textContent === '50/51'")
    tab.locator('[data-a=next]').click()
    check(tab.evaluate("page(state.pads[0]).texts[0].s") == "Final page",
          "opening a file and reloading at a lower limit preserves every page")
    gear.click()
    check(setting.input_value() == "2" and add.is_disabled(), "the smaller limit persists across reloads")
    check(not errors, f"no page errors {errors}")
    workspace = Workspace.load(saved, page_limit=2)
    browser.close()

check(len(workspace.pads[0].pages) == 51, "the Python helper preserves every saved page")
pad = Workspace(page_limit=2).pad("Practice")
pad.copy_page(pad.page())
try:
    pad.page()
except ValueError:
    check(len(pad.pages) == 2, "the Python helper enforces the configured limit")
else:
    check(False, "the Python helper enforces the configured limit")

sys.exit(check.done())
