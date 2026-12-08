---
name: narrated-explainer-video
description: Make a narrated explainer, lesson or training video, 30 seconds to many minutes, from a topic or notes. Code-drawn boards build up as the voice speaks (graphs, typeset formulas, diagrams, maps, flowcharts, charts, moving parts) or hold still with highlights on each word. Local Kokoro voice timed word by word, chapters, captions, levelled sound, checks.
---

# Narrated explainer video

A teacher at a board. Each **scene** is one board drawn with code and the sentences spoken over it. On a **drawn** scene, parts of the board draw themselves on, formulas write on, rectangles grow, points move, each **at the word that names it**. On a **still** scene, the finished board is there from the start and highlights point at what each sentence names. One narration runs through all the scenes; the next board fades in during the pause between them.

For a story with characters (a motion comic, a trailer), use `motion-comic-video` instead; this skill is for teaching and explaining.

**Done means all of these exist and pass:**
- `L.check()` reports 0 problems
- you opened every page of the contact sheets and every cue lands on the thing its sentence names
- `L.check_audio(...)` reports no PROBLEM
- `final.mp4` is rendered, and you pulled 2-3 frames from it and looked at them
- every fact on the boards and in the narration was checked by code (see step 4)

## Setup

```bash
pip install skia-python numpy pillow matplotlib onnxruntime espeakng-loader phonemizer-fork sherpa-onnx huggingface_hub   # and ffmpeg on PATH
# add --break-system-packages if pip refuses to install into the system Python
```

Download both models once (about 340 MB):

```python
from huggingface_hub import hf_hub_download
K = "models/kokoro"; A = "models/sherpa-onnx-zipformer-small-en-2023-06-26"
for f in ["onnx/model.onnx", "tokenizer.json", "voices/af_heart.bin"]:
    hf_hub_download("onnx-community/Kokoro-82M-v1.0-ONNX", f, local_dir=K)
for f in ["encoder-epoch-99-avg-1.int8.onnx", "decoder-epoch-99-avg-1.onnx", "joiner-epoch-99-avg-1.int8.onnx", "tokens.txt"]:
    hf_hub_download("csukuangfj/sherpa-onnx-zipformer-small-en-2023-06-26", f, local_dir=A)
```

- **Voice: Kokoro v1.0.** Download it once into one folder, from Hugging Face `onnx-community/Kokoro-82M-v1.0-ONNX`: `onnx/model.onnx` (326 MB), `tokenizer.json`, and `voices/af_heart.bin` plus any other voices. Keep that layout and pass the folder to `L.narrate(...)`.
- **Speech recogniser** (word timing and the audio check): `sherpa-onnx-zipformer-small-en-2023-06-26` from the sherpa-onnx GitHub releases (tag `asr-models`), or the same files from Hugging Face `csukuangfj/sherpa-onnx-zipformer-small-en-2023-06-26`. Only four files are needed (about 30 MB): `encoder-epoch-99-avg-1.int8.onnx`, `decoder-epoch-99-avg-1.onnx`, `joiner-epoch-99-avg-1.int8.onnx`, `tokens.txt`. Keep them in a folder with that name; it is found next to or inside the Kokoro folder (also in a sibling `models/` or `asr/` folder), or pass `asr="..."` to `L.narrate` / `L.use_labels`, or set `BOARD_VIDEO_ASR`. Without it everything still works, but cues fall back to an estimate (up to ~0.4 s late) and a WARNING says so.

## The golden rule

**Name things; don't compute them.** Every bug in testing came from a number worked out by hand: a time, a coordinate, a drawing order. So:
- Timing comes from **words**: a cue sits in the sentence right before the word it belongs to.
- Things on the board are **named parts**: `[draw graph]`, never coordinates or times.
- Motion is a **variable** that cues animate (`[go theta pi/2 1s]`), drawn by a small function.
- Math values come from **code** (one module the boards, the narration and the checks all import), never typed in by eye.
- **Custom drawings (a map, a cut-away, a machine) still need coordinates.** Keep them few: set a handful of anchor numbers at the top, place shapes relative to those, then let `b.label` put labels beside shapes and `b.column` stack text, instead of placing each by hand.

