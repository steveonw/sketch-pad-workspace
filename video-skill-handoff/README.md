# AI handoff: the merged explainer-video skill

**Status (December 2026): done.** The merged skill passed four cold tests and is now the real **`narrated-explainer-video`**. It replaces the old skill of that name, and `board-explainer-video` and the `narrated-explainer-video-test` copy are retired.

- `narrated-explainer-video.skill`: the skill package, ready to install.
- `narrated-explainer-video/`: the same skill unpacked (`SKILL.md`, `scripts/`, `examples/`), so its code can be read and changed here.
- `measure.py`: measures a finished video: caption track, chapters, loudness, quiet at scene changes, and the last frame of every scene.
- `riemann_script.md`: the Riemann narration used in round 1.

**Changing it later:** test the way this was built. Have a fresh AI make a real video from the instructions alone, keep `TEST_NOTES.md`, then fix only what the video actually hit. Don't add features for problems no video has had.

The sections below record how the skill got here.

## Round 2 (done): results

Two fresh AIs, both on non-math topics (neither used the compound-interest prompt; both went further from the example):

| | Invented travel pitch ("Vellmere") | "How a gun works" (mechanism, safety rules) |
|---|---|---|
| Length, scenes | 2:31, 6 scenes (5 drawn, 1 still) | 3:54, 7 scenes (5 drawn, 2 still) |
| Scene changes | 1.63-1.65 s | 1.57-1.71 s |
| Loudness | -17.6 LUFS (limiter cap, reported) | -19.1 LUFS (limiter cap, reported) |
| `check()`, `check_audio` | 0 problems, OK | 0 problems, OK |
| Facts | 15/15 in code | counts and lists in code, the rest by hand |

Neither run crashed, and neither needed any cue retimed after voicing. Fixed afterwards, because real videos hit them:
- Highlights in a spoken list piled up ("case, powder, primer and bullet" left four boxes stacked). Each highlight now hands over to the next one in the same sentence.
- Moving parts couldn't draw filled shapes, and both testers fell back on raw skia. Added `d.polygon` and `d.rect`.
- The overlap warning blamed tall formulas when a moving part's box was the cause. It now names the real cause.
- Contact-sheet frames caught the next box half drawn. Each frame is now taken before the next animation starts.
- Added `b.curve(closed=True, fill=)` for blobs and islands, and `b.arc_between(..., bend=)` for routes. (A curve through 3 points had made a kinked route.)
- Placing labels by hand was the slowest step for both testers. Added `b.label(part, text)`, which puts the text beside a shape, clear of other ink.
- Instructions: added `L.sentences()`, fixed parts plus a live function in one part, `b.color("bg")`, the bar-chart values, facts that aren't numbers, the typical loudness (-16 to -19 LUFS), and the pip flag.

**Still untested by a cold run:** the light theme, several voices, a recorded narration, 10+ minutes. Test them when a real video needs them.

## Round 2: the original prompt

1. Install the test skill (now retired; use `narrated-explainer-video.skill`).
2. Paste this prompt to a fresh AI:

> Use the narrated-explainer-video-test skill to make a 2-3 minute explainer on how compound interest grows: 4-5 scenes, the light theme, at least one bar chart or graph that builds up as it's narrated, and one still recap scene. Follow the skill's instructions only. Hand back final.mp4, contact_sheets.pdf, validation.md and TEST_NOTES.md.

3. Measure what comes back with `python measure.py final.mp4 frames/` and read TEST_NOTES.md.

This topic deliberately avoids the Riemann example and uses the light theme and a chart, which round 1 never tried.

## Round 1 (done)

This folder is separate from Sketch Pads itself. It is only here so the handoff lives in one place.

### The round-1 task

