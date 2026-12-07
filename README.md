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
- **Page size that locks.** Each page starts unlocked: pick **S / M / L**, or drag the ◢ corner to any size. Once the page has ink, text or a picture, its size locks 🔒, so moving, minimizing or resizing the window can't smear it. Clearing the page unlocks it, and ↶ brings everything back.
- **Never smears.** Strokes are saved as points on the page, not as a bitmap, so the page always redraws sharp at any screen size.
- **📌 Pin** keeps a pad on top and read-only, so it works as a reference sheet while you draw in another pad.
- **Tools:** pen, straight line, text boxes, eraser, stroke eraser, select, 6 colors, 3 widths, undo/redo (Ctrl/⌘+Z, Ctrl/⌘+Y), and plain, graph, lined or dot paper.
- **Pen only:** on *Auto*, finger and palm touches stop drawing once a stylus is used. You can also set it to *On* or *Off*.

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
- **🧽 Eraser** rubs out ink. **⌧ Stroke eraser** removes any whole stroke you touch.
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
| **All pages** | Saves every page of the pad as one tall picture, with each page labeled. This is good for "here are my notes and my work." |
| **Share** | On tablets and phones that support it, opens the share sheet. |

## Saving your work (⚙ Settings)

- **Autosave**:
  - **On** (default): saves everything, pictures included, in this browser.
  - **Ink only**: saves your drawing but not pasted pictures.
  - **Off**: nothing is kept in this browser. This is useful on a shared or school computer.
- **Storage limit:** 100 MB by default. You can raise it to 200, 300 or 500 MB. A meter shows how much you're using.
  - If a picture would go over the limit, it isn't autosaved. The ⚙ button turns red and the meter says why.
  - Lowering the limit never deletes anything.
- **Clear saved data** erases every pad, page and picture saved in this browser and starts fresh.
  - It asks twice: **Yes, erase / No**, with a **Save a copy first** link.
  - Tapping anywhere else, or waiting a few seconds, cancels it. The **Clear**, **Delete page** and **Close** buttons work the same way.
- **Save** downloads the whole workspace, pictures included, as a `.json` file. **Open** loads it back, on this device or another one. A red dot on **Save** means there are changes you haven't saved to a file.
- The page warns you before closing if work would be lost, for example with autosave off.

**On an iPad or iPhone:** open it from a Home Screen icon (**Share → Add to Home Screen**). Safari can delete data saved by websites after 7 days of not visiting them, but Home Screen web apps are exempt.

## Background

It combines ideas from two earlier projects:

- [EquationWright](https://github.com/steveonw/equationwright): the floating scratch pad with multiple pages and paper types.
- [Flip & Sketch Tutor](https://github.com/steveonw/flip-sketch-tutor): the stroke-based pad that never smears, and the size lock once there's ink.

## Ideas for later

- Pinch to zoom and two-finger pan on a page
- Copy a whole page from one pad to another

## License

MIT. See [LICENSE](LICENSE).