## Workflow

### 1. Plan the scenes

- Read the source. Ask about length, audience and look only if unclear.
- **One idea per scene**, 4-9 sentences each, each with a title (titles become chapters) and a one-line purpose.
- **Size from words:** Kokoro Heart at speed 1.0 speaks about 165-175 words per minute while speaking (math narration with short words runs fast) and about **145-150 including pauses**: size from that second number. 5 minutes is about 730 words, 7-8 scenes; 10 minutes about 1,450 words. `narrate` prints the measured pace. A requested length is a target: within about 15% is fine.
- **Drawn or still?** Drawn when the picture should build up with the explanation (a graph, a computation, a diagram). Still for recaps, lists, summaries and quiz cards: quicker to make and calmer to watch. Mix them freely.
- A strong teaching shape: a hook question, the building blocks one scene each, the payoff with real numbers, a recap, a test-yourself question, then the answer on the next scene.

### 2. Write the narration

- **One sentence per line**, written exactly as spoken: "x squared", "two point six two five", "f of x sub i". No digits, symbols or abbreviations (`check()` catches them).
- Short sentences (6-25 words), each pointing at one thing on the board.
- **Fix errors in the source** rather than repeating them, and tell the user what you corrected.
- One spelling variant throughout ("color" or "colour", matching the board).
- **Quiz:** the question gets `[wait 4]` or more after it (think time; `check()` insists), and the answer goes on the next scene.
- One narrator unless the piece has dialogue (see "Several voices").

### 3. Draw the boards and put cues in the script

Copy `examples/riemann_slice.py` (four scenes: drawn, formulas, live counter, still quiz) or `examples/cosine.py` / `examples/water_cycle.py` (one-scene pieces). Reusing their patterns, helpers and even scenes is fine, including for a Riemann-sum lesson. The canvas is **1600 x 900** logical units, (0, 0) top-left, y down, about 60 units of margin.

```python
from board import Board
from lesson import Lesson

b = Board("dark")                                   # or "light"
with b.part("title"): b.math(70, 40, r"Example: $f(x) = x^2$ on $[0,\,2]$", 44, bold=True)
col = b.column(790, 200, gap=44)                    # a column of text and formulas, stacked by real height
col.row([("a_v", r"$a = 0,$"), ("b_v", r"$b = 2$")], 36, spacing=22)   # side by side, one part each
col.math("dx", r"$\Delta x = \dfrac{b-a}{n} = \dfrac{1}{2}$", 38, "accent")
col.text("watch", "Watch out: 5 points, but only 4 rectangles", 32, "highlight", bold=True, gap=60)

SCRIPT = """
[draw title 0.8s] Let's use four rectangles.
[draw dx 0.9s] Delta x is two minus zero, divided by four, which is one half.
"""

L = Lesson("Riemann sums: area the long way")
L.scene("Step one: the width", b, SCRIPT)               # drawn scene
L.scene("Recap", b10, SCRIPT10, still=True)             # still scene: whole board at once, cues only point
```

