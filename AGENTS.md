# For AI assistants

This repository is **Sketch Pad Workspace**, an offline sketch pad in one HTML file (`index.html`). People use it to write math and notes by hand and to share the pages with an AI or a friend.

**If someone points you here to make worksheets, notes or diagrams for it, or to review work they saved from it, start with [`skills/sketch-pads/SKILL.md`](skills/sketch-pads/SKILL.md).** That skill covers the workflows (making a worksheet, reviewing finished work, follow-up drills, notes), the defaults you can adapt to your own style, and the rules that keep files opening correctly.

| You want to… | Read or use |
|---|---|
| Know the file format | [`WORKSPACE_SCHEMA.md`](WORKSPACE_SCHEMA.md) |
| Build or edit workspace files in Python | [`tools/sketchpad.py`](tools/sketchpad.py) (no dependencies) |
| Check math answers exactly | [`tools/verify_math.py`](tools/verify_math.py) (`pip install sympy`) |
| See complete examples | [`examples/`](examples/) |

## Working on the app itself

- `index.html` is the whole app: HTML, CSS and JavaScript in one file, with no build step. Keep it offline and dependency-free. Its only network use is optional: **Try a worked example** fetches `examples/dirty-circle-reviewed.json`, from GitHub when the app was opened as a downloaded file.
- `sw.js` caches the website version for offline use. When you change any file it lists, bump its `CACHE` name.
- Run `python tests/run_all.py` before and after changing the app (`pip install playwright sympy`, then `playwright install chromium`). Add a test for anything you fix.
- Saved files must stay readable. When you change the format, update `sanitize()` in `index.html`, `WORKSPACE_SCHEMA.md`, `tools/sketchpad.py` and the `version` number together, and keep old files opening.
- Add each version to `CHANGELOG.md` and keep `README.md` in step with what the app does.

## Other work kept here

[`video-skill-handoff/`](video-skill-handoff/) is a handoff record for the narrated explainer-video skill made alongside this project: the skill itself, how it was tested, and what was learned. Read its README before changing that skill.
