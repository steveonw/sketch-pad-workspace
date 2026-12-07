# Sketch Pad Workspace

Floating sketch pads for your tablet or desktop. Work a problem by hand, keep notes beside it, and send a clean picture to an AI or a friend.

It's one HTML file with no install, no account and no server. It works offline.

## Open it

| How | Steps |
|---|---|
| Online | If GitHub Pages is on for this repo, go to `https://steveonw.github.io/sketch-pad-workspace/`. On a tablet, choose **Add to Home Screen** from the browser's share menu so it opens like an app. |
| Offline | Download `index.html` and open it in any modern browser. |

## What it does

- **Up to 5 floating pads at once.** Drag a pad by its title bar, rename it, minimize it to the bottom bar, or close it. **Tile** lines up all open pads.
- **Up to 5 pages per pad.** Use ◀ ▶ ＋ 🗑 in the title bar. For example, keep notes on one page and refer to them while you work on another.
- **Page size that locks.** Each page starts unlocked: pick **S / M / L**, or drag the ◢ corner to any size. Once there's ink on the page, its size locks 🔒, so moving, minimizing or resizing the window can't smear it. Clearing the page unlocks it, and ↶ brings the ink back.
- **Never smears.** Strokes are saved as points on the page, not as a bitmap, so the page always redraws sharp at any screen size.
- **📌 Pin** keeps a pad on top and read-only, so it works as a reference sheet while you draw in another pad.
- **Tools:** pen, straight line, eraser, 6 colors, 3 widths, undo/redo (Ctrl/⌘+Z, Ctrl/⌘+Y), and plain, graph, lined or dot paper.
- **Pen only:** on *Auto*, finger and palm touches stop drawing once a stylus is used. You can also set it to *On* or *Off*.

## Sending it to an AI or a friend

| Button | What it does |
|---|---|
| **Copy** | Copies the current page as a picture, ready to paste into Claude or another AI chat. If the browser blocks the clipboard, it saves a PNG instead. |
| **PNG** | Saves the current page (2× resolution, white background). |
| **All pages** | Saves every page of the pad as one tall picture, with each page labeled. This is good for "here are my notes and my work." |
| **Share** | On tablets and phones that support it, opens the share sheet. |

## Saving your work

- Everything autosaves in your browser.
- **Save** downloads the whole workspace (every pad and page) as a `.json` file. **Open** loads it back, on this device or another one.

## Background

It combines ideas from two earlier projects:

- [EquationWright](https://github.com/steveonw/equationwright): the floating scratch pad with multiple pages and paper types.
- [Flip & Sketch Tutor](https://github.com/steveonw/flip-sketch-tutor): the stroke-based pad that never smears, and the size lock once there's ink.

## Ideas for later

- Pinch to zoom and two-finger pan on a page
- Copy a page from one pad to another
- Lasso select and move

## License

MIT. See [LICENSE](LICENSE).
