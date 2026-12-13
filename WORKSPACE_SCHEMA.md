# Workspace file format

This is the format of the `.json` files that **Save** writes and **Open** reads. It's written for people and AIs who want to **generate** worksheets or notes for Sketch Pads.

- **Easiest route:** use [`tools/sketchpad.py`](tools/sketchpad.py). It writes this format for you, has ready-made pieces (header, table, integral, unit circle, axes and plots), and warns about layout problems.
- **Examples:** [`examples/sample-worksheet.json`](examples/sample-worksheet.json) is built by [`examples/make_sample.py`](examples/make_sample.py). [`examples/dirty-circle.json`](examples/dirty-circle.json) is a 5-page worksheet with a 5-page answer key (10 pages in all).
- **Version:** this page describes `version: 4` (Sketch Pads 1.5). Earlier workspace files still open. App versions before 1.5 only read the first five pages of each pad.

## Coordinates

- Each page has its own coordinate system, in **page units**. `(0, 0)` is the **top-left** corner, x grows to the right, and **y grows down**.
- One unit is one screen pixel when the page is shown at 100%. Pages that don't fit the screen are scaled down, but the coordinates don't change.
- Page sizes are **S** 360×260, **M** 560×400 and **L** 800×560. Any size from 160×120 to 4000×4000 works. Large pages are hard to use on a tablet, so L is a good maximum.
- Leave about **24 units of margin** on every side.

## Top level

```json
{
  "app": "sketch-pad-workspace",
  "version": 4,
  "pads": [ /* 1 to 5 pads */ ],
  "images": { "<image id>": "data:image/webp;base64,..." }
}
```

`images` holds the picture data that pages refer to. Leave it as `{}` if there are no pictures.

## Pad

```json
{
  "name": "Practice",
  "x": 8, "y": 8,
  "min": false,
  "pinned": false,
  "cur": 0,
  "tool": "pen", "shape": "line",
  "color": "#111827", "width": 2, "textSize": 20,
  "pages": [ /* 1 or more pages */ ]
}
```

| Field | Meaning |
|---|---|
| `name` | Title shown on the pad (up to 40 characters). |
| `x`, `y` | Window position on the screen, in pixels from the top-left of the work area. |
| `min` | `true` starts the pad minimized in the bottom bar. |
| `pinned` | `true` makes the pad read-only and keeps it on top. Use it for answer keys and reference sheets. |
| `cur` | Which page is showing (0-based). |
| `tool` | Starting tool: `pen`, `shape`, `text`, `select`, `erase` or `serase`. |
| `shape` | Shape for the shape tool: `line`, `arrow`, `rect`, `ellipse` or `curve`. |
| `color`, `width`, `textSize` | Starting color, line width (2, 3.5 or 6) and text size (14, 20 or 28). |

**Tip:** to show a practice pad and its answer key side by side on wide screens, set the key's `x` to the practice pad's x + page width + about 30 (for example `830` for L pages). A pinned pad always stays on top of unpinned ones.

## Page

```json
{
  "w": 800, "h": 560,
  "paper": "plain",
  "strokes": [ ],
  "texts": [ ],
  "images": [ ]
}
```

`paper` is `plain`, `graph` (25-unit grid), `lined` (32-unit lines and a margin) or `dots`.

**Layers, from bottom to top:** paper, then pictures, then text, then strokes (ink and shapes). The eraser only affects strokes, so text and pictures can't be rubbed out by accident. A page with any content locks its size in the app.

## Strokes (ink and shapes)

Every stroke has `id` (a unique string), `t` (type), `c` (color as `#rrggbb`), `w` (line width in units) and `p` (a flat list of numbers `[x1, y1, x2, y2, ...]`).

| `t` | `p` holds | Drawn as |
|---|---|---|
| `pen` | 1 or more points | Freehand ink, smoothed. A single point draws a dot. |
| `line` | `[x1, y1, x2, y2]` | Straight line. |
| `arrow` | `[x1, y1, x2, y2]` | Straight line with the arrowhead at (x2, y2). |
| `rect` | `[x1, y1, x2, y2]`: two opposite corners | Rectangle outline. |
| `ellipse` | `[x1, y1, x2, y2]`: corners of its bounding box | Ellipse outline (a circle when the box is square). |
| `curve` | 2 or more points | Smooth curve that **passes through every point**. 3 points make an arc. Use 15–30 points for a graph. |
| `erase` | points | Only in files from Sketch Pads 1.0–1.4: an eraser pass. Since 1.4.1 the app cuts the ink under it when the file opens and never saves these. Don't generate them. |

Examples:

```json
{"id":"c1","t":"ellipse","c":"#94a3b8","w":1.8,"p":[89,146,411,468]}
{"id":"a1","t":"arrow","c":"#2563eb","w":2,"p":[60,450,200,450]}
{"id":"k1","t":"curve","c":"#16a34a","w":2,"p":[260,470,340,420,420,470]}
```

A curve through widely spaced points can bulge slightly between them. Add more points where you need precision.

## Text boxes

```json
{"id":"t1","x":25,"y":94,"w":420,"size":18,"c":"#111827","s":"1. Label the axis points."}
```

| Field | Meaning |
|---|---|
| `x`, `y` | **Top-left** corner of the box. |
| `w` | Box width. Text wraps at word boundaries to fit it, and `\n` starts a new line. |
| `size` | Font size in units (14, 20 and 28 are the app's presets; anything from 6 to 200 works). |
| `c`, `s` | Color and the text itself (plain Unicode: π √ ∫ θ ≤ ≥ → ² ³ and so on all work). |

**Measuring text:**
- The font is the device's system UI font, so widths vary a little between devices.
- Each line is `size × 1.3` tall, so a box's height is **lines × size × 1.3**.
- An average character is about `0.55 × size` wide. Leave slack in `w` so a line doesn't wrap differently on another device.
- There's no math formatting. For an integral, place a large `∫` (about 1.5× the text size), put the bounds as two small text boxes beside it, and the expression after them. `Page.integral()` in the helper does this.

## Pictures

```json
{"id":"i1","img":"<image id>","x":10,"y":10,"w":300,"h":200}
```

`img` points to an entry in the top-level `images` map (a data URL). The app shrinks pictures to at most 2000 px on their longest side when you add them, so keep generated ones similar.

## IDs and validation

- `id`s must be unique within a file. Any short string works. Duplicates are renamed when the file is opened.
- On opening, the app quietly fixes or drops anything invalid. It drops unknown types, bad colors and pictures with no data. It clamps out-of-range sizes, keeps at most 5 pads, and cuts off anything before an old 1.0 "clear" marker.
- The app preserves every valid page in those pads. The browser's **Pages per pad** setting only limits adding and copying. The Python helper uses the same default of 50 and accepts a `page_limit` when creating or loading a `Workspace`.

## Checklist for generated worksheets

1. Keep everything at least 24 units from the page edges.
2. Make text boxes wide enough. Estimate `len(text) × 0.55 × size` per line, and leave room for one extra line.
3. Don't put labels on top of lines. Keep axis and point labels a few units away from strokes.
4. Use guide colors for structure (`#94a3b8` for diagrams, `#cbd5e1` for tables and answer lines) and darker colors for questions.
5. Put answers in a **separate pad** with `"pinned": true` and `"min": true`, with its pages in the same order as the practice pages.
6. Open the file in Sketch Pads and look at every page before sharing it. `tools/sketchpad.py` prints warnings for text that runs off the page or overlaps.
