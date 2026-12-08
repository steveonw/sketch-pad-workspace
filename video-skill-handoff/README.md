# AI handoff: testing the merged explainer-video skill

**For:** an AI picking up this work (or the person handing it over).
**Status (December 2026):** a merged skill, `narrated-explainer-video-test`, is built and has passed the author's own tests. It now needs a **cold test**: a different AI using only the skill's instructions makes a full video and reports what was unclear or broke. Nothing replaces the current skills until the merged one beats both.

This folder is separate from Sketch Pads itself. It is only here so the handoff lives in one place.

## Your job (the cold test)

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
| Loudness | not measured | -22.5 LUFS | -16.1 LUFS | -16 ± 1 LUFS, peak below -1 dBFS |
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

### Known limits and open questions

- Not yet tried: a full 10+ minute video (the cold test is the first), several voices, a real recorded narration through `use_labels`, the light theme across several scenes.
- During a cross-fade the two scenes' titles overlap for a moment.
- `[trace]` on the light theme draws red over blue lines, which reads as purple. It works, but watch how it looks.
- The board code for 11 scenes will be around 600 lines. Watch whether that's where the time goes.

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
