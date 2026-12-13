# Sketch Pad Workspace

Floating sketch pads for your tablet or desktop. Work a problem by hand, keep notes beside it, and send a clean picture to an AI or a friend.

It's one HTML file with no install, no account and no server. It works offline.

## Open it

| How | Steps |
|---|---|
| Online | If GitHub Pages is on for this repo (**Settings → Pages →** deploy from the `main` branch), go to `https://steveonw.github.io/sketch-pad-workspace/`. On a tablet, choose **Add to Home Screen** from the browser's share menu so it opens like an app. After one visit it also works **without internet**. |
| Offline | Download `index.html` and open it in any modern browser. |

New to it? Tap **?** and then **▶ Try a worked example**. It opens a calculus practice set that an AI has already reviewed, with ticks, circled mistakes and a short drill.

## What it does

- **Up to 5 floating pads at once.** Drag a pad by its title bar, rename it, minimize it to the bottom bar, or close it. **Tile** lines up all open pads.
- **50 pages per pad by default.** Change the limit in **Settings → Pages per pad**. Use ◀ ▶ ＋ 🗑 in the title bar to manage pages.
- **⧉ Copy a page** to another pad (it goes on the end) or into the same pad (right after this page). Pads at the page limit and pinned destination pads are greyed out.
- **Zoom in to write small.** Pinch with two fingers to zoom up to 400%, and move two fingers together to pan. On a computer, use Ctrl/⌘ + scroll or a trackpad pinch, then scroll to pan. Every tool works while zoomed. The **🔍** button at the bottom shows the zoom level; tap it to see the whole page again.
- **Page size that locks.** Each page starts unlocked: pick **S / M / L**, or drag the ◢ corner to any size. Once the page has ink, text or a picture, its size locks 🔒, so moving, minimizing or resizing the window can't smear it. Clearing the page unlocks it, and ↶ brings everything back.
- **Never smears.** Strokes are saved as points on the page, not as a bitmap, so the page always redraws sharp at any screen size.
- **📌 Pin** keeps a pad on top and read-only, so it works as a reference sheet while you draw in another pad.
- **Tools:** pen, shapes (line, arrow, rectangle, circle/ellipse, curve), text boxes, eraser, stroke eraser, select, 6 colors, 3 widths, undo/redo (Ctrl/⌘+Z, Ctrl/⌘+Y), and plain, graph, lined or dot paper.
- **Pen only:** on *Auto*, finger and palm touches stop drawing once a stylus is used. You can also set it to *On* or *Off*. Two fingers still zoom, and while zoomed one finger pans.

## Shapes

- The **╱▾** button draws shapes. Tap **▾** to pick **Line** (the default), **Arrow**, **Rectangle**, **Circle / ellipse** or **Curve**. The button then shows the shape you picked.
- Drag to draw. Lines snap to 45° angles, and rectangles and ellipses snap to a perfect square or circle when you're close. On a keyboard, hold Shift to force it.
- **Curve (3 points):** drag from start to end, then drag anywhere to bend it through that point. A tap keeps it straight.
- With **Select**, the corner square on a single shape **stretches** it, and the round dot on a curve **re-bends** it.
- Shapes are stored as shapes, not as hundreds of points, so they stay crisp and keep files small.

## Text boxes

- **T** tool: tap the page and type. Tap anywhere else (or press Esc) to finish.
- To edit, tap a text box with **T**, or double-tap it with **Select**. To delete one, erase all its words, or select it and choose **Delete**.
- Text uses the current color. Pick **Small / Medium / Large text** from the size menu next to the line widths.
- Long lines wrap to the box width. With **Select**, the corner square on a single text box changes its **width**, and the size menu changes its **text size**.
- Text sits **under** your ink, like pictures do. You can circle or underline it, and the eraser won't wipe it.
- On an iPad, Apple Pencil's Scribble can write into a text box: handwriting turns into typed text. The pad moves up if the on-screen keyboard would cover the box.
- Text is stored as the words themselves, so it stays sharp at any size and adds almost nothing to storage.

## Select, cut, copy and paste

- **⬚ Select:** draw a loop around some work to select it, or tap a single stroke, text box or picture.
  - Drag inside the dashed box to **move** it. Drag the corner square to **resize** it.
  - The black bar has **Cut**, **Copy**, **Delete** and **✓** (done).
- **📋 Paste** puts what you cut or copied onto the current page, including on another pad or page. If it doesn't fit, it's shrunk to fit.
- Keyboard: Ctrl/⌘+C, X, V, Delete, and Esc to deselect.
- **🧽 Eraser** rubs out ink. It really cuts your strokes into pieces, so moving what's left never brings erased ink back. Boxes and arrows keep their sharp corners and heads. **⌧ Stroke eraser** removes any whole stroke you touch.
- **Undo** steps back one whole action (a stroke, a move, a cut, a clear).

## Pictures

- **📷** adds a photo or screenshot. On a tablet it offers your photo library or the camera. You can also paste a screenshot with Ctrl/⌘+V.
- Pictures are shrunk to at most 2000 px on their longest side and compressed, which keeps them sharp enough to read.
- A new picture is placed at the top left and selected, so you can move or resize it right away.
- Pictures sit **under** your ink, so the eraser won't rub them out. To remove one, select it and choose **Delete**.

## Sending it to an AI or a friend