1. Install `narrated-explainer-video-test.skill` (in this folder) as a skill, or unzip it and read its `SKILL.md`.
2. Follow **only** the skill's instructions. Don't read this sheet's "History" section until you're done: knowing the answers spoils the test.
3. Remake **"Riemann Sums the Long Way"**: all 11 scenes, using the narration in `riemann_script.md` word for word (84 sentences, about 7.5 minutes). Choose for yourself which scenes are drawn and which are still.
4. Keep `TEST_NOTES.md` as you go, as the skill asks: anything unclear, wrong or missing in the instructions, every error and how you got past it, and what took longest.
5. Hand back: `final.mp4`, `contact_sheets.pdf`, `validation.md`, `TEST_NOTES.md`, and your example script (the Python that builds the boards).

The prompt the person can paste:

> Use the narrated-explainer-video-test skill to remake "Riemann Sums the Long Way": all 11 scenes, the narration in riemann_script.md word for word. Follow the skill's instructions only. Hand back final.mp4, contact_sheets.pdf, validation.md, TEST_NOTES.md and your board script.

**You need:** Python 3, ffmpeg, the Kokoro v1.0 voice (326 MB, Hugging Face `onnx-community/Kokoro-82M-v1.0-ONNX`) and the small speech recogniser (about 30 MB used, `sherpa-onnx-zipformer-small-en-2023-06-26`). The skill's Setup section lists the exact files. Expect about 3-4 minutes to voice the narration the first time and about 4 minutes to render on 2 CPU cores.

## How the result will be judged

Run `python measure.py final.mp4 frames/` (in this folder). It prints the numbers below and saves the last frame of every scene.

| Measure | v1 (old skill) | v2 (board skill, joined by hand) | Merged slice (author) | Target for the cold test |
|---|---|---|---|---|
| Quiet at a scene change | not measured | 3.3 s | 1.65 s | under 2 s |
| Loudness | not measured | -22.5 LUFS | -16.1 LUFS | -16 to -19 LUFS, peak below -1 dBFS (the skill caps limiting at 7 dB and says when it lands quieter) |
| Chapters and caption track | yes | added by hand | automatic | 11 chapters, caption track |
| Items named in a list land on their words | no motion | all placed before she named them | within 0.07-0.14 s | each on its own word |
| Formulas | typeset, already on the board | faded in as pictures | typeset, write on | typeset, write on |
| Highlights cutting through text | 8 places | 4 places | 0 (`check()` caught one) | 0 |
| Missed vs extra area | none | both orange | two colours with a key | two colours |

Then a person watches it, which matters most. **The TEST_NOTES.md is worth as much as the video:** every point in it becomes a fix to the skill's instructions or code.

## What is in this folder

- `narrated-explainer-video-test.skill`: the merged skill (a zip: `SKILL.md`, `scripts/`, `examples/`)
- `riemann_script.md`: the full narration, 11 scenes, word for word from v2
- `measure.py`: measures a finished video (length, caption track, chapters, loudness, quiet at scene changes, last frame per scene)
- `README.md`: this sheet

The source videos (v1, v2) and the timing experiment clips are not in the repository; the person has them.

---

## History (read after the test)

### The skills involved