- **Name the scene's title part `"title"`** and cue `[draw title ...]` in the scene's **first** sentence: it then starts writing on while the scene fades in, so a new board never sits blank.
- **One cue per named item.** When the narration lists things ("zero, one half, one, one and a half"), give each its own part and put a cue right before each word. Don't draw them all at once. Spoken lists are fast (about 0.3 s between items): keep each draw shorter than that gap (`[draw h1 0.3s]`) if they should appear one after another rather than together.
- **Write values on the board the way they are spoken**: if she says "one half", show ½, not 0.5.
- **Point at what the sentence names**, and nothing just to have a highlight. To point at a line or curve ("the top edge, which curves"), use `[trace PART]`, not a ring around empty space.
- **Shading for error or difference:** two colours, one for area added and one for area missed, both different from the main shapes, with a small key.
- Keep diagrams simple: one idea per drawing, lots of empty space. Label simplified models on the board.
- **Lay out columns with `b.column(x, y, gap)`**, not by picking y values: each `col.text` / `col.math` / `col.row` goes `gap` below the real ink of the one above, so fractions and sums never collide and nothing needs nudging. `gap=` on one call changes the space above it; `x=` indents one item; `col.space(h)` adds room. Picking y positions by hand was the slowest step in testing.
- **Tall formulas need room:** a Σ or ∫ with limits, or a `\dfrac`, reaches about 0.6 × size above its `y` and as far below its line. Leave that gap to the line above; `check()` reports text and formulas that touch.
- **Highlighting a moving part:** a `[box]` or `[ring]` sees only a part's fixed items, never what its live function draws. Give the live drawing its area: `b.live(fn, box=(x, y, w, h))` (cover just the moving drawing, not labels next to it).
- **A drawing cued after the last word of a scene's last sentence** is given time to finish before the next board fades in (`narrate` lengthens that pause and prints a note saying so). With an outside recording that can't be stretched, `check()` reports it as cut off: move the cue before the last word.

### 4. Check the facts

Write a small `validate.py` that recomputes every number on the boards and in the narration (sympy or plain Python) and fails loudly. Put the values in one module that the boards import. Check the **spoken** form in code too, with `scripts/spoken.py`:

```python
from spoken import say, say_frac, says
script = L.sentences()
assert says(script, M4)                          # M4 = 2.625 -> "two point six two five"
assert says(script, Fraction(21, 4), mixed=True) # "five and a quarter"
assert says(script, say_frac(84, 16))            # "eighty four sixteenths" (not reduced)
```

Save `validation.md`: what was checked, and any source errors you corrected. **Facts that aren't numbers** (how a mechanism works, a definition, a history): check the counts and lists in code (four parts on the board and "four parts" in the narration), and list the rest in `validation.md` under "checked by hand", with what you checked them against.

### 5. Narrate, check, look, render

```python
L.narrate("models/kokoro", voice="af_heart", workdir="out", asr="models/sherpa-onnx-zipformer-small-en-2023-06-26")
L.check()                                       # fix every PROBLEM, including highlights that cut through text
L.contact_sheets("out/sheets")                  # one page per scene: OPEN EVERY PAGE
L.check_audio()                                 # listens back to every sentence (uses the same recogniser)
L.clip(28, 40, "out/clip.mp4")                  # optional: a short piece with sound, e.g. across a scene change
L.render("out/final.mp4")                       # chapters, caption track, sound levelled to -16 LUFS
```