| Button | What it does |
|---|---|
| **Copy image** | Copies the current page as a picture, ready to paste into Claude or another AI chat. If the browser blocks the clipboard, it saves a PNG instead. |
| **PNG** | Saves the current page (2× resolution, white background). |
| **Copy all** | Copies every page of the pad as one tall picture, ready to paste into an AI chat. |
| **All pages** | Saves every page of the pad as one tall picture, with each page labeled. This is good for "here are my notes and my work." |
| **Share** | On tablets and phones that support it, opens the share sheet. |

**Copy all** and **All pages** scale down very tall images to fit browser limits.

## Saving your work (⚙ Settings)

- **Autosave**:
  - **On** (default): saves everything, pictures included, in this browser.
  - **Ink only**: saves your drawing but not pasted pictures.
  - **Off**: nothing is kept in this browser. This is useful on a shared or school computer.
- **Storage limit:** 100 MB by default. You can raise it to 200, 300 or 500 MB. A meter shows how much you're using.
  - If a picture would go over the limit, it isn't autosaved. The ⚙ button turns red and the meter says why.
  - Lowering the limit never deletes anything.
- **Pages per pad:** Set a positive whole number. The setting is saved in this browser and applies when you add or copy pages. Lowering it keeps all existing pages, including when you open a workspace file.
- **Clear saved data** erases every pad, page and picture saved in this browser and starts fresh.
  - It asks twice: **Yes, erase / No**, with a **Save a copy first** link.
  - Tapping anywhere else, or waiting a few seconds, cancels it. The **Clear**, **Delete page** and **Close** buttons work the same way.
- **Toolbar:** untick buttons you don't use (for example pictures or paper type) to get a shorter toolbar. **Reset toolbar** brings them all back.
- **Save** downloads the whole workspace, pictures included, as a `.json` file. **Open** loads one. If you already have pads open, it asks whether to **add** the file's pads next to yours (up to 5 in total) or **replace everything**. A red dot on **Save** means there are changes you haven't saved to a file.
- The page warns you before closing if work would be lost, for example with autosave off.

**On an iPad or iPhone:** open it from a Home Screen icon (**Share → Add to Home Screen**). Safari can delete data saved by websites after 7 days of not visiting them, but Home Screen web apps are exempt.

## Using it with an AI

Point any AI assistant at this repository. [`AGENTS.md`](AGENTS.md) sends it to a **starter skill**, [`skills/sketch-pads/SKILL.md`](skills/sketch-pads/SKILL.md), which teaches it to:

- **make worksheets** (with a pinned answer key) and notes or diagrams for Sketch Pads
- **review finished work**: you send your saved `.json` plus an **All pages** picture, and it checks the answers (exactly, with SymPy, where it can), circles the first mistake in each problem on a separate **Review** pad, and builds a short follow-up drill

The skill has a **Make it yours** section (course, page size, colors, review mode, drill size, tone) that an AI can adjust to its own style or to you. Your own pads are never changed; reviews always go in a new pad.

## Making worksheets with code or an AI

Workspace files are plain JSON, so worksheets can be generated:

- [`WORKSPACE_SCHEMA.md`](WORKSPACE_SCHEMA.md) describes the format: coordinates, pads, pages, shapes, text boxes, pictures, and a checklist for good layouts.
- [`tools/sketchpad.py`](tools/sketchpad.py) is a small Python helper with no dependencies. It has `text`, `line`, `arrow`, `rect`, `circle`, `curve` and `arc`, plus recipes like `header`, `footer`, `table`, `integral`, `unit_circle`, `axes(...).plot(f)` and `answer_line`. `save()` warns about text that runs off the page or overlaps.
- [`tools/verify_math.py`](tools/verify_math.py) checks math exactly with SymPy, for example `python tools/verify_math.py antiderivative "sin x" "-cos x + C"`. It reads π, √, ² and − the way people type them.
- Examples:
  - [`examples/make_sample.py`](examples/make_sample.py) builds [`examples/sample-worksheet.json`](examples/sample-worksheet.json).
  - [`examples/dirty-circle.json`](examples/dirty-circle.json) is a 5-page MTH 263 practice set with a pinned answer key.
  - [`examples/make_review_example.py`](examples/make_review_example.py) builds [`examples/dirty-circle-reviewed.json`](examples/dirty-circle-reviewed.json), which shows answers checked and a Review pad with ticks and circled mistakes.

To use one, open the `.json` file with **Open**.

## What's in this repo

| Path | What it is |
|---|---|
| `index.html` | The whole app. |
| `sw.js`, `manifest.webmanifest`, `icons/` | Let the website version install to a Home Screen and work offline. A downloaded `index.html` doesn't need them. |
| `AGENTS.md`, `skills/`, `tools/`, `examples/`, `WORKSPACE_SCHEMA.md` | The AI starter kit (see above). |
| `tests/` | Browser tests for the app and tests for `verify_math.py`. Run `python tests/run_all.py` after `pip install playwright sympy` and `playwright install chromium`. |
| `video-skill-handoff/` | A handoff record for AIs: the narrated explainer-video skill made alongside this project, how it was tested, and what was learned. Start with its README. |

## Background

It combines ideas from two earlier projects:

- [EquationWright](https://github.com/steveonw/equationwright): the floating scratch pad with multiple pages and paper types.
- [Flip & Sketch Tutor](https://github.com/steveonw/flip-sketch-tutor): the stroke-based pad that never smears, and the size lock once there's ink.

## License

MIT. See [LICENSE](LICENSE).