- **narrated-explainer-video** (the old one, in the person's account): still boards drawn with matplotlib, yellow box/ring/underline marks that change at each sentence, panel pages, chapters, captions, a listen-back audio check, good planning and writing guidance. Built for long videos. Its picture never moves.
- **board-explainer-video** (made in this work): boards built from named parts that draw themselves on at the word that names them; moving parts driven by variables; word timing from a speech recogniser. Only ever tested on 30-second clips: no scenes, chapters, captions or loudness levelling.
- **narrated-explainer-video-test** (the merge): the board engine plus the old skill's long-video machinery and guidance. Each scene is either **drawn** or **still**.

### What the tests found

- **Timing experiment** (the cosine clip, four versions): estimating a cue's time from its position in the sentence was 0.17 s late on average and 0.37 s late at worst. Snapping cues to real word starts fixed it with no extra length. Splitting sentences and voicing the pieces separately made the speech about 25% slower and choppy, and splicing silence into whole sentences only added length. The person picked word timing, which is now built in.
- **v1 Riemann video (old skill):** clean typesetting, but finished boards from the first second, big boxes dimming the graph, and 8 highlight boxes cutting through text (boxes sized from one line of a multi-line block, fraction height not counted).
- **v2 Riemann video (board skill, made by another AI):** clearly better to watch, with rectangles growing on their words. But 3.3 s of dead air at all 10 scene changes from joining 11 clips by hand, -22.5 LUFS (quiet), formulas faded in as pictures, rings cutting through wide text, the dots placed before she named them, and missed and extra area both orange.
- **Merged slice (scenes 3, 6, 9 and 10, 2:44):** beat both on every measure above. Rendered in 79 s, and re-joining after a sound change took 8 s. The new highlight check caught a real overlap before rendering, and later caught one in an old example.

### Decisions the person made

- **One skill in the end, taking the best of both.** It keeps the old name `narrated-explainer-video` once it wins.
- **Test before replacing anything.** The current skills stay until the merged one beats them on a full video.
- Dropped from the old skill (person informed): panel pages, camera close-ups, per-scene audio files, SRT/VTT/JSON timestamp input.

### Round 1 cold tests: results and fixes

- **Remake from this sheet's prompt (v3):** all 11 scenes, 84 sentences word for word, 7:12. Scene changes took 1.6 s, loudness was -16.1 LUFS, 0 highlights cut through text, and 98/98 facts were checked. The best of the three versions.
- **A new lesson from the person's own prompt:** y = x² + 1 on [0, 3], 8 scenes, 4:26, about 10 minutes end to end. It passed every target.
- **Fixed after round 1:**
  - A drawing cued after a scene's last word was cut off by the fade. Narration now gets a longer pause there (and says so); with an outside recording, the check flags it.
  - `[wait N]` on a scene's last line now keeps that board fully up for N s, so a quiz timer finishes.
  - Levelling was silently compressing while claiming to be linear. It now uses a stated limiter, then a gain.
  - Added `live(box=)` so highlights can include moving parts.
  - The overlap check now includes formulas.
  - Clock rounding ("5:60.0") fixed.
  - The pace summary prints, the recogniser is found in a `models/` folder and remembered, and `check()` notes when its timing was only estimated.
  - Contact sheets show whole sentences.
  - New `spoken.py` turns numbers into spoken words for validate.py.
  - The preview length estimate is now within about 1%.
  - Added a model download snippet.
  - Added `b.column()`, which stacks text and formulas by their real height. Laying out the right-hand column was the slowest step in both tests.
  - Added `pauses="natural"` as an option.
- **Decided by ear after round 1:**
  - Limiting. 5.6 and 7.6 dB sounded clean; 9.8 dB (a voice with sharp "x" bursts) sounded rough. Limiting is now capped at 7 dB. A voice that would need more lands a little quieter (the cosine example: -18.8 LUFS), and `render` says so.
  - Pauses. Even 0.45 s gaps were preferred over a varied "natural" rhythm. Even stays the default, with natural as an option.

### Known limits and open questions

- Not yet tried: a 10+ minute video, several voices, a real recorded narration through `use_labels`, the light theme across several scenes (round 2 covers this).
- During a cross-fade the two scenes' titles overlap for a moment.
- `[trace]` on the light theme draws red over blue lines, which reads as purple. It works, but watch how it looks.
- Board code ran 331 lines for 8 scenes in round 1. Laying it out took the most time, which is why `b.column()` was added.

### After the cold test

1. Measure it with `measure.py`, and watch it.
2. Turn every TEST_NOTES.md point into a fix in the skill's instructions or code.
3. Rename the skill to `narrated-explainer-video`, replace the old one in the person's account, and retire `board-explainer-video`, but only if the person agrees after seeing the comparison.

## Where things are (in the authoring session)

These are paths in the original working environment. They won't exist for a new AI; they're listed for continuity.

- Merged skill source: `/home/claude/merged/narrated-explainer-video-test/`
- Board skill: `/home/claude/bev/board-explainer-video/` (package `/home/claude/deliver/board-explainer-video.skill`)
- Slice output: `/home/claude/merged/out_riemann/`
- Timing experiment: `/home/claude/exp/` (`run.py`, `out/A-D.mp4`)
