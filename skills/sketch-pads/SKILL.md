---
name: sketch-pads
description: Make worksheets, notes and diagrams for Sketch Pads (sketch-pad-workspace .json files), and review finished work saved from it - check the answers, mark mistakes on a review pad, and build follow-up practice. Use whenever someone shares or asks for a Sketch Pads file, a worksheet for their tablet sketch pad, or feedback on handwritten work from it.
---

# Sketch Pads skill (starter version)

This is a **starter skill**. Any AI assistant can use it as is, or copy it and adjust the **Make it yours** section to fit its own style and the person it's helping. It assumes you can read files, write files, and ideally run Python. Without Python, work from `WORKSPACE_SCHEMA.md` directly.

## What Sketch Pads is

[Sketch Pad Workspace](https://github.com/steveonw/sketch-pad-workspace) is a single offline HTML file (`index.html`) for drawing and writing by hand on a tablet or desktop:

- Up to **5 floating pads**, each with **50 pages by default**. The page limit is adjustable in Settings.
- Pages hold **ink**, **shapes** (line, arrow, rectangle, ellipse, curve), **text boxes** and **pictures**.
- A page's size **locks** once it has content.
- A **pinned** pad is read-only and stays on top, which makes it good for answer keys.
- Work is saved as a `.json` **workspace file**, and **Open** can add a file's pads next to the ones already open.
- **All pages** or **Copy all** export a pad as one tall picture.

## Make it yours

Edit these defaults to fit your style and the person you're helping. Everything below refers to them.

| Setting | Default |
|---|---|
| Course / subject | MTH 263 (Calculus I). Change it for other courses. |
| Page size | `L` (800×560). Use `M` for phones and small tablets. |
| Colors | questions `ink`, titles `blue`, answer keys `green`, corrections `red`, guide lines `guide` / `faint` |
| Review mode | **speed** (see below). Use **verified** for exam prep or when asked. |
| Drill size | 4 problems, with an answer key |
| Tone of feedback | short, specific, encouraging; name the first mistake, not every flaw |
| Footer | `COURSE • topic` on every page |

If the person has stated preferences (for example "always give me 6 problems" or "no answer keys"), those win over this table.

## Files in the repository

| File | Use |
|---|---|
| `WORKSPACE_SCHEMA.md` | The file format: coordinates, pads, pages, shapes, text metrics, and a layout checklist. **Read it before writing JSON by hand.** |
| `tools/sketchpad.py` | Python helper with no dependencies. It builds files (`text`, shapes, `curve`, `arc`, `table`, `integral`, `unit_circle`, `axes().plot()`, `header`, `footer`, `answer_line`), loads finished files (`Workspace.load`, `handwriting()`, `questions()`), adds review marks (`copy_page`, `tick`, `cross`, `circle_mistake`, `note`), and checks layout when you `save()`. |
| `tools/verify_math.py` | Exact math checks with SymPy: `value`, `equal`, `derivative`, `antiderivative`, `integral`, `solve`. It accepts π, √, ², −. |
| `examples/make_sample.py` | Builds a worksheet with an answer key, from scratch. |
| `examples/make_review_example.py` | Loads a worksheet, checks answers, and builds a review pad. |
| `examples/dirty-circle.json` | A real 5-page practice set with a pinned answer key. |

To install this skill outside the repo, copy `tools/sketchpad.py`, `tools/verify_math.py` and `WORKSPACE_SCHEMA.md` into this folder (for example into `scripts/` and `references/`) and update the paths.

## 1. Make a worksheet

1. **Settle what it covers:** topic, how many problems, and whether to include a key. Ask only if it's genuinely unclear; otherwise use the defaults.
2. **Write the problems and their answers first**, before any layout. Check every answer: run `verify_math.py` when you can, and work it by hand otherwise.
3. **Build the file** with `sketchpad.py`:
   - Use one **practice pad**: `header()`, the questions, `answer_line()` or blank space for working, and `footer()`.
   - Add an **answer-key pad** with `pinned=True, minimized=True`, with its pages in the same order. It's placed to the right of the practice pad automatically.
   - Leave real room for handwriting, roughly 60–120 units of height per problem.
4. **Save** and fix every warning that `save()` prints.
5. **Look at it if you can.** Open the file in Sketch Pads, or have the person do it, and check each page for overlaps. Text widths in `sketchpad.py` are estimates.
6. **Deliver** the `.json` and tell the person: open Sketch Pads, choose **Open**, pick the file, and choose **Add to my pads** to keep what they already have open.

```python
from sketchpad import Workspace
ws = Workspace()
pad = ws.pad("Practice")
pg = pad.page("L")
pg.header("PRACTICE 1/1  •  Exact values", "No calculator.")
pg.para("a) sin(5π/3) =", 20); pg.answer_line(220, pg.cursor - 8, 160)
key = ws.pad("Answer key", pinned=True, minimized=True)
kp = key.page("L"); kp.header("KEY 1/1  •  Exact values", color="green")
kp.para("a) −√3/2   (quadrant IV, reference angle π/3)", 20, "green")
ws.save("exact-values.json")
```

## 2. Review finished work

The person sends their saved `.json`, ideally with a picture of the pages (**All pages** or **Copy all**).

- The **picture** is how you read handwriting. Pen strokes in the JSON are just coordinates and can't be read reliably.
- The **JSON** gives you the exact question text and positions, and the file you'll add the review pad to.
- If you only have the JSON, ask for the picture.

**Speed review (default):**
1. Go through the pages in order. For each question, note what you read as their answer and their key steps.
2. Check each answer, with `verify_math.py` where possible.
   - For antiderivatives, check that the derivative of their answer gives back the integrand (`antiderivative`).
3. For each wrong answer, find the **first** step that went wrong. That's the useful feedback, not just the final value.
4. If a reading you're unsure of would change the result, **ask before grading it**. For example: "Is that a 5 or an s?"
5. Build a **review pad** and send the file back with a short summary: the score, the 1–2 patterns behind the mistakes, and what to practice next.

**Verified review (exam prep, or when asked):** the same steps, plus:
- Re-read every answer a second time from the picture.
- List anything you're unsure you read correctly, and confirm it with the person before grading it.
- Check intermediate steps, not just final answers.
- Say which results SymPy confirmed and which you checked by reasoning.

**The review pad:**
- Load the file with `Workspace.load`.
- Add a pad named like `"<topic> • Review"` with `pinned=True`.
- Use `copy_page()` for each page you comment on.
- Mark the copy:
  - `tick()` for correct answers
  - `circle_mistake(x, y, w, h, "the fix")` for errors, placed using the answer's position from `handwriting(box)` or the question's position from `questions()`
  - `note()` for a one-line summary
- **Never change the person's own pads.** The review goes in its own pad.
- Watch the 5-pad limit. If it's full, put the review in a new file instead.
- See `examples/make_review_example.py`.

**Keep the two checks separate.** SymPy can confirm whether the math is right. It can't confirm you read the handwriting correctly. Say so when it matters.

## 3. Follow-up drill

- Build 3–5 new problems that target the **first-mistake patterns** you found. Use the same skill and new numbers, not copies of the missed problems.
- Make it the same way as a worksheet: a practice pad plus a pinned answer key.
- Keep it short; the point is focused repetition.

## 4. Notes and diagrams

For notes, cheat sheets or diagrams:
- Use text boxes and shapes.
- Use `curve()` or `axes().plot()` for graphs, and `arc(..., arrow=True)` for rotation arrows.
- Use guide colors for structure, so the person's own ink stands out.

## Rules that keep files working

- At most **5 pads**. The Python helper defaults to **50 pages** per pad and accepts a `page_limit`. Pages up to 800×560 are best on tablets.
- **Don't invent fields.** The app drops anything that isn't in `WORKSPACE_SCHEMA.md` when it opens a file. To link work to questions, use positions, not custom IDs.
- There's **no LaTeX or math formatting**. Write math in plain Unicode (π, √, ², ∫, θ, ≤, →). For definite integrals, use `integral()`, which places the bounds as small text.
- Keep 24 units of margin on every side, and keep labels off lines.
- Answer keys go in a **pinned, minimized** pad, never on the practice page.
- When you deliver a file, give it a plain name (letters, digits, spaces, `-` and `_`).