- **Every new Python run starts on estimated timing.** Call `L.narrate(...)` again at the top of each run (unchanged sentences come from the cache in seconds) or `L.use_labels("out/labels.txt", "out/narration.wav")` before `check`, `contact_sheets`, `check_audio` or `render`. `check()` says "timing: estimate" and prints a NOTE when it ran without narration.
- Re-running `narrate` only voices sentences that changed (sentence cache); word times are cached in `words.json`.
- **Without narration yet**, `L.check()` and `L.contact_sheets(...)` work on estimated timing (150 wpm): good for a first look at the boards before voicing.
- **The contact sheet page** for each scene has the finished board large at the top, then one frame a moment after every group of cues **finishes moving**, labelled `S3.4  1:42.3 (+11.2s)` (scene.sentence, video time, time into the scene) with the sentence. Check that every highlight sits on the right thing and that nothing overlaps or runs off.
- **Fix one scene:** edit it, then `L.render("out/final.mp4", only=[3])` redraws just scene 3 and re-joins the rest (seconds). Only valid when the narration did not change; after re-narrating, render everything.
- After rendering, pull 2-3 frames: `ffmpeg -ss 95 -i out/final.mp4 -frames:v 1 f.png`, and look.
- `check_audio` leaves single letters and math names (x, n, pi, theta) out of its pass/fail rate, because the recogniser mishears them. A "check" line is usually a recogniser quirk (it doesn't know "Riemann", hears "four" as "for"); respell a word only if a real word is consistently misheard, and ask the person to listen when in doubt.

## Cues

| Cue | Does |
|---|---|
| `[draw PART 2s]` | Draws the part on: guide lines first, then other lines and shapes, then text and formulas in the order you created them (text types out, formulas write on left to right). Default duration: to the end of the sentence (0.8-3 s). |
| `[show PART 0.4s]` / `[hide PART]` | Fades in or out. Moving (live) parts and shading use `show`. |
| `[ring PART]` `[box PART]` `[underline PART]` | Highlights until the next sentence starts, or for a given time (`[ring x 1.5s]`). In a spoken list ("case, [box powder] powder, [box primer] primer…") each highlight hands over to the next one in the same sentence instead of piling up. Works on aliases too. A ring on a short, wide label is big; a box hugs it more tightly. |
| `[trace PART]` | Redraws the part's lines (a curve, an edge, an arrow) in the highlight colour, until the next sentence. |
| `[go VAR VALUE 1s]` | Animates a variable. Values like `pi/2`, `2pi`, `0.5`. Add `ending` to **arrive** at the cue instead of starting there. |
| `[set VAR VALUE]` | Jumps a variable to a value. |
| `[wait 3]` | Extra pause after this sentence: think time, or a beat after a big moment. On a scene's last sentence the board stays fully up for those seconds, then the scene changes (a quiz countdown of N s pairs with `[wait N]`). |
| `[voice NAME]` | This sentence is spoken by NAME from the cast (see "Several voices"). |

- A cue fires at the start of the word right after it (0.08 s early, which reads as in sync). A cue at the end of a sentence fires as the sentence ends, so its drawing plays in the pause.
- **Don't split sentences for timing**: whole sentences sound natural, and word timing already places every cue.
- On a drawn scene, a part that's never drawn or shown is visible from the start, and `check()` warns about it. On a still scene that's normal; only parts with a `show` cue (a quiz timer) wait for it.

## Drawing on the board

All of these return the item. Colors are theme names (`ink`, `muted`, `guide`, `faint`, `blue`, `red`, `green`, `orange`, `purple`, `accent`, `highlight`, `fill`) or hex, including `#rrggbbaa` for see-through fills.

- **Text:** `b.text(x, y, s, size, color, w=wrap_width, align="left|center|right", bold=, mono=)`. `y` is the **top** of the text; each line is size x 1.3 tall. π θ √ ∫ always render.
- **Formulas:** `b.math(x, y, s, size, color, align=, bold=)`. `s` is text with `$...$` math in it (matplotlib mathtext): `\dfrac{a}{b}` (full-size fraction; `\frac` is small), `x^2`, `x_i`, `\sum_{i=1}^{n}`, `\lim_{n\to\infty}`, `\int_0^2`, `\Delta`, `\cdot`, `\approx`, `\left( \right)`. Same `y` convention as `b.text`, so a formula and a text line at the same `y` share a baseline; tall pieces reach above and below. Highlights fit the actual ink. Plain text in it uses the board font.
- **Lines and arrows:** `b.line(x1, y1, x2, y2, color, width, dash=(10, 8))`, `b.arrow(...)` (head at x2, y2).
- **Shapes:** `b.rect(x, y, w, h, color, width, fill=, radius=, reveal="up")` (`reveal` grows a bar or rectangle upward), `b.ellipse(x, y, w, h)`, `b.circle(cx, cy, r)`, `b.dot(x, y, r, color)`, `b.polygon(points, fill)` (a filled area, such as shading between a curve and a line).
- **Curves:** `b.curve([(x, y), ...])` (smooth, through every point; `closed=True, fill=` for a blob, an island, a cell), `b.arc_between(x1, y1, x2, y2, bend=0.25)` (a smooth route or bridge from one point to another; bend is how far it bows, negative the other way), `b.polyline(points)`, `b.arc(cx, cy, r, a0, a1, arrow=True)` (part of a circle: radians, counterclockwise).
- **Labels beside shapes:** `b.label("isle3", "Glass Lake", size=26)` puts the text next to that part without coordinates: it tries right, below, above, left and keeps the first spot clear of other ink (shapes it sits inside, like a map card, don't count). `side="left"` forces a side; the label draws with its part, or `into="name"` gives it its own.
- **Pictures:** `b.image(path, x, y, w, h)`.
- **Aliases:** `b.alias("halfpi", item)` names one item for highlight cues without making it a part.
- **Theme colours by name or value:** `b.color("bg")` gives the hex of a theme colour (for a shape that should look like a hole in the board).

**Moving (live) parts** are drawn fresh every frame from variables:

```python
b.var("theta", 0)
def point(d, v, t):                 # d draws, v("name") reads a variable, t is the time in seconds
    x, y = d.on_circle(430, 540, 250, v("theta"))
    d.dot(x, y, 12, "red")
with b.part("point"): b.live(point)                  # layer="under" draws below the board; box=(x, y, w, h) for highlights
```

- `d` has `line`, `arrow`, `circle`, `dot`, `curve`, `polyline`, `polygon(points, fill, color=)`, `rect(x, y, w, h, fill, color=, radius=)`, `wedge`, `arc`, `text`; each takes `alpha=`, most take `glow=True`; `d.c` is the raw skia canvas for anything else.
- **A part can mix fixed items and a live function:** `[draw part]` draws the fixed items on and shows the live drawing at the same moment. If the moving bit should appear on its own word, put it in its own part and `[show]` it.
- `v.peak("lap")` gives a variable's highest value so far.
- A counter: a variable from 0 to 1 and a function turning it into n (see scene 3 of `riemann_slice.py`, which runs n from 4 to 1,000).

**Themes:** `"light"` (white board) and `"dark"` (chalkboard with a faint grid, where coloured lines glow). Use one theme for the whole video.

## Packs

- **`math_pack`:**
  - `axes(b, box, x=(min, max), y=(min, max), x_ticks=[(value, "label")], y_ticks=...)` returns `ax` with `ax.plot(f)` (a board item), `ax.trace(d, f, upto)` (a graph drawn partway, in a live part), `ax.to_px(x, y)`, `ax.ticks["label"]` (for `b.alias`).
  - `unit_circle(b, cx, cy, r, points=, angles=, rays=)`, `on_circle(cx, cy, r, a)`.
- **`general_pack`** (numbered parts you draw in turn): `flow(b, steps, x, y, w, h, gap, direction="right|down")` (parts `step1…`, `arrow2…`), `label_box`, `connect(b, A, B)`, `bullets(b, x, y, items)` (`bullet1…`), `timeline(b, x, y, w, [(label, sub), ...])` (`timeline`, `event1…`), `bar_chart(b, box, [(label, value)])` (`chart`, `bar1…`, growing upward; each value is printed on its bar, so there's no y axis), `callouts(b, image, box, [(fx, fy, label, side)])` (`picture`, `callout1…`).

## Scene changes and timing

- The next board fades in **during the pause** before its first sentence: at most 1.2 s early, finishing before she speaks. The old board holds through a long pause, so a quiz countdown stays up.
- **Pauses:** 0.45 s after every sentence (`gap=` changes it). Keep that default: in a listening test the even rhythm was preferred. `Lesson(..., pauses="natural")` is an option that varies each gap (0.25-1.0 s) by sentence length, after a highlighted result, and before a new step ("Next…", "So…"); it makes a video about 3% longer.
- Scene changes get a slightly longer pause than sentences (sentence gap + 0.4 s). `[wait N]` on a scene's last sentence keeps that board fully up for N seconds first; a drawing cued after a scene's last word gets time to finish.
- Each scene is encoded to its own file and joined without re-encoding; the narration is levelled toward -16 LUFS with peaks below about -1.5 dBFS. Kokoro's loudest peaks (sharp consonants such as "x") sit 20-24 dB above its average, so a fast limiter trims them first and one plain gain does the rest. Limiting is **capped at 7 dB**: by ear, 7.6 dB was clean and 9.8 dB sounded rough. When a narration would need more, it lands a little quieter instead (for example -18.8 LUFS), and `render` says so. With Kokoro Heart this usually lands between -16 and -19 LUFS (four videos so far: -16.0, -17.6, -18.8, -19.1), which is fine. Other targets: `Lesson(..., loudness=-14)` for YouTube (expect it to land lower), about -19 for a mono podcast. Captions are a track viewers can switch on (long sentences split into readable pieces, each timed by its first word); scene titles become chapters.

## Your own voice, or several voices

- **Several voices** (dialogue, a student and a teacher): `Lesson(title, cast={"narrator": "af_heart", "student": "am_adam"})`, then `[voice student]` in that student's sentences, or `L.scene(..., speaker="student")` for a whole scene. Pick voices that clearly differ (male/female, or US `af_`/`am_` and UK `bf_`/`bm_`).
- **Your own voice or another app:** `L.export_tts("tts")` writes `narration_all.txt` (one sentence per line, a blank line between scenes), `sceneNN.txt` and `script_with_scene_headings.md`. Record or render it as **one WAV plus Audacity labels, one label per sentence** (the Read Aloud app exports exactly that), then `L.use_labels("labels.txt", "narration.wav")` instead of `narrate`.

## Files

- `scripts/lesson.py`: scenes, narration, timing, checks, contact sheets, clips, render (start here)
- `scripts/board.py`: the board (parts, drawing, formulas, cues, word timing, highlights) used by each scene
- `scripts/math_pack.py`, `scripts/general_pack.py`: ready-made pieces; `scripts/sketchpad_bridge.py`: open a board in Sketch Pads to fix it by hand
- `scripts/narrate.py`: the local Kokoro or Kitten voice (sentence cache, cast); `scripts/align.py`: word timing; `scripts/check_audio.py`: the listen-back check; `scripts/spoken.py`: numbers as spoken, for validate.py
- `examples/riemann_slice.py` (four scenes), `examples/cosine.py` (math, dark), `examples/water_cycle.py` (flowchart, light). Run with `python examples/riemann_slice.py <kokoro-folder> out`.

Speed on 2 CPU cores: rendering about 0.4-0.5x real time (7:12 in 224 s, 4:26 in 100 s); narration about 0.6x real time the first time (7:12 in 4 min), then seconds from the cache. Contact-sheet pages are 1800 px wide: scale them down to view.

## Known limits

- Four cold tests so far: two math pieces (a 4:26 lesson and the full 7:12 "Riemann Sums the Long Way" remake) and two non-math pieces (a 2:31 invented travel pitch with a map, a flowchart and a bar chart, and a 3:54 mechanism explainer with a cut-away diagram); their findings are fixed in this version. Not yet used in a real video: a 10+ minute piece, several voices, `use_labels` with a real recording, the light theme across several scenes. If one of them misbehaves, tell the person what happened.
- Not supported (the earlier version of this skill had them): panel pages and camera close-ups (a scene is always the whole board), per-scene audio files, SRT/VTT/JSON timestamp input (use Audacity labels).
- Cross-fades blend the whole frame; titles of the two scenes overlap for a moment during the fade.
