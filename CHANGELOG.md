# Changelog

## 1.5.0
- **Pages per pad** defaults to 50 and can be changed in Settings. Lowering it preserves every saved page.
- **Copy all** and **All pages** scale down very tall images to fit browser canvas limits.
- Workspace files are now `version: 4`. Earlier files still open with their pages intact.

## 1.4.1
Fixes from a five-AI review of the repo.
- **The eraser really erases.** It used to save an invisible "eraser stroke" on top of your ink, so moving a partly erased stroke brought the erased part back, and moving the eraser mark with a selection could cut holes in other ink. Now lifting the eraser cuts the strokes under it into pieces. Lines, boxes and arrows become straight pieces (sharp corners, the arrowhead stays on its tip), and circles and curves become open curves. Undo brings the whole stroke back in one step.
- Files from 1.0–1.4 that contain eraser strokes are converted when they open, in drawing order, so ink drawn after an eraser pass stays whole.
- **▶ Try a worked example** in **?** opens the reviewed Dirty Circle practice set, after asking whether to add it or replace your pads.
- **Offline website:** the GitHub Pages version installs to a Home Screen with an icon and opens without internet after one visit (`sw.js`, `manifest.webmanifest`, `icons/`). A downloaded `index.html` is unchanged.
- `verify_math.py`: `sin^2(x)` written with a caret now reads like `sin²(x)` (it used to crash), and `2x√x` no longer reads as 2·x·s·q·r·t.
- New `tests/` folder: browser tests for zoom, copy page, the eraser, offline and the example, plus `verify_math` checks. Run `python tests/run_all.py`.
- Docs: the schema's Dirty Circle page count and its `erase` entry; the README lists what's in the repo, including the video-skill handoff folder.

## 1.4.0
- **Zoom and pan:** pinch with two fingers to zoom a page up to 400%, and move two fingers to pan. The page point between your fingers stays under them. On a computer, Ctrl/⌘ + scroll (or a trackpad pinch) zooms at the cursor, and scrolling pans while zoomed.
- Every tool works while zoomed: pen, shapes, text, select (move, resize, the black bar), both erasers and paste. Eraser and selection reach stay the same size on screen.
- **🔍 button** in the pad's bottom bar shows the zoom level when zoomed in; tap it to see the whole page.
- With **Pen only** on, one finger pans a zoomed page instead of doing nothing. A pen keeps drawing if fingers touch the screen.
- Zoom is per page and only for viewing: it isn't saved in files, and exports, Copy image and All pages always show the whole page.
- **⧉ Copy page:** copies the current page to another pad (added at the end) or into the same pad (right after this page). Pads that are full or pinned are greyed out. A minimized pad comes back to show the copy.

## AI starter kit (tools only; the app is unchanged at 1.3.0)
- `AGENTS.md` (and `CLAUDE.md`) point AI assistants to a starter skill.
- `skills/sketch-pads/SKILL.md`: a model-neutral skill for making worksheets, reviewing finished work (speed or verified), follow-up drills and notes. Its **Make it yours** section has defaults an AI can adapt.
- `tools/verify_math.py`: exact checks with SymPy (`value`, `equal`, `derivative`, `antiderivative`, `integral`, `solve`) that accept π, √, ² and −.
- `tools/sketchpad.py` can now load finished files (`Workspace.load`), read them (`handwriting()`, `questions()`, `bbox()`), copy pages (`copy_page`) and add review marks (`tick`, `cross`, `circle_mistake`, `note`). Pictures are kept. Text-width estimates are tighter, so there are fewer false overlap warnings.
- `examples/make_review_example.py` and `dirty-circle-reviewed.json` show a complete review.

## 1.3.0
- **Shapes (╱▾):** line (default), arrow, rectangle, circle/ellipse and a 3-point **curve**, chosen from a small menu on one button. Lines snap to 45°, and boxes and circles snap to square (or hold Shift).
- **Curve:** drag start to end, then drag to bend. With Select, a dot re-bends it. In files, a curve passes through any number of points, so plots are easy to generate.
- **Select** stretches a single shape freely with the corner square.
- **Toolbar settings** in ⚙: choose which buttons show, plus **Reset toolbar**.
- **Open → Add or Replace:** add a file's pads next to yours (up to 5), or replace everything, with a "Save my current pads first" link.
- **Copy all:** copies every page of a pad as one picture.
- Files are now `version: 3`. Files from 1.0–1.2 still open, and an old "line" tool setting becomes the shape tool.
- New **WORKSPACE_SCHEMA.md**, **tools/sketchpad.py** (a worksheet helper with a layout check) and **examples/** (a generated sample, and Dirty Circle with layout fixes and native circles, now 59 KB instead of 106 KB).

## 1.2.0
- **Text boxes (T):** tap and type, wrapping to the box width, in the current color, in Small / Medium / Large text.
- Edit by tapping with T or double-tapping with Select. Erasing all the words deletes the box.
- Text sits under the ink (like pictures), so you can draw on it and the eraser leaves it alone. It locks the page size like ink does.
- Works with Select (move, width handle, size menu), Cut / Copy / Paste, Delete, undo/redo, Clear, autosave, Save/Open, and all exports.
- On tablets, the pad moves up while the on-screen keyboard would cover the box.

## 1.1.0
- **Select (⬚):** lasso or tap to select strokes and pictures. Move them by dragging, resize them with the corner square, and use the Cut / Copy / Delete bar.
- **Paste (📋)** onto any page of any pad, shrunk to fit if needed. Ctrl/⌘+C, X, V and Delete work too.
- **Stroke eraser (⌧)** removes whole strokes. The regular eraser is now 🧽.
- **Pictures (📷 or Ctrl/⌘+V):** shrunk to 2000 px max and compressed, placed under the ink so the eraser can't rub them out. A page with a picture locks its size like ink does.
- **Undo works on whole actions** (stroke, move, cut, paste, clear) and keeps up to 100 steps per page.
- **Autosave moved to the browser's larger storage (IndexedDB)**, with a setting for **On / Ink only / Off**.
- **Storage limit** of 100 MB by default, adjustable up to 500 MB, with a meter. A picture over the limit isn't autosaved, and lowering the limit never deletes anything.
- **Clear saved data** in ⚙ Settings, with two-step confirm and a "Save a copy first" link.
- The two-step **Clear / Delete page / Close** buttons now also cancel when you tap anywhere else.
- **Save** files now include pictures. Files from 1.0 still open.
- A red dot on **Save** shows unsaved changes. The page warns before closing if work would be lost.
- The page's Copy button is renamed **Copy image** so it isn't confused with copying a selection.

## 1.0.0
- First version: up to 5 floating pads, each with up to 5 pages.
- Page size: S / M / L or a custom size set by dragging the ◢ corner. The size locks once the page has ink and unlocks when it's cleared.
- Strokes saved as points, so pages never smear when moved, minimized or redrawn.
- Pen, line and eraser tools, 6 colors, 3 widths, undo/redo, and plain, graph, lined or dot paper.
- 📌 Pin (on top and read-only), minimize to the dock, Tile.
- Pen only (Auto / On / Off) to keep palms from drawing.
- Copy (clipboard), PNG, All pages (one tall labeled picture) and Share.
- Autosave in the browser, plus Save / Open of the whole workspace as a `.json` file.
