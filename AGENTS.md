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

- `index.html` is the whole app: HTML, CSS and JavaScript in one file, with no build step and no network use. Keep it that way: offline and dependency-free.
- Saved files must stay readable. When you change the format, update `sanitize()` in `index.html`, `WORKSPACE_SCHEMA.md`, `tools/sketchpad.py` and the `version` number together, and keep old files opening.
- Add each version to `CHANGELOG.md` and keep `README.md` in step with what the app does.
